"""FormFlux amor HD: cinco flores, colores y frases; usa el motor original."""
from pathlib import Path
import argparse
from dataclasses import replace
import math
import time

import numpy as np
from PIL import Image
from engine import renderer
from engine.geometry import smooth, unit
from engine.export import Mp4
from rosa_amor import LoveStudio, LoveRose, LANGUAGES, OUT

FLOR = {"rosa":"Rosa", "loto":"Loto", "dalia":"Dalia", "tulipan":"Tulipán", "hortensia":"Hortensia"}
# Ocean-blue reference: navy shadows, vivid marine blue and ice-cyan highlights.
COLORES = {
    "azul": ("Azul océano", ((.008,.045,.13),(.025,.32,.63),(.29,.72,.94))),
    "rosa": ("Rosa original", ((.30,0,.09),(1,.02,.33),(1,.47,.75))),
    "rojo": ("Rojo rubí", ((.18,.003,.015),(.88,.017,.045),(1,.40,.37))),
    "violeta": ("Violeta", ((.07,.012,.17),(.35,.05,.78),(.75,.48,1))),
    "dorado": ("Dorado", ((.19,.075,.006),(.90,.45,.03),(1,.83,.36))),
    "blanco": ("Blanco hielo", ((.10,.12,.14),(.70,.84,.92),(.95,.99,1))),
}
LEAF = LoveRose.palette["leaf"]

def petals(kind,bloom,t):
    # 42 surfaces, matching FormFlux sampling and animation. A tulip's six
    # anatomical petals are each divided into seven contiguous word strips;
    # hydrangea is a cluster of twelve distinct florets.
    u=np.linspace(-1.,1.,44)[:,None]
    v=np.linspace(0.,1.,36)[None,:]
    e=np.clip(bloom,0,1)
    shapes=[]
    for i in range(42):
        if kind=="tulipan":
            petal,strip=divmod(i,7)
            s=u
            w=(strip+v)/7
            inner=petal%2
            a=petal*np.pi/3
            spread=.60+inner*.025
            theta=a+s*spread*(.18+.82*np.sin(np.pi*w*.78))
            width=.41+.06*inner
            r=.045+width*np.sin(w*np.pi*.63)*(.50+.50*e)
            r=r+.047*np.cos(s*np.pi*.5)*w**3*e
            r=r+np.zeros_like(s)
            y=.045+(.95+.10*inner)*w-.105*s**2*w**2 + np.zeros_like(theta)
            y=y+.014*np.sin(4*s+2*t)*w**4
            p=np.stack([r*np.sin(theta),y,r*np.cos(theta)],-1)
        elif kind=="hortensia":
            # 6 clusters of four petals and 6 clusters of three = 42.
            if i<24: floret,local=divmod(i,4);count=4
            else: f,local=divmod(i-24,3);floret=f+6;count=3
            frac=(floret+.3)/12
            angle=floret*np.pi*(3-np.sqrt(5))
            radius=.58*np.sqrt(frac)*(.32+.68*e)
            center=np.array([radius*np.sin(angle),.87-.44*frac,radius*np.cos(angle)])
            n=unit(np.array([np.sin(angle)*np.sqrt(frac),.55+1.2*(1-frac),np.cos(angle)*np.sqrt(frac)]))
            tangent=unit(np.cross([0.,1.,0.],n))
            bitangent=np.cross(n,tangent)
            a=2*np.pi*local/count+.27*floret
            direction=tangent*np.cos(a)+bitangent*np.sin(a)
            across=-tangent*np.sin(a)+bitangent*np.cos(a)
            length=(.30+.035*np.sin(floret*2.4))*(.30+.70*e)
            rad=(.025+length*v) + np.zeros_like(u)
            width=.155*np.sin(np.pi*v*.94)**.85*(.4+.6*e)
            side=u*width
            lift=.058*np.sin(np.pi*v)+.045*u**2*np.sin(np.pi*v)-.035*v**3
            p=center + rad[...,None]*direction + side[...,None]*across + lift[...,None]*n
        else:
            if kind=="loto":
                tier=0 if i<10 else 1 if i<24 else 2
                starts=(0,10,24);counts=(10,14,18)
                a=(i-starts[tier])*2*np.pi/counts[tier]+.39*tier
                reach=(.42,.77,1.08)[tier]*(.32+.68*e)
                height=(.91,.67,.37)[tier]
                width=(.15,.24,.30)[tier]
                r=.04+.04*tier+reach*v**.95
                side=u*width*np.sin(np.pi*v)**.80*(.6+.4*e)
                y=height*np.sin(v*np.pi*.67)-.06*tier*v-.07*tier*v**3
                y=y+.13*u**2*np.sin(np.pi*v)+.026*np.sin(4*u+i)*v**3
                r=r-.075*u**2*np.sin(np.pi*v)
            else:
                tier=i//6
                a=(i%6)*2*np.pi/6+tier*.37
                reach=(.25+.125*tier)*(.34+.66*e)
                height=.82-.075*tier
                width=.075+.023*tier
                r=.025+.031*tier+reach*v**.90
                side=u*width*np.sin(np.pi*v)**.66*(.62+.38*e)
                y=.07+height*(v**.68)*(1-.31*v)-.020*tier*v
                y=y+.18*u**2*np.sin(np.pi*v)+.02*np.cos(3*u+i)*v**3
                r=r-.035*u**2*np.sin(np.pi*v)
            p=np.stack([r*np.sin(a)+side*np.cos(a),y,r*np.cos(a)-side*np.sin(a)],-1)
        shapes.append(p)
    result=np.stack(shapes)
    assert result.shape==(42,44,36,3)
    return result

