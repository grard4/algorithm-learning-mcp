// 把 Graphviz 的离线后端与原有的边表转换器封装为标准输入输出。
const {readFileSync} = require('node:fs');
const input=JSON.parse(readFileSync(0,'utf8'));
async function build(){
  if(input.dot){
    const viz=await require('../assets/viz.cjs').instance();
    const r=viz.render(input.dot,{engine:input.engine,format:'svg'});
    if(r.status!=='success') throw Error(JSON.stringify(r.errors));
    return {svg:r.output, warnings:r.errors.map(e=>e.message),version:viz.graphvizVersion};
  }
  const {fromEdgeList}=require('../assets/to-elements.js');
  const r=fromEdgeList(input.edges,input.nodes,{source:'u',target:'v'});
  if(r.warnings.length) throw Error(r.warnings.join(';'));
  return r.elements;
}
build().then(r=>process.stdout.write(JSON.stringify(r)));
