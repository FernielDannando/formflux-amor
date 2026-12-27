"""Export the genuine FormFlux flower geometry and text sampling for WebGL 2."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from engine.geometry import frames
from engine.sampling import Typeset
from rosa_amor_hd import HDFlower, FLOR
from rosa_interactiva import LANGUAGES

ROOT=Path(__file__).resolve().parent
DOCS=ROOT/"docs"
def export(kind):
    ep=HDFlower(kind,"azul")
    rest=ep.pose(ep.rest_time)
    opened=ep.pose(12.0)
    closed=ep.pose(0.0)
    births=ep.births()
    text=Typeset(ep.parts,rest,births)
    p0=[];p1=[];t1=[];n1=[];tone=[]
    tones=ep.tones()
    vdata=[];indices=[];offset=0
    for j,part in enumerate(ep.parts):
        name=part.name; a=closed[name]; b=opened[name]
        T,N=frames(b)
        p0.append(a.reshape(-1,3));p1.append(b.reshape(-1,3));t1.append(T.reshape(-1,3));n1.append(N.reshape(-1,3));tone.append(tones[name].reshape(-1))
        # Decimated occlusion mesh. The actual glyphs stay full density.
        for k in range(len(a)):
            us=np.unique(np.r_[np.arange(0,a.shape[1],2),a.shape[1]-1])
            vs=np.unique(np.r_[np.arange(0,a.shape[2],2),a.shape[2]-1])
            x=a[k][np.ix_(us,vs)];y=b[k][np.ix_(us,vs)];z=births[name][k][np.ix_(us,vs)]
            h,w=x.shape[:2]
            vdata.append(np.column_stack([x.reshape(-1,3),y.reshape(-1,3),z.reshape(-1),np.full(h*w,j)]))
            q=(offset+np.arange(h-1)[:,None]*w+np.arange(w-1)[None,:]).ravel()
            indices.append(np.stack([q,q+w,q+1,q+w,q+w+1,q+1],axis=1).ravel())
            offset+=h*w
    p0,p1,t1,n1=[text.gather(np.concatenate(x)) for x in (p0,p1,t1,n1)]
    tones=text.gather(np.concatenate(tone)[:,None])[:,0]
    phrase_id=np.zeros(text.count)
    reverse=np.zeros(text.count)
    _,nu,nv=text.shapes["petals"]
    for row,(a,b) in enumerate(zip(text.row_start,np.r_[text.row_start[1:],text.count])):
        phrase_id[a:b]=min(41,int(text.corner[a,0]//(nu*nv))) if text.part[a]==0 else row%42
        reverse[a:b]=np.arange(b-a)[::-1]
    seed=np.random.default_rng(7).random(text.count)
    birth=text.birth+seed*.22
    data=np.column_stack([p0,p1,t1,n1,text.scale,birth,tones,text.part,phrase_id,text.column,reverse]).astype("<f4")
    mesh=np.concatenate(vdata).astype("<f4")
    ix=np.concatenate(indices).astype("<u4")
    assert data.shape==(text.count,19) and mesh.shape[1]==8 and len(ix)%3==0
    assert np.isfinite(data).all() and np.isfinite(mesh).all() and ix.max()<len(mesh)
    path=DOCS/"models"/f"{kind}.bin"
    with path.open("wb") as f:
        f.write(data.tobytes());f.write(mesh.tobytes());f.write(ix.tobytes())
    print(kind,text.count,path.stat().st_size,flush=True)
    return {"title":FLOR[kind],"glyphs":len(data),"mesh":len(mesh),"indices":len(ix),"file":f"models/{kind}.bin"}

def main():
    (DOCS/"models").mkdir(parents=True,exist_ok=True)
    manifest={"languages":LANGUAGES,"flowers":{k:export(k) for k in FLOR}}
    (DOCS/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Exportación móvil lista",flush=True)

if __name__=="__main__":main()
