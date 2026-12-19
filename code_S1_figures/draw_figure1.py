"""Reproduce Shipping–Aviation Figure 1 (centered a/b layout, Notes outside the artwork).

Python 3.11+; no pip dependencies. Use --render for optional Inkscape exports.
The schematic is drawn from vector primitives; it reads no model or data files.
"""
import argparse
import os
import shutil
import subprocess
from html import escape
from pathlib import Path
o=['<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="113.25mm" viewBox="0 0 1200 755">']
D='#23323B'; M='#465963'; A='#0076AB'; S='#00886B'; H='#BC5308'; LA='#E8F4F9'; LS='#E7F5EF'; LH='#FFF1E3'; N='#F2F5F6'; B='#CFDBDF'
def add(s): o.append(s)
def box(x,y,w,h,c,r=0,st='none'): add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{st}"/>')
def path(d,c=D,w=2,dash='',fill='none'): add(f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" stroke-dasharray="{dash}"/>')
def dot(x,y,c,r=5): add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def t(x,y,s,size=19,c=D,b=400,a='start'): add(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{b}" fill="{c}" text-anchor="{a}">{escape(s)}</text>')
def arrow(d,x,y,dx,dy,c,w=3): 
 path(d,c,w)
 path(f'M{x-10*dx+5*dy},{y-10*dy-5*dx} L{x},{y} L{x-10*dx-5*dy},{y-10*dy+5*dx}',c,w)
def pill(x,y,w,s,c,fg='white'):
 box(x,y,w,31,c,15.5);t(x+w/2,y+21,s,17,fg,700,'middle')
def icon(name,x,y,c):
 add(f'<g transform="translate({x} {y})">')
 if name=='plane':
  path('M-38 5 L-31 7 L-18 6 L-6 6 L-15 23 L-9 23 L6 6 L24 5 Q41 4 36 -1 Q32 -5 20 -5 L7 -5 L-11 -26 L-17 -25 L-8 -5 L-26 -5 L-34 -13 L-39 -13 L-36 -2 Z',c,2.5,fill='white')
  for xx in (11,17,23,29): dot(xx,0,c,1.4)
 if name=='ship':
  path('M-40 6 L37 6 L27 20 L-29 20 Z M-25 6 V-12 H-7 V6 M-23 -12 V-20 H-9 V-12 M-1 6 V-4 H14 V6 M15 6 V-4 H27 V6 M-21 -5 H-12 M-42 27 Q-36 23 -30 27 T-18 27 T-6 27 T6 27 T18 27 T30 27 T42 27',c,2.5)
 if name=='plant':
  path('M-37 19 V-1 L-18 -10 V-1 L0 -10 V-1 L18 -10 V19 Z M18 19 H37 V-24 H28 L25 19 M-27 7 H-20 M-10 7 H-3 M7 7 H14 M-41 19 H42',c,2.5)
 if name=='leaf':
  path('M-11 13 Q-24 -7 17 -15 Q17 16 -11 13 M-18 19 L9 -8 M-4 5 L-8 -4',c,2.5)
 add('</g>')
box(0,0,1200,755,'white')
t(30,43,'a)',24,D,700)
t(602,43,'Joint fuel production',24,D,700,'middle')
# Central physical mechanism
path('M456 71 H744 L792 183 V456 L738 503 H462 L408 456 V183 Z',B,1.4,fill=N)
icon('leaf',561,106,M);t(585,113,'Biomass',18,M,600)
arrow('M600 128 V153',600,153,0,1,M,2.2)
box(544,162,112,72,'white',13,B);icon('plant',600,196,D)
t(600,263,'Fischer–Tropsch (FT)',20,D,700,'middle')
dot(600,290,M,4.5)
arrow('M600 290 H486 V346',486,346,0,1,A,2.8)
arrow('M600 290 H714 V346',714,346,0,1,S,2.8)
t(496,320,'FT jet fuel',15,A,700)
t(703,320,'FT diesel',15,S,700,'end')
icon('plane',486,379,A);icon('ship',714,379,S)
pill(421,423,130,'AVIATION',A)
pill(649,423,130,'SHIPPING',S)
t(600,481,'Gross petroleum displacement credits',15,M,500,'middle')
# Side panels explain how the same credit change acts under two rules.
for x,l,title,body,result,change in [
 (30,'b','G · Prescribed shares','Fixed split of gross credits','Requirement rises',True),
 (827,'c','F · Separate floors','Sector-specific minimum credits','Floor stays fixed',False)]:
 t(x+29,154,title,21,D,700)
 t(x+29,184,body,16,M)
 box(x,208,343,260,'#FAFBFC',14,B)
 pill(x+18,229,280,'More shipping credit',LS,S)
 if change:
  arrow(f'M{x+158} 269 V333',x+158,333,0,1,H,2.6)
  path(f'M{x+117} 391 H{x+201}',H,1.5)
 else:
  path(f'M{x+158} 269 V305 M{x+148} 305 H{x+168}',M,2,'4 5')
  path(f'M{x+117} 391 H{x+201}',M,1.5)
 pill(x+18,341,280,'Aviation credit requirement',LA,A)
 pill(x+18,407,280,result,LH if change else N,H if change else D)
path('M373 244 H391 V73 H810 V244 H827',S,1.5)
path('M810 73 V379 H767',S,1.5)
dot(767,379,S,4)
# Supporting comparison design
t(30,550,'b)',25,D,700);t(71,550,'Obligation rules and limits on methanol biomass withdrawal',23,D,700)
box(30,567,1140,172,N,14)
t(54,598,'Biomass use for reference methanol',18,D,700)
for y,num,lab in [(613,'1','Bounded reduction allowed'),(671,'2','No reduction allowed')]:
 pill(54,y+9,32,num,M);t(100,y+30,lab,17,D,500)
path('M54 666 H1145',B,1)
for x,label,desc,c1,c2 in [
 (468,'C · Pooling','Joint net target only', 'C1','C2'),
 (694,'G · Prescribed shares','Fixed split of gross credits','G1','G2'),
 (920,'F · Separate floors','Minimum credit for each sector','F1','F2')]:
 t(x+105,598,label,17,D,700,'middle');t(x+105,619,desc,14,M,400,'middle')
 for y,lab in [(628,c1),(686,c2)]:
  box(x+23,y,164,28,'white',6,B);t(x+105,y+20,lab,17,D,700,'middle')
add('</svg>')
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).resolve().parent / "output")
    parser.add_argument("--render", action="store_true", help="Also export PNG and PDF with Inkscape")
    parser.add_argument("--inkscape", help="Path to the Inkscape command-line executable")
    args = parser.parse_args()

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    svg = out_dir / "Shipping_Aviation_Figure_1_Centred_Two_Panels.svg"
    svg.write_bytes("\n".join(o).encode("utf-8"))
    print(svg)
    if not args.render:
        return

    inkscape = args.inkscape or shutil.which("inkscape.com") or shutil.which("inkscape")
    if not inkscape and os.name == "nt":
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            folder = os.environ.get(variable)
            if folder:
                candidate = Path(folder) / "Inkscape" / "bin" / "inkscape.com"
                if candidate.is_file():
                    inkscape = str(candidate)
                    break
    if not inkscape:
        parser.exit(2, "SVG created. PNG and PDF require Inkscape. Use --inkscape PATH if necessary.\n")
    for ext, options in [("png", ["--export-width=1800"]), ("pdf", [])]:
        target = svg.with_suffix("." + ext)
        subprocess.run([inkscape, str(svg), *options, f"--export-filename={target}"], check=True)
        print(target)


if __name__ == "__main__":
    main()
