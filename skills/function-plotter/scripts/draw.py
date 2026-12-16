"""在新目录打包独立 HTML，并从 SVG 渲染 2 倍 PNG。仅运行自己审阅过的 JS。"""
from pathlib import Path
import argparse, base64, json, shutil, re
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def make(case,out,config,source=None):
    if not re.fullmatch('[a-z0-9-]+',case):raise ValueError(case)
    out=Path(out).absolute();out.mkdir(parents=True,exist_ok=False)
    for name in ['jsxgraphcore.js','LICENSE.MIT','jsxgraphcore.js.LICENSE.txt','board.js']:
        shutil.copy2(ROOT/'assets'/name,out/name)
    shutil.copy2(source or ROOT/'assets'/'scene.js',out/'scene.js')
    options=json.dumps(dict(case=case,params=config),ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
    (out/'index.html').write_text('''<!doctype html><html lang="zh"><meta charset="utf-8"><title>数学画板</title>
<style>body{font:17px system-ui;color:#193449;background:#f3f6fa}main{width:960px;margin:24px auto}#box{position:relative;width:960px;height:640px;background:white;overflow:hidden;touch-action:none}button{font:inherit;padding:6px 14px;color:#125589;background:white;border:1px solid #c5d7df;border-radius:6px}</style>
<main><h2 id="heading"></h2><div id="box"></div><p id="note"></p><button onclick="saveSVG()">下载当前 SVG</button> <button onclick="location.reload()">复位</button></main>
<script src="jsxgraphcore.js"></script><script>const spec='''+options+''';</script><script src="board.js"></script><script src="scene.js"></script></html>''',encoding='utf8')
    with sync_playwright() as pw:
        try:b=pw.chromium.launch(channel='chrome')
        except Exception:b=pw.chromium.launch()
        page=b.new_page(viewport=dict(width=1200,height=900));page.context.set_offline(True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto((out/'index.html').as_uri());page.evaluate('document.fonts.ready')
        if errors:raise ValueError(errors)
        svg=page.evaluate('svgString()');(out/'figure.svg').write_text(svg,encoding='utf8')
        png=page.evaluate('''async()=>{let i=new Image();i.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svgString());await i.decode();let c=document.createElement('canvas');c.width=1920;c.height=1280;let ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(i,0,0,c.width,c.height);return c.toDataURL().split(',')[1]}''');(out/'figure.png').write_bytes(base64.b64decode(png))
        report=page.evaluate('verify()');b.close()
        (out/'check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        if errors or not report.get('ok'):raise ValueError([errors,report])
        print(case,'OK')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case');p.add_argument('out');p.add_argument('--config',type=Path);p.add_argument('--scene',type=Path);a=p.parse_args();make(a.case,a.out,json.loads(a.config.read_text(encoding='utf-8-sig')) if a.config else {},a.scene)
