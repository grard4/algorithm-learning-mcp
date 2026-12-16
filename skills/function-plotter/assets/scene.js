const titles={intersections:'抛物线与直线的交点',waves:'正弦与余弦',piecewise:'分段函数的端点',ellipse:'椭圆的焦点和准线',field:'旋转场、隐式圆和参数曲线',polar:'极坐标玫瑰线'};
const limits={intersections:[-9,11,10.5,-2],waves:[-7.5,5,7.5,-5],piecewise:[-6,5,6,-3],ellipse:[-8.1,5.4,8.1,-5.4]};
if(!titles[kind])throw Error('未知函数场景');
init(titles[kind],'两轴使用相同单位长度。修改源文件中的参数和范围后重新导出。',limits[kind]||[-6,4,6,-4]);
const [L,T,R,B]=b.getBoundingBox(),u=(R-L)/960,pi=Math.PI;
function axis(){
 for(let x=Math.ceil(L+.3);x<R-.25;x++)if(x&&kind!=='waves'){line([x,B],[x,T],'#e1e8ee',0,1);text(x-.11,kind==='ellipse'&&Math.abs(x)===4?-.8:-.38,String(x),gray,15)}
 for(let y=Math.ceil(B+.3);y<T-.25;y++)if(y){line([L,y],[R,y],'#e1e8ee',0,1);text(-u*(y<0?29:21),y,String(y),gray,15)}
 if(kind==='waves')for(let k=-4;k<=4;k++)if(k){let x=k*pi/2;line([x,B],[x,T],'#e1e8ee',0,1);text(x-.25,-1.48,(k<0?'−':'')+['','π/2','π','3π/2','2π'][Math.abs(k)],gray,16)}
 line([L,0],[R-.08,0],ink,0,1.6,'arrow');line([0,B],[0,T-.08],ink,0,1.6,'arrow');text(R-.47,.32,'x');text(.2,T-.35,'y');text(-.4,kind==='waves'?-.7:-.36,'O',gray,16)
}
axis();let checks=[];
function graph(f,c,a=L,z=R){return b.create('functiongraph',[f,a,z],{strokeWidth:3.5,strokeColor:c,highlight:false})}
function key(s,c,row=0){text(L+27*u,T-(37+34*row)*u,s,c,21)}
if(kind==='intersections'){
 const m=P.m??2,k=P.k??3,disc=m*m+4*k;if(disc<0)throw Error('无实交点，请改用一般曲线模板');
 const f=graph(x=>x*x,blue),g=graph(x=>m*x+k,teal);key('y = x²',blue);key(`y = ${m}x ${k>=0?'+':'−'} ${Math.abs(k)}`,teal,1);
 for(const x of new Set([(m-Math.sqrt(disc))/2,(m+Math.sqrt(disc))/2])){
  const y=x*x,fmt=t=>+t.toFixed(4),q=point(`(${fmt(x)}, ${fmt(y)})`,[x,y],red,x<0?-95:18,22);
  checks.push(f.Y(x)-q.Y(),g.Y(x)-q.Y(),x>L&&x<R&&y>B&&y<T?0:1)
 }
}else if(kind==='waves'){
 const f=graph(Math.sin,blue),g=graph(Math.cos,teal);key('y = sin x',blue);key('y = cos x',teal,1);
 for(let i=-2;i<=1;i++){const x=pi/4+pi*i;point('',[x,Math.sin(x)],red);checks.push(f.Y(x)-g.Y(x))}text(.65,-2.7,'交点横坐标   x = π/4 + kπ，k 为整数',red,18)
}else if(kind==='piecewise'){
 const f=graph(x=>x+2,blue,L,0),g=graph(x=>x*x-1,teal,0,Math.sqrt(T+1));key('y = x + 2      (x < 0)',blue);key('y = x² − 1     (x ≥ 0)',teal,1);
 const o=point('(0, 2)',[0,2],blue,16,12);o.setAttribute({fillColor:'white',size:5,strokeWidth:3});const d=point('(0, −1)',[0,-1],teal,15,-22);checks.push(f.Y(0)-o.Y(),g.Y(0)-d.Y(),g.Y(0)+1)
}else if(kind==='ellipse'){
 const a=4,c=3,h=Math.sqrt(7),d=a*a/c;key('x²/16 + y²/7 = 1',blue);text(1,T-.65,'e = 3/4',gray);
 b.create('curve',[t=>a*Math.cos(t),t=>h*Math.sin(t),0,2*pi],{strokeWidth:3,strokeColor:blue});
 for(const i of [-1,1]){line([i*d,B+1],[i*d,T-1.25],teal,2,2.5);text(i*d-.8,B+.47,`x = ${i<0?'−':''}16/3`,teal,18);point(i<0?'F₁':'F₂',[i*c,0],red,i>0?12:-10,24)}
 const q=[2,Math.sqrt(21)/2];point('P',q,blue,10,22);line(q,[c,0],red,0,2);line(q,[d,q[1]],teal,2,2);
 for(let i=0;i<=100;i++){const t=i*pi/50,p=[a*Math.cos(t),h*Math.sin(t)];checks.push(norm(sub(p,[c,0]))/(d-p[0])-c/a)}
}else if(kind==='field'){
 b.create('vectorfield',[(x,y)=>[-y,x],[-5,10,5],[-3,6,3]],{scale:.16,strokeColor:teal,arrowhead:{enabled:true,size:6}});
 b.create('implicitcurve',[(x,y)=>x*x+y*y-4],{strokeColor:blue,strokeWidth:3});b.create('curve',[t=>3*Math.cos(t),t=>Math.sin(t),0,2*pi],{strokeColor:red,strokeWidth:3});b.create('arrow',[[1,1],[0,2]],{strokeColor:ink,strokeWidth:3});checks.push(dot([1,1],[-1,1]));
}else{
 const r=t=>3*Math.cos(3*t);b.create('curve',[t=>r(t)*Math.cos(t),t=>r(t)*Math.sin(t),0,pi],{strokeColor:blue,strokeWidth:3});key('r = 3 cos(3θ)',blue);checks.push(r(0)-3)
}
b.fullUpdate();function verify(){const max=Math.max(...checks.map(Math.abs));return {ok:max<1e-8,max,samples:checks.length,bounds:[L,T,R,B]}}
