"""用数学坐标直接输出矢量插图。"""
from pathlib import Path
import argparse,shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def draw(out,t):
    if not -1.8<=t<=1.8:raise ValueError('当前版面只支持 |t| ≤ 1.8')
    out=Path(out).absolute();out.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,out/'plate.py')
    x=np.linspace(-2.35,2.35,500);f=lambda x:x*x;g=lambda x:2*t*x-t*t
    assert np.isclose(f(t),g(t)) and np.isclose((f(t+.01)-f(t-.01))/.02,2*t)
    with plt.rc_context({'svg.fonttype':'path','font.size':14}):
        fig,ax=plt.subplots(figsize=(8,6),layout='constrained');ax.set(xlim=(-3.5,3.5),ylim=(-1,5));ax.set_aspect('equal');ax.grid(color='#e6edf2');ax.set_axisbelow(True)
        for k in ['right','top']:ax.spines[k].set_visible(False)
        ax.axhline(0,color='#6b849c',lw=1);ax.axvline(0,color='#6b849c',lw=1)
        ax.plot(x,f(x),lw=2.5,label=r'$y=x^2$',color='#215eb4');ax.plot(x,g(x),lw=2.5,label=fr'$y={2*t:g}x-{t*t:g}$',color='#00796e');ax.scatter([t],[f(t)],s=60,zorder=4,color='#c54121')
        ax.annotate(fr'$P({t:g}, {t*t:g})$',(t,f(t)),xytext=(24 if t>=0 else -100,0),textcoords='offset points',color='#c54121');ax.legend(ncol=2,loc='lower center',bbox_to_anchor=(.5,1),frameon=False);ax.set_xlabel('x');ax.set_ylabel('y',rotation=0)
        for ext in ['svg','png']:fig.savefig(out/('figure.'+ext),dpi=240)
        plt.close(fig)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out');p.add_argument('--at',type=float,default=1);a=p.parse_args();draw(a.out,a.at)