class HDFlower(LoveRose):
    glow=.050
    halo=.83
    fill=.10
    def __init__(self,kind="rosa",color="azul"):
        super().__init__()
        self.kind=kind
        self.color=color
        sizes={"rosa":.031,"loto":.028,"dalia":.022,"tulipan":.020,"hortensia":.014}
        self.parts=[replace(p,glyph=sizes[kind]) if p.name=="petals" else replace(p) for p in LoveRose.parts]
        self.set_color(color)

    def set_color(self,key,custom=None):
        self.color=key
        self.palette={"petal":custom if custom is not None else COLORES[key][1],"leaf":LEAF}

    def camera(self,t):
        eye,target,roll=super().camera(t)
        extra={"rosa":1.0,"loto":1.18,"dalia":1.16,"tulipan":.91,"hortensia":1.04}[self.kind]
        return target+(eye-target)*extra,target,roll

    def pose(self,t):
        base=super().pose(t)
        if self.kind!="rosa":
            bloom=.16+.84*smooth(5.6,11.4,t)
            p=petals(self.kind,bloom,t)
            p[...,0]+=.03*np.sin(.9*t)*smooth(-2.4,.6,p[...,1])
            base["petals"]=p
        return base

def make_studio(kind,color,full=False,k4=False):
    if full:
        renderer.WIDTH,renderer.HEIGHT=(2160,3840) if k4 else (1440,2560)
    s=LoveStudio(HDFlower(kind,color),oversample=2)
    print("Flor:",FLOR[kind],"| GPU:",s.ctx.info.get("GL_RENDERER"),"| caracteres:",s.text.count,flush=True)
    return s

def still(s,t,path):
    f=min(max(0,round(t*30)),s.timeline.frames-1)
    img=Image.frombytes("RGB",(renderer.WIDTH,renderer.HEIGHT),s.render_frame(f));img.save(path);print(path,flush=True)

def video(s,kind,color):
    path=OUT/f"formflux_{kind}_{color}_HD.mp4"
    encoder=Mp4(path,renderer.WIDTH,renderer.HEIGHT,30,crf=13)
    start=time.perf_counter()
    try:
        for f in range(s.timeline.frames):
            encoder.write(s.render_frame(f))
            if f%45==44:print(f"{f+1}/{s.timeline.frames}  {time.perf_counter()-start:.0f}s",flush=True)
    finally:
        encoder.close()
    print("VIDEO LISTO:",path,flush=True)

