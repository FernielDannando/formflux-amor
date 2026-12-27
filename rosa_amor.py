"""Love rose — the original FormFlux renderer and animation, with 42 phrases.

Original geometry, particle timeline, bloom and shading: FormFlux (MIT).
No new packages or external connections. Uses local OS fonts for scripts
not covered by the original bundled DejaVu font.
"""
import argparse
from pathlib import Path
import math
import os
import time

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

from engine import glyphs, renderer
from engine.geometry import frames
from engine.export import Mp4
from episodes.rose import Rose, PETALS
from rosa_interactiva import LANGUAGES

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
# These fonts are installed locally; we neither redistribute nor download them.
FONT_OVERRIDE = {
    29:"arial.ttf", 30:"arial.ttf", 31:"Nirmala.ttc", 32:"Nirmala.ttc",
    33:"arial.ttf", 34:"msyh.ttc", 35:"YuGothM.ttc", 36:"malgun.ttf",
    38:"LeelawUI.ttf",
}
RTL = {29,30,33}
ROMANIZED = {29:"Uhibbuka",30:"Ani ohev otakh",31:"Main tumse pyaar karta hoon",
             32:"Ami tomake bhalobashi",33:"Main tum se mohabbat karta hoon",
             38:"Phom rak khun"}

def phrase_bank():
    """Rasterize full shaped phrases, then slice into evenly spaced text tiles.

    The GPU positions the tiles at the original ASCII-glyph positions;
    adjacent tiles reconstruct each phrase, including shaped scripts.
    """
    size = 72
    cell = int(round(size * glyphs.CELL / 2)) * 2
    advance = round(size * .66)
    # Original ASCII layers remain at indices 0..95 for shader uniforms.
    layers = [np.zeros((cell,cell), dtype=np.uint8) for _ in range(96)]
    sequences = []
    cache = {}
    raqm = features.check("raqm")
    print("Complejo Unicode (RAQM):",raqm,flush=True)
    for i, (language, phrase) in enumerate(LANGUAGES):
        if i in ROMANIZED and not raqm:
            print("Transliteración:", language, flush=True)
            phrase = ROMANIZED[i]
        path = FONT_DIR / FONT_OVERRIDE[i] if i in FONT_OVERRIDE else glyphs.FONT
        if not path.exists():
            path = glyphs.FONT
        if i in ROMANIZED and not raqm:
            path = glyphs.FONT
        font = ImageFont.truetype(str(path), size)
        kwargs = {"direction":"rtl" if i in RTL else "ltr"} if raqm else {}
        bbox = font.getbbox(phrase, **kwargs)
        while (bbox[3] - bbox[1]) > cell - 10:
            size_try = max(38, int(font.size * .88))
            font = ImageFont.truetype(str(path), size_try)
            bbox = font.getbbox(phrase, **kwargs)
            if size_try == 38:
                break
        textwidth = max(font.getlength(phrase, **kwargs), bbox[2] - bbox[0])
        count = max(1, int(math.ceil((textwidth + 5) / advance)))
        strip = Image.new("L",(count*advance,cell))
        offset = (count*advance-(bbox[2]-bbox[0]))/2-bbox[0]
        height = (cell-(bbox[3]-bbox[1]))/2-bbox[1]
        ImageDraw.Draw(strip).text((offset,height),phrase,font=font,fill=255,**kwargs)
        ids = []
        for j in range(count):
            tile = Image.new("L",(cell,cell))
            tile.paste(strip.crop((j*advance,0,(j+1)*advance,cell)),((cell-advance)//2,0))
            arr = np.asarray(tile).copy()
            # Deduplicate identical tiles, notably word spaces.
            key = arr.tobytes()
            if not arr.any():
                ids.append(0)
                continue
            if key not in cache:
                cache[key]=len(layers)
                layers.append(arr)
            ids.append(cache[key])
        ids.append(0)
        sequences.append(np.array(ids,dtype=np.float32))
    assert len(sequences)==PETALS
    print(f"{len(sequences)} frases, {len(layers)} capas de texto",flush=True)
    return sequences, np.stack(layers)

class LoveRose(Rose):
    # Keep the original model, palette, particle flights, timing and density.
    # Disable random code-symbol substitution so characters always form words.
    swap = (2.0,2.0)
    sparkle = 0.0
    drift_share = .025
    fill = .12
    def __init__(self):
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.target_override = None
        self.absolute_yaw = None
        self.absolute_pitch = None

    def camera(self,t):
        eye, target, roll = super().camera(t)
        vec = eye-target
        distance = float(np.linalg.norm(vec))*self.zoom
        yaw = math.atan2(vec[0],vec[2]) + self.yaw
        pitch = math.asin(np.clip(vec[1]/np.linalg.norm(vec),-1,1)) + self.pitch
        if self.absolute_yaw is not None: yaw=self.absolute_yaw+self.yaw
        if self.absolute_pitch is not None: pitch=self.absolute_pitch+self.pitch
        pitch = np.clip(pitch,-1.45,1.45)
        if self.target_override is not None: target=np.asarray(self.target_override)
        direction = np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)])
        return target+direction*distance,target,roll

    def reset(self):
        self.yaw=self.pitch=0.0
        self.zoom=1.0
        self.target_override=self.absolute_yaw=self.absolute_pitch=None

