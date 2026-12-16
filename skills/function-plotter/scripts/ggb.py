"""将自行审核的英文命令列表交给 GeoGebra Classic 官方嵌入版。需网络。"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,base64,argparse,zipfile,shutil

def make(out,src=None):
    out=Path(out).absolute();out.mkdir(parents=True,exist_ok=False)
    html=(Path(__file__).resolve().parents[1]/'assets/geogebra.html').read_text(encoding='utf8')
    if src:
        data=json.loads(Path(src).read_text(encoding='utf-8-sig'));commands=data['commands']
        if not all(isinstance(x,str) for x in commands):raise ValueError('commands 必须是字符串列表')
        config=json.dumps(data,ensure_ascii=False,allow_nan=False).replace('<','\\u003c')
        html=html[:html.index('const cmds=')]+'''const job='''+config+''';
new GGBApplet({appName:'classic',width:960,height:640,showToolBar:true,appletOnLoad(g){
 g.setCoordSystem(...(job.range||[-6,6,-4,4]));g.setGridVisible(!!job.grid);g.setAxesVisible(!!job.axes,!!job.axes);
 window.ok=job.commands.map(cmd=>g.evalCommand(cmd));window.boardApi=g;}},true).inject('board');</script>'''
        shutil.copy2(src,out/'job.json')
    pagefile=out/'index.html';pagefile.write_text(html,encoding='utf8')
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome');p=b.new_page();p.goto(pagefile.as_uri(),wait_until='domcontentloaded');p.wait_for_function('!!window.boardApi',timeout=90000)
        check=p.evaluate('ok');assert all(check),check
        p.wait_for_timeout(650)
        for ext,call in [('ggb','boardApi.getBase64(r)'),('svg','boardApi.exportSVG(r)'),('png','r(boardApi.getPNGBase64(2,false,150))')]:
            val=p.evaluate('Promise.race([new Promise(r=>'+call+'),new Promise((r,j)=>setTimeout(()=>j(Error("export timeout")),20000))])')
            (out/('figure.'+ext)).write_bytes(val.encode() if ext=='svg' else base64.b64decode(val))
        with zipfile.ZipFile(out/'figure.ggb') as z:assert 'geogebra.xml' in z.namelist()
        print('成功命令数',len(check));b.close()
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('out');cli.add_argument('--config');a=cli.parse_args();make(a.out,a.config)
