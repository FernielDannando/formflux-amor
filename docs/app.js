// FormFlux Amor – lightweight mobile WebGL2 renderer.
// Original FormFlux geometry and sampling by Sxnjiq, MIT.
const $=id=>document.getElementById(id),canvas=$("canvas"),loading=$("loading"),notice=$("notice"),fallback=$("fallback");
const COLORS={
 azul:[[.008,.045,.13],[.025,.32,.63],[.29,.72,.94]],
 rosa:[[.30,0,.09],[1,.02,.33],[1,.47,.75]],
 rojo:[[.18,.003,.015],[.88,.017,.045],[1,.40,.37]],
 violeta:[[.07,.012,.17],[.35,.05,.78],[.75,.48,1]],
 dorado:[[.19,.075,.006],[.90,.45,.03],[1,.83,.36]],
 blanco:[[.10,.12,.14],[.70,.84,.92],[.95,.99,1]]
};
const LEAF=[[0,.1,.07],[.02,.30,.17],[.16,.56,.36]];
const gl=canvas.getContext("webgl2",{alpha:false,antialias:true,powerPreference:"high-performance"});
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),ease=x=>{x=clamp(x,0,1);return x*x*(3-2*x);};
const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0),norm=a=>{let n=Math.hypot(...a)||1;return a.map(x=>x/n);},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function lookAt(eye,at){const z=norm(sub(eye,at)),x=norm(cross([0,1,0],z)),y=cross(z,x);return [x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,eye),-dot(y,eye),-dot(z,eye),1];}
function perspective(aspect){let f=1/Math.tan(13*Math.PI/180),n=.05,far=60;return [f/aspect,0,0,0,0,f,0,0,0,0,(far+n)/(n-far),-1,0,0,2*far*n/(n-far),0];}
function mul(a,b){const c=[];for(let j=0;j<4;j++)for(let i=0;i<4;i++)c[j*4+i]=a[i]*b[j*4]+a[4+i]*b[j*4+1]+a[8+i]*b[j*4+2]+a[12+i]*b[j*4+3];return c;}
function error(msg){loading.hidden=true;fallback.hidden=false;notice.hidden=false;notice.textContent=msg;document.documentElement.dataset.ready="fallback";}
let manifest,model=null,kind="rosa",color="azul",palette=COLORS.azul,time=0,playing=false,start=0,yaw=0,pitch=0,zoom=1,scheduled=false,loadId=0;
let glyphProgram,meshProgram,atlas,sequences,quad,focusTarget=null,focusAz=null;
function compile(type,src){const sh=gl.createShader(type);gl.shaderSource(sh,src);gl.compileShader(sh);if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh));return sh;}
function pipeline(v,f,names){const p=gl.createProgram();gl.attachShader(p,compile(gl.VERTEX_SHADER,v));gl.attachShader(p,compile(gl.FRAGMENT_SHADER,f));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));return {p,u:Object.fromEntries(names.map(n=>[n,gl.getUniformLocation(p,n)]))};}
const glyphVS=`#version 300 es
precision highp float;
layout(location=0)in vec2 corner;layout(location=1)in vec3 p0;layout(location=2)in vec3 p1;
layout(location=3)in vec3 tangent;layout(location=4)in vec3 normal;layout(location=5)in vec4 info;layout(location=6)in vec3 layers;
uniform mat4 vp;uniform float clock;uniform vec3 eye;uniform vec3 palette[6];
out vec2 uv;flat out float layer;out vec4 tint;
float h(float x){return fract(sin(x*91.345)*47453.5453);}
void main(){
 float bloom=smoothstep(5.6,11.4,clock),seed=h(float(gl_InstanceID)+1.);
 vec3 home=mix(p0,p1,bloom);
 float k=clamp((clock-info.y)/.95,0.,1.);
 vec3 wiggle=vec3(sin(seed*120.+clock*1.9),cos(seed*85.+clock*1.3),sin(seed*77.-clock));
 vec3 source=seed<.20?vec3((h(seed*120.)-.5)*2.8,-2.55,h(seed*70.)*.6):home+.13*wiggle;
 vec3 pos=mix(source,home,1.-pow(1.-k,3.))+.13*sin(k*3.14159)*wiggle;
 float driftStart=10.+4.*h(seed*19.);
 if(seed<.024&&clock>driftStart){float age=clock-driftStart;pos+=normal*.24*age+vec3(.07*wiggle.x,.16*age*age,.06*wiggle.z);}
 vec3 V=normalize(eye-pos),N=normalize(normal),T=normalize(tangent);
 bool back=dot(N,V)<0.;if(back){N=-N;T=-T;}
 vec3 N2=normalize(mix(N,V,mix(.86,.35,smoothstep(.65,1.,k))));
 vec3 T2=normalize(T-N2*dot(T,N2)),B2=cross(N2,T2);
 float facing=max(dot(N,V),0.);
 float lit=.45+.85*max(dot(N,normalize(vec3(-.5,.95,.7))),0.)+.35*pow(1.-facing,2.);
 int mat=info.w<.5?0:3;
 vec3 body=mix(palette[mat+1],palette[mat+2],clamp(info.z,0.,1.));
 vec3 c=mix(palette[mat],body,smoothstep(.10,.85,lit))*(.58+.80*lit);
 float alpha=smoothstep(0.,.25,k)*mix(.3,1.,pow(k,6.))*smoothstep(.01,.20,facing+1.-k);
 if(seed<.024&&clock>driftStart)alpha*=1.-smoothstep(1.2,3.4,clock-driftStart);
 float size=info.x*1.3;
 vec3 world=pos+V*.013+(T2*corner.x+B2*corner.y)*size;
 gl_Position=vp*vec4(world,1.);
 if(alpha<.004)gl_Position=vec4(2.,2.,2.,1.);
 layer=back?layers.y:layers.x;uv=vec2(corner.x+.5,.5-corner.y);tint=vec4(c,alpha);
}`;
const glyphFS=`#version 300 es
precision highp float;uniform sampler2D atlas;in vec2 uv;flat in float layer;in vec4 tint;out vec4 color;
void main(){float x=mod(layer,32.),y=floor(layer/32.);vec2 p=(vec2(x,y)+uv)/32.;float a=texture(atlas,p).a;if(a<.004)discard;color=vec4(tint.rgb,a*tint.a);}`;
const meshVS=`#version 300 es
precision highp float;layout(location=0)in vec3 p0;layout(location=1)in vec3 p1;layout(location=2)in vec2 info;uniform mat4 vp;uniform float clock;out float age;out float part;
void main(){gl_Position=vp*vec4(mix(p0,p1,smoothstep(5.6,11.4,clock)),1.);age=clock-info.x;part=info.y;}`;
const meshFS=`#version 300 es
precision mediump float;in float age;in float part;uniform vec3 palette[6];out vec4 color;
void main(){if(age<.55)discard;color=vec4((part<.5?palette[0]:palette[3])*.055,1.);}`;
function setPalette(){if(color==="custom"){const hex=$("custom").value;const b=[parseInt(hex.slice(1,3),16),parseInt(hex.slice(3,5),16),parseInt(hex.slice(5,7),16)].map(x=>x/255);palette=[b.map(x=>x*.16),b.map(x=>x*.83),b.map(x=>x*.58+.42)];}else palette=COLORS[color];label();invalidate();}
function makeAtlas(languages){
 const sheet=document.createElement("canvas");sheet.width=sheet.height=2048;const dst=sheet.getContext("2d");
 let next=1;sequences=[];
 const family="'Segoe UI','Nirmala UI','Noto Sans','Microsoft YaHei','Yu Gothic','Malgun Gothic',sans-serif";
 for(const [,phrase] of languages){
  const temp=document.createElement("canvas");const measure=temp.getContext("2d");measure.font="600 47px "+family;
  const width=measure.measureText(phrase).width;
  const count=Math.max(1,Math.ceil((width+5)/32));temp.width=count*32;temp.height=64;
  const ctx=temp.getContext("2d");ctx.font="600 47px "+family;ctx.textAlign="center";ctx.textBaseline="middle";ctx.direction=/[\u0590-\u08ff]/.test(phrase)?"rtl":"ltr";ctx.fillStyle="#fff";ctx.fillText(phrase,temp.width/2,31);
  const line=[];for(let j=0;j<count;j++){if(next>=1024)throw Error("Demasiadas letras");const tx=(next%32)*64,ty=Math.floor(next/32)*64;dst.drawImage(temp,j*32,0,32,64,tx+16,ty,32,64);line.push(next++);}line.push(0);sequences.push(line);
 }
 atlas=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,atlas);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,sheet);gl.generateMipmap(gl.TEXTURE_2D);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
}
function initGL(){
 glyphProgram=pipeline(glyphVS,glyphFS,["vp","clock","eye","palette[0]","atlas"]);meshProgram=pipeline(meshVS,meshFS,["vp","clock","palette[0]"]);
 quad=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-.5,-.5,.5,-.5,-.5,.5,.5,.5]),gl.STATIC_DRAW);
 makeAtlas(manifest.languages);
}
function cleanup(m){if(!m)return;for(const b of m.buffers)gl.deleteBuffer(b);gl.deleteVertexArray(m.gvao);gl.deleteVertexArray(m.mvao);}
async function load(kindNext){
 let id=++loadId;playing=false;loading.hidden=false;notice.hidden=true;loading.textContent="Preparando "+manifest.flowers[kindNext].title.toLowerCase()+"…";
 try{
 const meta=manifest.flowers[kindNext];const response=await fetch(meta.file);if(!response.ok)throw Error("No se pudo cargar la flor");
 const data=await response.arrayBuffer();if(id!==loadId)return;
 let ng=meta.glyphs*19, nm=meta.mesh*8, off=ng*4;
 if(data.byteLength!==4*(ng+nm+meta.indices))throw Error("La geometría está incompleta");
 const glyphData=new Float32Array(data,0,ng),meshData=new Float32Array(data,off,nm),ix=new Uint32Array(data,off+nm*4,meta.indices);
 const centers=Array.from({length:42},()=>[0,0,0,0]);
 for(let i=0;i<meta.glyphs;i++){let o=i*19,l=glyphData[o+16]|0,seq=sequences[l],f=glyphData[o+17]|0,b=glyphData[o+18]|0;if(glyphData[o+15]<.5){const c=centers[l];for(let q=0;q<3;q++)c[q]+=glyphData[o+3+q];c[3]++;}glyphData[o+16]=seq[f%seq.length];glyphData[o+17]=seq[b%seq.length];}
 const petalCenters=centers.map(c=>c[3]?c.slice(0,3).map(x=>x/c[3]):[0,.55,0]);
 const m={gvao:gl.createVertexArray(),mvao:gl.createVertexArray(),buffers:[],count:meta.glyphs,indices:meta.indices,petalCenters};
 gl.bindVertexArray(m.gvao);gl.bindBuffer(gl.ARRAY_BUFFER,quad);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,8,0);
 let buf=gl.createBuffer();m.buffers.push(buf);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,glyphData,gl.STATIC_DRAW);
 [[1,3,0],[2,3,12],[3,3,24],[4,3,36],[5,4,48],[6,3,64]].forEach(([i,n,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,76,o);gl.vertexAttribDivisor(i,1);});
 gl.bindVertexArray(m.mvao);buf=gl.createBuffer();m.buffers.push(buf);gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,meshData,gl.STATIC_DRAW);
 [[0,3,0],[1,3,12],[2,2,24]].forEach(([i,n,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,n,gl.FLOAT,false,32,o);});
 buf=gl.createBuffer();m.buffers.push(buf);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,buf);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,ix,gl.STATIC_DRAW);
 cleanup(model);model=m;kind=kindNext;yaw=pitch=0;zoom=1;focusTarget=focusAz=null;time=0;loading.hidden=true;fallback.hidden=true;label();
 if(!matchMedia("(prefers-reduced-motion: reduce)").matches)restart();else{time=12;invalidate();}
 document.documentElement.dataset.ready="true";document.documentElement.dataset.flower=kind;
 }catch(e){if(id===loadId){error("No se pudo cargar la flor. Intenta recargar la página.");console.error(e);}}
}
function label(){if(!manifest)return;$("stageLabel").textContent=manifest.flowers[kind].title.toUpperCase()+" · "+$("color").selectedOptions[0].text.toUpperCase();}
function draw(){
 if(!model)return;
 if(playing){time=Math.min(15,(performance.now()-start)/1000);if(time>=15){playing=false;$("play").textContent="▶";$("play").setAttribute("aria-label","Reproducir");}}
 const box=canvas.getBoundingClientRect(),r=Math.min(devicePixelRatio||1,1.6,1500/Math.max(box.width,box.height,1)),w=Math.max(1,Math.round(box.width*r)),h=Math.max(1,Math.round(box.height*r));if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
 const az=(focusAz??(-.55+1.05*ease((time+3)/19)+.10*Math.sin(.4*time)))+yaw;
 const el=clamp(.12+.38*ease((time-3)/8)+pitch,-1.42,1.42);
 const target=focusTarget??[0,-.66+.30*ease(time/5),0];
 const factor={rosa:1,loto:1.18,dalia:1.16,tulipan:.91,hortensia:1.04}[kind];
 const distance=(8.6+.90*ease(time/6))*zoom*factor*Math.max(1,.60/(w/h));
 const eye=[target[0]+distance*Math.sin(az)*Math.cos(el),target[1]+distance*Math.sin(el),target[2]+distance*Math.cos(az)*Math.cos(el)];
 const vp=new Float32Array(mul(perspective(w/h),lookAt(eye,target)));let pal=new Float32Array([...palette,...LEAF].flat());
 gl.viewport(0,0,w,h);gl.clearColor(0,0,0,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.disable(gl.BLEND);
 gl.useProgram(meshProgram.p);gl.uniformMatrix4fv(meshProgram.u.vp,false,vp);gl.uniform1f(meshProgram.u.clock,time);gl.uniform3fv(meshProgram.u["palette[0]"],pal.subarray(0,12));gl.bindVertexArray(model.mvao);gl.drawElements(gl.TRIANGLES,model.indices,gl.UNSIGNED_INT,0);
 gl.useProgram(glyphProgram.p);gl.uniformMatrix4fv(glyphProgram.u.vp,false,vp);gl.uniform1f(glyphProgram.u.clock,time);gl.uniform3fv(glyphProgram.u.eye,eye);gl.uniform3fv(glyphProgram.u["palette[0]"],pal);gl.uniform1i(glyphProgram.u.atlas,0);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,atlas);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE);gl.depthMask(false);gl.bindVertexArray(model.gvao);gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,model.count);gl.depthMask(true);gl.disable(gl.BLEND);
 $("timeline").value=time;$("time").textContent=time.toFixed(1)+" s";
 if(playing)invalidate();
}
function invalidate(){if(scheduled||!model)return;scheduled=true;requestAnimationFrame(()=>{scheduled=false;draw();});}
function pause(){playing=false;$("play").textContent="▶";$("play").setAttribute("aria-label","Reproducir");}
function restart(){if(!model)return;focusTarget=focusAz=null;yaw=pitch=0;zoom=1;time=0;start=performance.now();playing=true;$("play").textContent="❚❚";$("play").setAttribute("aria-label","Pausar");invalidate();}
$("play").onclick=()=>{if(!model)return;if(playing)pause();else{if(time>=15)time=0;start=performance.now()-time*1000;playing=true;$("play").textContent="❚❚";$("play").setAttribute("aria-label","Pausar");invalidate();}};
$("replay").onclick=restart;$("timeline").oninput=()=>{pause();time=+$("timeline").value;invalidate();};
$("full").onclick=()=>{pause();time=12;yaw=pitch=0;zoom=1;focusTarget=focusAz=null;invalidate();};
$("reset").onclick=()=>{yaw=pitch=0;zoom=1;focusTarget=focusAz=null;invalidate();};
$("focusPetal").onclick=()=>{if(!model)return;pause();time=12;focusTarget=model.petalCenters[+$("languageSelect").value];focusAz=Math.atan2(focusTarget[0],focusTarget[2]);yaw=0;pitch=.16;zoom=.34;invalidate();};
function scale(f){pause();zoom=clamp(zoom*f,.25,2.5);invalidate();}
$("near").onclick=()=>scale(.80);$("far").onclick=()=>scale(1.25);$("color").onchange=()=>{color=$("color").value;setPalette();};$("custom").oninput=()=>{color="custom";$("color").value=color;setPalette();};
$("flower").onchange=()=>load($("flower").value);
const pointers=new Map();let prevDist=0;
canvas.addEventListener("pointerdown",e=>{pause();canvas.setPointerCapture(e.pointerId);pointers.set(e.pointerId,[e.clientX,e.clientY]);prevDist=0;});
canvas.addEventListener("pointermove",e=>{if(!pointers.has(e.pointerId))return;const prev=pointers.get(e.pointerId);pointers.set(e.pointerId,[e.clientX,e.clientY]);if(pointers.size>=2){const [a,b]=[...pointers.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);if(prevDist>0)scale(prevDist/d);prevDist=d;}else{yaw+=(prev[0]-e.clientX)*.009;pitch=clamp(pitch+(e.clientY-prev[1])*.009,-1.35,1.35);invalidate();}});
function lift(e){pointers.delete(e.pointerId);prevDist=0;}canvas.addEventListener("pointerup",lift);canvas.addEventListener("pointercancel",lift);canvas.addEventListener("wheel",e=>{e.preventDefault();scale(Math.exp(clamp(e.deltaY,-200,200)*.0015));},{passive:false});
new ResizeObserver(invalidate).observe(canvas);
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();pause();error("La GPU necesita descansar un momento. Recarga la página para volver a animar la flor.");});
async function main(){
 const r=await fetch("manifest.json");if(!r.ok)throw Error("No se encontró el modelo");
 manifest=await r.json();Object.entries(manifest.flowers).forEach(([k,v])=>{$("flower").add(new Option(v.title,k));});
 manifest.languages.forEach(([l,p],i)=>{$("languageSelect").add(new Option(l,String(i)));});
 $("languageSelect").onchange=()=>{const [l,p]=manifest.languages[+$("languageSelect").value];$("language").textContent=l;$("phrase").textContent=p;};
 if(!gl){error("Tu navegador no dispone de WebGL 2. Aquí tienes la rosa para ti.");return;}
 initGL();await load("rosa");
}
main().catch(e=>{console.error(e);error("No pudimos iniciar la animación. Puedes ver esta rosa mientras tanto.");});