class LoveStudio(renderer.Studio):
    def typeset(self):
        self.sequences,self.atlas_pixels=phrase_bank()
        super().typeset()
        text=self.text
        starts=text.row_start
        ends=np.r_[starts[1:],text.count]
        self.row_lengths=ends-starts
        self.row_mid=(starts+ends-1)//2
        self.row_vertex=text.corner[self.row_mid,0]
        original_front=np.empty_like(self.chars)
        original_back=np.empty_like(self.chars)
        _,nu,nv=self.text.shapes["petals"]
        for row,(a,b) in enumerate(zip(starts,ends)):
            part=int(text.part[a])
            petal=min(PETALS-1,int(text.corner[a,0]//(nu*nv))) if part==0 else row%PETALS
            ids=self.sequences[petal]
            # Repeat the entire phrase across every row of every surface.
            letters=ids[np.arange(b-a)%len(ids)]
            original_front[a:b]=letters
            original_back[a:b]=letters[::-1]
            span=max(1,int(renderer.WIDTH/ max(8,renderer.WIDTH/75)))
            self.origin[a:b,0]=.10*renderer.WIDTH+(np.arange(b-a)%span)*renderer.WIDTH*.011
            self.origin[a:b,1]=renderer.HEIGHT+renderer.HEIGHT*.025
        self.front_chars,self.back_chars=original_front,original_back
        self.chars=self.front_chars.copy()

    def allocate(self):
        super().allocate()
        old=self.atlas.texture
        layers,cell,_=self.atlas_pixels.shape
        limit=self.ctx.info.get("GL_MAX_ARRAY_TEXTURE_LAYERS",2048)
        if layers>limit:
            raise RuntimeError(f"GPU admite {limit} capas, pero se requieren {layers}")
        self.atlas.texture=self.ctx.texture_array((cell,cell,layers),1,self.atlas_pixels.tobytes())
        self.atlas.texture.build_mipmaps()
        self.atlas.texture.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR)
        self.atlas.texture.anisotropy=8.0
        old.release()
        del self.atlas_pixels

    def place_letters(self,pose,t):
        # Read phrases in the natural direction when the viewing side flips.
        # A complete row switches direction together, avoiding reversed words.
        points=[]; normals=[]
        for part in self.episode.parts:
            p=pose[part.name]
            _,n=frames(p)
            points.append(p.reshape(-1,3)); normals.append(n.reshape(-1,3))
        p=np.concatenate(points)[self.row_vertex]
        n=np.concatenate(normals)[self.row_vertex]
        backward=np.sum(n*(self.camera.eye-p),axis=1)<0
        self.chars=np.where(np.repeat(backward,self.row_lengths),self.back_chars,self.front_chars)
        return super().place_letters(pose,t)

def studio(full_res):
    if full_res:
        renderer.WIDTH,renderer.HEIGHT=1080,1920
    s=LoveStudio(LoveRose(),oversample=2 if full_res else 1)
    print("GPU:",s.ctx.info.get("GL_RENDERER"),"| caracteres:",s.text.count,flush=True)
    return s

def save_still(s,t):
    frame=min(max(0,round(float(t)*30)),s.timeline.frames-1)
    img=Image.frombytes("RGB",(renderer.WIDTH,renderer.HEIGHT),s.render_frame(frame))
    p=OUT/f"rosa_amor_{t:05.2f}.png"
    img.save(p)
    print("Imagen:",p,flush=True)

def full_video(s):
    p=OUT/"formflux_rosa_amor.mp4"
    video=Mp4(p,renderer.WIDTH,renderer.HEIGHT,30)
    start=time.perf_counter()
    try:
        for frame in range(s.timeline.frames):
            video.write(s.render_frame(frame))
            if frame%45==44: print(f"{frame+1}/{s.timeline.frames}  {time.perf_counter()-start:.0f}s",flush=True)
    finally:
        video.close()
    print("Video:",p,flush=True)

def viewer():
    import tkinter as tk
    from tkinter import ttk
    from PIL import ImageTk

    root=tk.Tk()
    root.title("FormFlux · 42 maneras de decir Te amo")
    root.configure(bg="#10090e")
    root.minsize(660,510)
    screen_h=root.winfo_screenheight()
    renderer.HEIGHT=max(480,min(840,(screen_h-175)//2*2))
    renderer.WIDTH=round(renderer.HEIGHT*9/16)//2*2
    status=tk.StringVar(value="Preparando el motor OpenGL y las 42 frases…")
    tk.Label(root,textvariable=status,bg="#10090e",fg="#f3c0d8",font=("Segoe UI",11)).pack(fill="x",pady=(9,3))
    area=tk.Frame(root,bg="#0b0509");area.pack(fill="both",expand=True)
    panel=tk.Frame(area,bg="#1a0c16",padx=16,pady=15);panel.pack(side="right",fill="y")
    image=tk.Label(area,bg="#000000",borderwidth=0);image.pack(side="left",expand=True)
    root.update_idletasks()
    s=studio(False)
    ep=s.episode
    current=0; playing=True; dirty=True; start=time.perf_counter()
    last=-1; setting_slider=False; drag=None
    def pause():
        nonlocal playing
        playing=False
        play.config(text="▶ Reproducir")
    def seek(frame):
        nonlocal current,dirty,start
        current=int(np.clip(frame,0,s.timeline.frames-1))
        start=time.perf_counter()-current/30
        dirty=True
    def toggle():
        nonlocal playing,start
        if playing: pause()
        else:
            if current>=s.timeline.frames-1: seek(0)
            playing=True;start=time.perf_counter()-current/30
            play.config(text="❚❚ Pausa")
    def slide(value):
        if setting_slider:return
        pause();seek(round(float(value)*30))
    def replay():
        nonlocal playing,start
        ep.reset();seek(0);playing=True;start=time.perf_counter()
        play.config(text="❚❚ Pausa")
    def full():
        pause();ep.reset();seek(12*30)
    def focus():
        pause();seek(12*30)
        ep.reset()
        i=selector.current()
        if i<0:i=0
        p=ep.pose(12.)["petals"][i].mean(axis=(0,1))
        ep.target_override=p
        ep.absolute_yaw=math.atan2(p[0],p[2])
        ep.absolute_pitch=.65
        ep.zoom=.36
    def select(event=None):
        lang,txt=LANGUAGES[max(0,selector.current())]
        label.configure(text=txt)
        focus()
    def down(event):
        nonlocal drag
        pause();drag=(event.x,event.y)
    def move(event):
        nonlocal drag,dirty
        if drag:
            ep.yaw+=(drag[0]-event.x)*.008
            ep.pitch=float(np.clip(ep.pitch+(event.y-drag[1])*.008,-1.30,1.30))
            drag=(event.x,event.y);dirty=True
    def up(event):
        nonlocal drag
        drag=None
    def zoom(factor):
        nonlocal dirty
        pause();ep.zoom=float(np.clip(ep.zoom*factor,.14,2.5));dirty=True
    tk.Label(panel,text="42 PÉTALOS",font=("Segoe UI",10,"bold"),bg="#1a0c16",fg="#e792ba").pack(anchor="w")
    tk.Label(panel,text="Te amo",font=("Georgia",27),bg="#1a0c16",fg="#ffe0ee").pack(anchor="w",pady=(0,10))
    style=ttk.Style(root)
    style.configure("TButton",padding=6)
    play=ttk.Button(panel,text="❚❚ Pausa",command=toggle);play.pack(fill="x",pady=3)
    ttk.Button(panel,text="Repetir animación",command=replay).pack(fill="x",pady=3)
    ttk.Button(panel,text="Ver flor completa",command=full).pack(fill="x",pady=3)
    tk.Label(panel,text="Línea de tiempo",bg="#1a0c16",fg="#e792ba").pack(anchor="w",pady=(13,3))
    slider=ttk.Scale(panel,from_=0,to=14.97,command=slide);slider.pack(fill="x",pady=3)
    tk.Label(panel,text="Idioma del pétalo",bg="#1a0c16",fg="#e792ba").pack(anchor="w",pady=(12,3))
    selector=ttk.Combobox(panel,state="readonly",values=[f"{i+1}. {lang}" for i,(lang,_) in enumerate(LANGUAGES)],width=24)
    selector.current(0);selector.pack(fill="x");selector.bind("<<ComboboxSelected>>",select)
    label=tk.Label(panel,text=LANGUAGES[0][1],font=("Segoe UI",16,"bold"),bg="#1a0c16",fg="#fff1f6",wraplength=230,justify="left");label.pack(anchor="w",pady=8)
    ttk.Button(panel,text="Acercar a ese pétalo",command=focus).pack(fill="x",pady=3)
    zoomrow=tk.Frame(panel,bg="#1a0c16");zoomrow.pack(fill="x",pady=4)
    ttk.Button(zoomrow,text="+ Cerca",command=lambda:zoom(.82)).pack(side="left",expand=True,fill="x")
    ttk.Button(zoomrow,text="− Lejos",command=lambda:zoom(1.22)).pack(side="left",expand=True,fill="x")
    tk.Label(panel,text="Arrastra la rosa para rotarla.\nUsa la rueda para acercarte.\nInteractuar pausa la animación.",bg="#1a0c16",fg="#c8a3b7",font=("Segoe UI",10),justify="left",wraplength=230).pack(anchor="w",pady=14)
    image.bind("<ButtonPress-1>",down);image.bind("<B1-Motion>",move);image.bind("<ButtonRelease-1>",up)
    image.bind("<MouseWheel>",lambda e:zoom(.88 if e.delta>0 else 1.12))
    root.bind("<space>",lambda e:toggle())
    def tick():
        nonlocal current,last,dirty,playing,setting_slider
        if playing:
            current=min(s.timeline.frames-1,int((time.perf_counter()-start)*30))
            if current>=s.timeline.frames-1:pause()
        if dirty or current!=last:
            try:
                rgb=s.render_frame(current)
                img=Image.frombytes("RGB",(renderer.WIDTH,renderer.HEIGHT),rgb)
                photo=ImageTk.PhotoImage(img)
                image.configure(image=photo);image.image=photo
                status.set(f"{current/30:04.1f} / 15.0 s · {s.text.count:,} caracteres · OpenGL GPU")
                setting_slider=True;slider.set(current/30);setting_slider=False
                last=current;dirty=False
            except Exception as e:
                pause();status.set(str(e));return
        root.after(35 if playing else 65,tick)
    start=time.perf_counter()
    root.after(10,tick)
    root.mainloop()

def main():
    ap=argparse.ArgumentParser()
    modes=ap.add_mutually_exclusive_group()
    modes.add_argument("--still",type=float,nargs="+")
    modes.add_argument("--video",action="store_true")
    modes.add_argument("--viewer",action="store_true")
    args=ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if args.still:
        s=studio(True)
        for t in args.still:save_still(s,t)
    elif args.video:full_video(studio(True))
    else:viewer()

if __name__=="__main__":
    main()
