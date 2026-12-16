init('三角形的角与边','拖动 A、B 或 C，角度和长度同步更新。',[-6,4,6,-4]);
const A=point('A',[-3,-2],blue,-23,-15,true),B=point('B',[3,-2],blue,12,-16,true),C=point('C',[1,2],blue,9,15,true);
line(A,B);line(B,C);line(C,A);const angle=()=>{let u=sub(xy(B),xy(A)),v=sub(xy(C),xy(A));return Math.acos(Math.max(-1,Math.min(1,dot(unit(u),unit(v)))))*180/Math.PI};
b.create('angle',[B,A,C],{radius:.7,name:'',withLabel:false,fillColor:teal,strokeColor:teal});
text(-5.55,3.4,()=>`∠BAC = ${angle().toFixed(1)}°`,teal);text(-5.55,2.9,()=>`AB = ${A.Dist(B).toFixed(2)}`,blue);
function verify(){const alpha=angle();C.moveTo([-3,2],0);b.fullUpdate();return {ok:Math.abs(alpha-45)<1e-8&&Math.abs(angle()-90)<1e-8&&Math.abs(A.Dist(B)-6)<1e-8,alpha,after:angle()}}
