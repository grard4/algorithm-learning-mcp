"""独立 Manim 场景。运行 python film.py parabola 新目录，可加 --gif。"""
from pathlib import Path
import argparse, tempfile, shutil, subprocess, json, os
import imageio_ffmpeg, av
from matplotlib.mathtext import math_to_image
from manim import *

INK, BLUE, RED, MINT, GRID = '#182E48', '#225CBB', '#CA4B23', '#007D74', '#D9E3EE'
FONT='Microsoft YaHei'
CASES={
 'rotate': ('三角形的旋转', r'R_\theta(x,y)=(x\cos\theta-y\sin\theta,\ x\sin\theta+y\cos\theta)', '绕原点逆时针旋转，边长保持不变'),
 'parabola': ('二次项系数',r'y=ax^2', '符号决定开口方向，绝对值越大开口越窄'),
 'derivative': ('从割线到切线',r'f(x)=x^2,\quad \frac{f(1+h)-f(1)}{h}=2+h,\ h\ne 0', '固定点 P，令 Q 沿抛物线靠近 P'),
 'integral': ('曲线下的面积',r'\int_0^b x^2\,dx=\frac{b^3}{3}', '从零开始累积，阴影表示区间内的面积'),
 'circle': ('圆的参数方程',r'x=2\cos t,\quad y=2\sin t', '半径不变，虚线表示横、纵坐标的投影')}

def txt(s,size=24,c=INK):return Text(s,font=FONT,font_size=size,color=c,disable_ligatures=True)
def formula(s):
    f=Path(config.media_dir)/'formula.svg'
    math_to_image('$'+s+'$',str(f),format='svg',color=INK,dpi=144)
    m=SVGMobject(str(f)).scale_to_fit_height(.72)
    if m.width>8.7:m.scale_to_fit_width(8.7)
    return m

