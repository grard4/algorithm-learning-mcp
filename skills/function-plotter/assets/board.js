const blue='#215eb4',teal='#00796e',red='#c54121',ink='#17344b',gray='#617a8e';
const P=spec.params, kind=spec.case,box=document.getElementById('box');let b;
function init(title,note,bounds,axis=false){
 document.title=document.getElementById('heading').textContent=title;document.getElementById('note').textContent=note;
 JXG.Options.text.display='internal';
 b=JXG.JSXGraph.initBoard('box',{boundingbox:P.bounds||bounds,keepAspectRatio:true,axis,grid:false,showCopyright:false,showNavigation:false,renderer:'svg',pan:{enabled:false},zoom:{enabled:false},resize:{enabled:false}});
}
function svgString(){const s=box.querySelector('svg').cloneNode(true);s.setAttribute('viewBox','0 0 960 640');s.setAttribute('width',960);s.setAttribute('height',640);const bg=document.createElementNS(s.namespaceURI,'rect');bg.setAttribute('width','100%');bg.setAttribute('height','100%');bg.setAttribute('fill','white');s.prepend(bg);return new XMLSerializer().serializeToString(s)}
function saveSVG(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([svgString()],{type:'image/svg+xml'}));a.download=kind+'.svg';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
const xy=p=>[p.X(),p.Y()],add=([x,y],[u,v])=>[x+u,y+v],mul=([x,y],t)=>[x*t,y*t],sub=(p,q)=>add(p,mul(q,-1)),dot=([x,y],[u,v])=>x*u+y*v,norm=p=>Math.hypot(...p),unit=p=>mul(p,1/norm(p)),rot=([x,y])=>[-y,x],mid=(p,q)=>mul(add(p,q),.5);
function point(n,v,c=ink,dx=10,dy=12,free=false){return b.create('point',typeof v==='function'?[()=>v()[0],()=>v()[1]]:v,{name:n,withLabel:!!n,fixed:!free,size:free?4:3,strokeWidth:2,strokeColor:c,fillColor:free?'white':c,label:{fontSize:21,display:'internal',strokeColor:c,offset:[dx,dy],parse:false}})}
function text(x,y,s,c=ink,size=20){return b.create('text',[x,y,s],{fontSize:size,strokeColor:c,fixed:true,display:'internal',parse:false,highlight:false})}
function line(a,z,c=ink,dash=0,width=3,type='segment'){return b.create(type,[a,z],{layer:width===1?1:5,strokeWidth:width,strokeColor:c,dash,fixed:true,highlight:false})}
