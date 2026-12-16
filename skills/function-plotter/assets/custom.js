// 将自己的表达式改写成显式 JS 数学函数；不对来自用户的字符串执行 eval。
init('有理函数、渐近线与切线','虚线为渐近线；蓝线在极点处分两支绘制。',[-6,4,6,-4],true);
const f=x=>1/(x-1)+1;
for(const [lo,hi] of [[-6,.99],[1.01,6]])b.create('functiongraph',[f,lo,hi],{strokeColor:blue,strokeWidth:3});
line([1,-4],[1,4],gray,2,2);line([-6,1],[6,1],gray,2,2);
line([2,2],[3,1],teal,0,2,'line');point('P (2, 2)',[2,f(2)],red,14,24);
text(-5.6,3.4,'y = 1/(x − 1) + 1',blue);text(-5.6,2.95,'切线   y = 4 − x',teal);
function verify(){const m=(f(2.0001)-f(1.9999))/.0002;return {ok:f(2)===2&&Math.abs(m+1)<1e-6,slope:m}}