def viewer(initial_kind,initial_color):
    import tkinter as tk
    from tkinter import ttk,colorchooser
    from PIL import ImageTk
    root=tk.Tk();root.title("FormFlux HD · 5 flores · 42 idiomas")
    root.configure(bg="#090f18")
    root.minsize(660,490)
    display_h=max(450,min(820,(root.winfo_screenheight()-190)//2*2))
    display_w=round(display_h*9/16)//2*2
    # Render two times the display resolution, then supersample at 2x again.
    # The downscale makes thin strokes much cleaner than the earlier viewport.
    renderer.HEIGHT=min(1440,display_h*2)
    renderer.WIDTH=round(renderer.HEIGHT*9/16)//2*2
    status=tk.StringVar(value="Preparando OpenGL HD…")
    toolbar=tk.Frame(root,bg="#132233",padx=11,pady=8);toolbar.pack(fill="x")
    tk.Label(toolbar,text="Flor",bg="#132233",fg="#badcf4").pack(side="left",padx=(0,4))
    flower_box=ttk.Combobox(toolbar,state="readonly",values=list(FLOR.values()),width=11)
    flower_box.current(list(FLOR).index(initial_kind));flower_box.pack(side="left",padx=(0,10))
    tk.Label(toolbar,text="Color",bg="#132233",fg="#badcf4").pack(side="left",padx=(0,4))
    color_box=ttk.Combobox(toolbar,state="readonly",values=[v[0] for v in COLORES.values()],width=15)
    color_box.current(list(COLORES).index(initial_color));color_box.pack(side="left",padx=(0,7))
    custom_button=ttk.Button(toolbar,text="🎨 Personalizado");custom_button.pack(side="left")
    tk.Label(root,textvariable=status,bg="#090f18",fg="#b7daef",font=("Segoe UI",10)).pack(fill="x",pady=5)
    area=tk.Frame(root,bg="#050811");area.pack(fill="both",expand=True)
    panel=tk.Frame(area,bg="#132233",padx=13,pady=11);panel.pack(side="right",fill="y")
    image=tk.Label(area,bg="#000000",borderwidth=0);image.pack(side="left",expand=True)
    root.update_idletasks()
    s=make_studio(initial_kind,initial_color)
    ep=s.episode;kind=initial_kind;color=initial_color;custom=None
    current=0;playing=True;dirty=True;start=time.perf_counter();last=-1;setting_slider=False;drag=None
    def pause():
        nonlocal playing
        playing=False;play.config(text="▶ Reproducir")
    def seek(f):
        nonlocal current,dirty,start
        current=int(np.clip(f,0,s.timeline.frames-1));start=time.perf_counter()-current/30;dirty=True
    def play_from_start():
        nonlocal playing,start
        ep.reset();seek(0);playing=True;start=time.perf_counter();play.config(text="❚❚ Pausa")
    def toggle():
        nonlocal playing,start
        if playing:pause()
        else:
            if current>=s.timeline.frames-1:seek(0)
            playing=True;start=time.perf_counter()-current/30;play.config(text="❚❚ Pausa")
    def slide(value):
        if not setting_slider:pause();seek(round(float(value)*30))
    def full():pause();ep.reset();seek(12*30)
    def focus():
        pause();seek(12*30);ep.reset()
        i=max(0,selector.current());p=ep.pose(12.)["petals"][i].mean(axis=(0,1))
        ep.target_override=p;ep.absolute_yaw=math.atan2(p[0],p[2]);ep.absolute_pitch=.65;ep.zoom=.34
    def select(event=None):
        label.configure(text=LANGUAGES[max(0,selector.current())][1]);focus()
    def down(event):
        nonlocal drag
        pause();drag=(event.x,event.y)
    def move(event):
        nonlocal drag,dirty
        if drag:
            ep.yaw+=(drag[0]-event.x)*.008;ep.pitch=float(np.clip(ep.pitch+(event.y-drag[1])*.008,-1.30,1.30));drag=(event.x,event.y);dirty=True
    def up(event):
        nonlocal drag
        drag=None
    def zoom(factor):
        nonlocal dirty
        pause();ep.zoom=float(np.clip(ep.zoom*factor,.14,2.50));dirty=True
    def recolor(event=None):
        nonlocal color,custom,dirty
        color=list(COLORES)[max(0,color_box.current())];custom=None
        ep.set_color(color);dirty=True
    def custom_color():
        nonlocal color,custom,dirty
        rgb,h=colorchooser.askcolor(title="Escoge el color de la flor",parent=root)
        if rgb:
            base=np.asarray(rgb)/255
            custom=(tuple(base*.16),tuple(base*.83),tuple(base*.58+.42))
            color="personalizado";ep.set_color(color,custom);dirty=True
    def change_flower(event=None):
        nonlocal kind,s,ep,dirty,last
        new_kind=list(FLOR)[max(0,flower_box.current())]
        if kind==new_kind:return
        pause();old_kind=kind
        status.set("Preparando "+FLOR[new_kind]+"…");root.update_idletasks()
        s.ctx.release()
        try:
            s=make_studio(new_kind,color if custom is None else "azul");kind=new_kind
        except Exception as exc:
            s=make_studio(old_kind,color if custom is None else "azul")
            flower_box.current(list(FLOR).index(old_kind));status.set(str(exc))
        ep=s.episode
        if custom is not None:ep.set_color("personalizado",custom)
        last=-1;dirty=True;play_from_start()
    flower_box.bind("<<ComboboxSelected>>",change_flower);color_box.bind("<<ComboboxSelected>>",recolor)
    custom_button.configure(command=custom_color)
    tk.Label(panel,text="42 IDIOMAS",font=("Segoe UI",10,"bold"),bg="#132233",fg="#9ccee9").pack(anchor="w")
    tk.Label(panel,text="Te amo",font=("Georgia",25),bg="#132233",fg="#eaf7ff").pack(anchor="w",pady=(0,9))
    play=ttk.Button(panel,text="❚❚ Pausa",command=toggle);play.pack(fill="x",pady=3)
    ttk.Button(panel,text="Repetir animación",command=play_from_start).pack(fill="x",pady=3)
    ttk.Button(panel,text="Ver flor completa",command=full).pack(fill="x",pady=3)
    tk.Label(panel,text="Línea de tiempo",bg="#132233",fg="#b1d7f0").pack(anchor="w",pady=(10,3))
    slider=ttk.Scale(panel,from_=0,to=14.97,command=slide);slider.pack(fill="x",pady=3)
    tk.Label(panel,text="Idioma del pétalo",bg="#132233",fg="#b1d7f0").pack(anchor="w",pady=(10,3))
    selector=ttk.Combobox(panel,state="readonly",values=[f"{i+1}. {lang}" for i,(lang,_) in enumerate(LANGUAGES)],width=22)
    selector.current(0);selector.pack(fill="x");selector.bind("<<ComboboxSelected>>",select)
    label=tk.Label(panel,text=LANGUAGES[0][1],font=("Segoe UI",16,"bold"),bg="#132233",fg="#e7f5ff",wraplength=210,justify="left");label.pack(anchor="w",pady=7)
    ttk.Button(panel,text="Acercar a ese pétalo",command=focus).pack(fill="x",pady=3)
    zoomrow=tk.Frame(panel,bg="#132233");zoomrow.pack(fill="x",pady=3)
    ttk.Button(zoomrow,text="+ Cerca",command=lambda:zoom(.82)).pack(side="left",expand=True,fill="x")
    ttk.Button(zoomrow,text="− Lejos",command=lambda:zoom(1.22)).pack(side="left",expand=True,fill="x")
    tk.Label(panel,text="Arrastra para rotar.\nRueda para zoom.\nEspacio para pausar.",bg="#132233",fg="#b1d7f0",font=("Segoe UI",10),justify="left").pack(anchor="w",pady=10)
    image.bind("<ButtonPress-1>",down);image.bind("<B1-Motion>",move);image.bind("<ButtonRelease-1>",up)
    image.bind("<MouseWheel>",lambda e:zoom(.88 if e.delta>0 else 1.12));root.bind("<space>",lambda e:toggle())
    def tick():
        nonlocal current,last,dirty,setting_slider
        if playing:
            current=min(s.timeline.frames-1,int((time.perf_counter()-start)*30))
            if current>=s.timeline.frames-1:pause()
        if dirty or current!=last:
            try:
                img=Image.frombytes("RGB",(renderer.WIDTH,renderer.HEIGHT),s.render_frame(current))
                img=img.resize((display_w,display_h),Image.Resampling.LANCZOS)
                photo=ImageTk.PhotoImage(img);image.configure(image=photo);image.image=photo
                status.set(f"{FLOR[kind]} · {current/30:04.1f}/15 s · {s.text.count:,} caracteres · HD OpenGL")
                setting_slider=True;slider.set(current/30);setting_slider=False
                last=current;dirty=False
            except Exception as e:pause();status.set(str(e));return
        root.after(30 if playing else 65,tick)
    start=time.perf_counter();root.after(1,tick);root.mainloop()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--flower",choices=FLOR,default="rosa");p.add_argument("--color",choices=COLORES,default="azul")
    p.add_argument("--4k",action="store_true",dest="k4")
    modes=p.add_mutually_exclusive_group();modes.add_argument("--still",type=float,nargs="+");modes.add_argument("--video",action="store_true");modes.add_argument("--test",action="store_true");modes.add_argument("--viewer",action="store_true")
    a=p.parse_args();OUT.mkdir(exist_ok=True)
    if a.test:
        renderer.WIDTH,renderer.HEIGHT=540,960
        photos=[]
        for kind in FLOR:
            s=make_studio(kind,a.color)
            path=OUT/f"prueba_{kind}_HD.png";still(s,12.,path)
            photos.append(Image.open(path).copy());s.ctx.release();del s
        sheet=Image.new("RGB",(540*len(photos),960))
        for i,image in enumerate(photos):sheet.paste(image,(i*540,0))
        sheet.save(OUT/"prueba_cinco_flores_HD.png")
    elif a.still or a.video:
        s=make_studio(a.flower,a.color,True,a.k4)
        if a.video:video(s,a.flower,a.color)
        else:
            for t in a.still:still(s,t,OUT/f"{a.flower}_{a.color}_HD_{t:05.2f}.png")
    else:viewer(a.flower,a.color)

if __name__=="__main__":main()
