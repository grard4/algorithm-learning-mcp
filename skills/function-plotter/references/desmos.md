# Desmos 图形计算器

已访问[网页](https://www.desmos.com/calculator)，以下为 [API v1.12](https://www.desmos.com/api/v1.12/docs/index.html) 和[帮助中心](https://help.desmos.com/) 路径，未实测网站输入、嵌入和导出。不要调用网页内部对象。先核对 [API 条款](https://www.desmos.com/api-terms) 和自己的授权；没有 Key 时交付表达式清单和本地渲染。

- 每行一个式子：`y=x^2`、`y=2x+3`、`(-1,1)`、`(3,9)`；点选曲线看特殊点，需稳定标注时显式输入点并开启标签。扳手设置横纵范围与步长，确保等比例需求。比较 `y<=x^2` 与 `y<x^2` 的边界。
- 输入 `a=1` 再 `y=ax^2`，设滑块范围与步长。参数式 `(cos(t),sin(t))` 设置 t 从 0 到 2π；极坐标 `r=2cos(3θ)`；隐式 `x^2+y^2=9`。限制域 `y=x^2{x>0}`。
- 插入表格填 x₁、y₁，输入 `y_1 ~ m x_1 + b` 拟合；报告单位、残差和样本覆盖，拟合不当成恒等式。用数值残差和极值计算复核。

在自有 Key 获准加载官方 calculator.js 并准备好有尺寸的容器后，按文档接入：

```js
const graph = Desmos.GraphingCalculator(document.getElementById('graph'));
const rows=['y=x^2','y=2x+3','(-1,1)','(3,9)'];
rows.forEach((latex,i)=>graph.setExpression({id:`q${i}`,latex,showLabel:i>=2}));
graph.setMathBounds({left:-8,right:10,bottom:-2,top:10});
const state=graph.getState(); // 原样保存，恢复时 graph.setState(state)
graph.asyncScreenshot({format:'svg',width:960,height:640}, data=>console.log(data.length));
```

数学表达式用 LaTeX 时 JS 字符串需双写反斜线或用 String.raw。图像异步回调后再落盘，PNG 可用相应格式选项。不要把授权密钥打包进成果。3D 是 [独立接口](https://www.desmos.com/api/v1.12/docs/3d.html)。
