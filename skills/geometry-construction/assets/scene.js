// 自由点用空心圆，构造点用实心圆。所有约束按当前坐标重新求值。
const titles={altitudes:'三角形的高与垂心',tangent:'半径与切线',circles:'内切圆和外接圆',diagonals:'平行四边形的对角线',nine:'九点圆与欧拉线'};
if(!titles[kind])throw Error('未知几何场景');
init(titles[kind],'拖动空心点改变构型。避免点重合、三点共线或将关键点移出画面；复位可恢复初始构型。',kind==='circles'?[-6.6,3.6,6.6,-5.2]:[-6,4,6,-4]);
const foot=(x,a,z)=>add(a,mul(sub(z,a),dot(sub(x,a),sub(z,a))/dot(sub(z,a),sub(z,a))));
const dist=(x,a,z)=>norm(sub(x,foot(x,a,z)));
function free(n,v,dx,dy){return point(n,P[n]||v,blue,dx,dy,true)}
function circle(o,r,c){return b.create('circle',[o,r],{strokeWidth:3,strokeColor:c,highlight:false,fixed:true})}
function right(o,a,z){const at=i=>{let u=mul(unit(sub(a(),o())),.19),v=mul(unit(sub(z(),o())),.19);return add(o(),[u,add(u,v),v][i])};for(let i=0;i<2;i++)line(point('',()=>at(i),ink).setAttribute({visible:false}),point('',()=>at(i+1),ink).setAttribute({visible:false}),gray,0,1.6)}
function poly(ps){b.create('polygon',ps,{fillColor:blue,fillOpacity:.035,borders:{strokeWidth:3,strokeColor:ink,highlight:false},hasInnerPoints:false,highlight:false})}
let check,mover;
if(kind==='tangent'){
 const O=free('O',[-.8,-.45],-28,-14),T=free('T',[1.6,1.35],13,15),r=()=>sub(xy(T),xy(O)),q=()=>add(xy(T),rot(r()));mover=T;
 const U=point('',q);U.setAttribute({visible:false});const k=circle(O,T,blue);line(O,T,teal);line(T,U,red,0,3,'line');right(()=>xy(T),()=>xy(O),q);
 text(()=>mid(xy(T),xy(O))[0]-.7,()=>mid(xy(T),xy(O))[1]+.4,()=>`r = ${norm(r()).toFixed(2)}`,teal);text(-5.6,3.5,'OT ⟂ 切线',red);
 check=()=>[dot(r(),sub(xy(U),xy(T))),k.Radius()-norm(r()),dist(xy(O),xy(T),xy(U))-k.Radius()];
}else if(kind==='diagonals'){
 const A=free('A',[-4.2,-2],-22,-18),B=free('B',[1.9,-2],10,-18),D=free('D',[-2,2],-25,18),C=point('C',()=>sub(add(xy(B),xy(D)),xy(A))),M=point('M',()=>mid(xy(A),xy(C)),red,-8,27);mover=D;
 poly([A,B,C,D]);line(A,C,teal,0,2.6);line(B,D,blue,0,2.6);text(-5.6,3.4,'AM = MC     ·     BM = MD',teal);
 check=()=>[norm(sub(mid(xy(B),xy(D)),xy(M))),norm(sub(sub(xy(C),xy(D)),sub(xy(B),xy(A))))];
}else{
 const A=free('A',[-1,2.65],-20,24),B=free('B',[-3.6,-1.9],-27,-14),C=free('C',[3.45,-1.9],12,-14),V=[A,B,C];mover=A;poly(V);
 const X=i=>xy(V[i%3]),F=i=>foot(X(i),X(i+1),X(i+2)),len=i=>norm(sub(X(i+1),X(i+2)));
 function center(){let a=X(0),u=sub(X(1),a),v=sub(X(2),a),det=u[0]*v[1]-u[1]*v[0];if(Math.abs(det)<1e-8)return [NaN,NaN];return add(a,mul(sub(mul(rot(u),dot(v,v)),mul(rot(v),dot(u,u))),.5/det))}
 const orth=()=>sub(add(add(X(0),X(1)),X(2)),mul(center(),2));
 if(kind==='circles'){
 const O=point('O',center,blue,12,-18),I=point('I',()=>mul([0,1,2].reduce((p,i)=>add(p,mul(X(i),len(i))),[0,0]),1/(len(0)+len(1)+len(2))),red,-20,15);
 const T=point('T',()=>foot(xy(I),X(1),X(2)),red,-7,-21);const outer=circle(O,A,blue),inner=circle(I,T,red);line(I,T,red,2,2);line(O,C,blue,2,2);right(()=>xy(T),()=>xy(I),()=>X(2));
 check=()=>[0,1,2].flatMap(i=>[norm(sub(X(i),xy(O)))-outer.Radius(),dist(xy(I),X(i+1),X(i+2))-inner.Radius()]);
 }else{
 const H=point('H',orth,red,-33,0),nine=kind==='nine';let extra=()=>[];
 const feet=V.map((v,i)=>{const d=point(nine?'':'DEF'[i],()=>F(i),teal,[-7,14,-26][i],[-23,13,13][i]);line(v,d,teal,2,2.2);if(!nine){right(()=>F(i),()=>X(i),()=>X(i+1));
 // 钝角时延长边和高，保留垂足及垂心。
 const ext=point('',()=>{let f=F(i),u=X(i+1),v=X(i+2);return dot(sub(f,u),sub(f,v))<0?f:(norm(sub(f,u))<norm(sub(f,v))?u:v)});ext.setAttribute({visible:false});line(d,ext,gray,2,1.4);
 line(d,H,teal,2,2.2)}return d});
 if(nine){const O=point('O',center,blue,12,-18),N=point('N',()=>mid(xy(O),xy(H)),red,11,16);line(O,H,red,0,2);const k=circle(N,feet[0],red);const pts=feet.slice();V.forEach((v,i)=>{pts.push(point('',()=>mid(X(i+1),X(i+2)),blue),point('',()=>mid(X(i),xy(H)),red))});extra=()=>[...pts.map(p=>norm(sub(xy(p),xy(N)))-k.Radius()),k.Radius()*2-norm(sub(X(0),xy(O)))];text(-5.6,3.5,'边中点',blue,18);text(-4.5,3.5,'垂足',teal,18);text(-3.65,3.5,'顶点与 H 的中点',red,18)}
 check=()=>[...feet.flatMap((p,i)=>[dot(sub(X(i),xy(H)),sub(X(i+1),X(i+2))),dist(xy(p),X(i+1),X(i+2)),dot(sub(X(i),xy(p)),sub(X(i+1),X(i+2)))]),...extra()];
 }
}
b.fullUpdate();function verify(){let a=check(),p=xy(mover);mover.moveTo(add(p,[.48,-.3]),0);b.fullUpdate();let z=check(),delta=norm(sub(p,xy(mover)));let max=Math.max(...a.concat(z).map(Math.abs));return {ok:max<1e-7&&delta>.1,initial:a,after:z,delta,max}}
