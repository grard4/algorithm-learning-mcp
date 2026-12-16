"""抛物面；改写 z 定义后同步更改标题、等高线和验证。"""
from pathlib import Path
import argparse, shutil, json
import numpy as np
import plotly.graph_objects as go
from plotly.io import write_image

def draw(out,r):
    if not 0<r<=100:raise ValueError('范围半径须在 (0,100]')
    out=Path(out).absolute();out.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,out/'surface.py')
    x=np.linspace(-r,r,101);X,Y=np.meshgrid(x,x);Z=X**2+Y**2
    assert Z[50,50]==0 and np.isclose(Z.max(),2*r*r) and np.allclose(Z,Z.T) and np.allclose(Z[:,::-1],Z)
    fig=go.Figure(go.Surface(x=x,y=x,z=Z,colorscale=[[0,'#1d477c'],[.4,'#137e90'],[.7,'#55bcaa'],[1,'#f6d98e']],colorbar=dict(title='z',len=.68),contours_z=dict(show=True,start=0,end=2*r*r,size=r*r/4,color='white',width=1,project_z=True),hovertemplate='x=%{x:.2f}<br>y=%{y:.2f}<br>z=%{z:.3f}<extra></extra>'))
    fig.update_layout(title=dict(text='z = x² + y²',x=.5,font_size=30),font=dict(size=17,color='#173450'),width=1040,height=810,margin=dict(t=58,l=25,b=35,r=55),template='plotly_white',scene=dict(aspectmode='manual',aspectratio=dict(x=1,y=1,z=.93),camera=dict(eye=dict(x=1.48,y=1.4,z=1.12)),xaxis_title='x',yaxis_title='y',zaxis_title='z'))
    fig.write_html(out/'index.html',include_plotlyjs=True,config={'displaylogo':False});fig.write_json(out/'figure.json');write_image(fig,out/'figure.png',scale=2);write_image(fig,out/'figure.svg')
    (out/'check.json').write_text(json.dumps({'ok':True,'minimum':float(Z.min()),'maximum':float(Z.max()),'samples':Z.size}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('--radius',type=float,default=2);a=p.parse_args();draw(a.out,a.radius)