def scene_for(kind):
 class Lesson(Scene):
    def construct(self):
        heading,equation,note=CASES[kind]
        self.add(txt(heading,32).move_to([-4.7,3.36,0]),formula(equation).move_to([1.9,3.34,0]),Line([-6.55,2.8,0],[6.55,2.8,0],color=GRID,stroke_width=2))
        def chart(x0,x1,y0,y1,unit):
            ax=Axes(x_range=[x0,x1,1],y_range=[y0,y1,1],x_length=(x1-x0)*unit,y_length=(y1-y0)*unit,axis_config={'color':INK,'include_ticks':False,'stroke_width':2,'tip_width':.13,'tip_height':.14}).move_to([0,-.12,0]);p=ax.c2p
            for x in range(x0+1,x1):
                if x and kind!="rotate":self.add(Line(p(x,y0),p(x,y1),color=GRID,stroke_width=1),txt(str(x),15).next_to(p(x,0),DOWN,buff=.09))
            for y in range(y0+1,y1):
                if y and kind!="rotate":self.add(Line(p(x0,y),p(x1,y),color=GRID,stroke_width=1),txt(str(y),15).next_to(p(0,y),LEFT,buff=.1))
            self.add(ax,txt('x',19).next_to(p(x1,0),RIGHT,buff=.1),txt('y',19).next_to(p(0,y1),LEFT,buff=.15),txt('O',15).next_to(p(0,0),DL,buff=.08));return ax
        def run(start,stops,draw,caption):
            v=ValueTracker(start);self.add(always_redraw(lambda:draw(v.get_value())))
            self.add(always_redraw(lambda:txt(caption(v.get_value()),23,RED).move_to([-4.55,-3.42,0])),txt(note,21).move_to([2.1,-3.42,0]));self.wait(.55)
            for end,seconds in stops:
                self.play(v.animate.set_value(end),run_time=seconds,rate_func=smooth);self.wait(.42)
            self.wait(.55)
        if kind=='rotate':
            ax=chart(-5,5,-3,3,.82);p=ax.c2p
            pts=[p(.6,.4),p(2.5,.4),p(1.5,1.8)]
            base=Polygon(*pts,color=BLUE,fill_opacity=.09,stroke_width=3);self.add(base)
            def draw(t):
                m=base.copy().set_color(RED).set_fill(opacity=.2).rotate(t,about_point=p(0,0));q=m.get_vertices()
                return VGroup(m,DashedLine(p(0,0),q[1],color=MINT),*[Dot(z,color=RED,radius=.065) for z in q])
            run(0,[(PI/2,2),(PI,2)],draw,lambda t:f'θ = {t/DEGREES:.0f}°')
        elif kind=='parabola':
            ax=chart(-6,6,-4,4,.61);p=ax.c2p
            def draw(a):
                r=min(5.65,np.sqrt(3.92/max(1e-9,abs(a))))
                return VGroup(ax.plot(lambda x:a*x*x,x_range=[-r,r,.025],color=BLUE,stroke_width=5),Dot(p(1,a),color=RED),Dot(p(-1,a),color=RED))
            run(.4,[(2,1.55),(0,1.6),(-1.4,1.65)],draw,lambda a:f'a = {a:.2f}'+('   退化为直线' if a==0 else ''))
        elif kind in ('derivative','integral'):
            ax=chart(-4,5,-1,5,.81);p=ax.c2p
            self.add(ax.plot(lambda x:x*x,x_range=[-2.2,2.2,.02],color=BLUE,stroke_width=4))
            if kind=='derivative':
                P=p(1,1);self.add(txt('P',20).next_to(P,RIGHT,buff=.17))
                def draw(h):
                    k=2+h;Q=p(1+h,(1+h)**2)
                    pair=VGroup(Line(p(1-1.9/k,-.9),p(1+3.85/k,4.85),color=RED),Dot(P,color=MINT))
                    if h>.05:pair.add(Dot(Q,color=RED),txt('Q',19,RED).next_to(Q,RIGHT,buff=.14))
                    return pair
                run(1.1,[(.4,1.75),(0,2.6)],draw,lambda h:f'h = {h:.2f}   斜率 = {2+h:.2f}' if h else '切线斜率  f ′(1) = 2')
            else:
                def draw(b):
                    q=p(b,b*b)
                    return VGroup(Polygon(p(b,0),*[p(t,t*t) for t in np.linspace(0,b,90)],fill_color=MINT,fill_opacity=.35,stroke_width=0),Line(p(b,0),q,color=RED),Dot(q,color=RED))
                run(.25,[(1,1.85),(2,2.4)],draw,lambda b:f'b = {b:.2f}    面积 ≈ {b**3/3:.3f}')
        else:
            ax=chart(-5,5,-3,3,.82);p=ax.c2p;self.add(Circle(radius=1.64,color=GRID).move_to(p(0,0)))
            def draw(t):
                x,y=2*np.cos(t),2*np.sin(t);q=p(x,y);m=VGroup(Line(p(0,0),q,color=RED))
                if t>.001:m.add(Arc(radius=1.64,angle=t,arc_center=p(0,0),color=BLUE))
                for z in [p(x,0),p(0,y)]:
                    if np.linalg.norm(q-z)>.01:m.add(DashedLine(z,q,color=MINT,stroke_width=3))
                return m.add(Dot(q,color=RED))
            run(0,[(TAU,5)],draw,lambda t:f't = {t/PI:.2f}π')
 return Lesson

def render(kind,out,gif=False):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    shutil.copy2(__file__,out/'film.py')
    with tempfile.TemporaryDirectory() as tmp, tempconfig(dict(media_dir=tmp,quality='medium_quality',pixel_width=1280,pixel_height=720,frame_rate=24,disable_caching=True,background_color='#FFFFFF',verbosity='ERROR',progress_bar='none',output_file=kind)):
        scene=scene_for(kind)();scene.render()
        dst=out/'movie.mp4';shutil.copy2(scene.renderer.file_writer.movie_file_path,dst);shutil.copy2(Path(tmp)/'formula.svg',out/'formula.svg')
    with av.open(str(dst)) as movie:
        stream=movie.streams.video[0];n=stream.frames;count=0
        for i,frame in enumerate(movie.decode(video=0)):
            count+=1
            if i in [0,n//2,n-1]:frame.to_image().save(out/('start.png' if i==0 else 'end.png' if i==n-1 else 'poster.png'))
        assert n==count and n>72
        (out/'render.json').write_text(json.dumps(dict(case=kind,frames=n,fps=float(stream.average_rate),size=[frame.width,frame.height]),indent=2))
    if gif:subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-i',str(dst),'-vf','fps=12,scale=800:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse','-loop','0',str(out/'movie.gif')],check=True)
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('kind',choices=[*CASES,'all']);cli.add_argument('out');cli.add_argument('--gif',action='store_true');a=cli.parse_args()
    if a.kind=='all':
        for k in CASES:render(k,Path(a.out)/k,a.gif)
    else:render(a.kind,a.out,a.gif)
