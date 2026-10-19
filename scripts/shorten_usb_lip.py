"""Mechanical prototype: shorten GND to VBUS length and recover 0.55 mm.

GND and VBUS end together, 0.20 mm ahead of CC/data. The bare leading
margin remains 0.25 mm. Latch geometry is translated intact. Not a USB fit approval.
Run standalone with KiCad Python to create a mechanical-only review board under
hardware/variants/castellated-power33; build_power33 imports the same change for the new power revision.
"""
from pathlib import Path
import math
import pcbnew as k

TRIM = .55
GND_SHORTENING = .35
DATUM = 100.0
TIP = 104.45

def pt(x,y): return k.VECTOR2I(k.FromMM(x), k.FromMM(y))
def xy(p): return (k.ToMM(p.x), k.ToMM(p.y))
def translate(p):
    x,y=xy(p)
    return pt(x + (TRIM if x >= DATUM-1e-6 else 0),y)

def make_space(b, library_path=None):
    """Return removed objects so caller retains SWIG ownership until exit."""
    retained=[]
    # Translate the contact footprint (including its mask and local graphics).
    for f in b.GetFootprints():
        if f.GetReference()=='J1':
            # Remove copper from only the insertion end; keep the routed tail.
            for p in f.Pads():
                if p.GetNetname()=='GND':
                    size=p.GetSize();pos=p.GetPosition()
                    p.SetSize(k.VECTOR2I(size.x-k.FromMM(GND_SHORTENING),size.y))
                    p.SetPosition(k.VECTOR2I(pos.x-k.FromMM(GND_SHORTENING/2),pos.y))
            f.Move(pt(TRIM,0))
            f.SetFPIDAsString('FireFLY:USB-C-GND-VBUS-equal')
            library=Path(library_path) if library_path else Path(__file__).resolve().parents[1]/'hardware/variants/castellated-power33/FireFLY.pretty'
            library.mkdir(parents=True,exist_ok=True)
            k.FootprintSave(str(library),f)
    # Stretch the short transition traces; move the rest of the tongue copper.
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA': t.SetPosition(translate(t.GetPosition()))
        else:
            a,e=t.GetStart(),t.GetEnd()
            t.SetStart(translate(a));t.SetEnd(translate(e))
    for z in b.Zones():
        outline=z.Outline()
        for i in range(outline.OutlineCount()):
            chain=outline.Outline(i)
            for j in range(chain.PointCount()): chain.SetPoint(j,translate(chain.CPoint(j)))
        if not z.GetIsRuleArea(): z.UnFill()
    drawings=list(b.GetDrawings())
    retained.extend(drawings)
    # Remove the old nose's two chamfers and rounded tip. Rebuild a shorter nose.
    for d in drawings:
        if d.GetLayer()==k.Edge_Cuts and min(xy(d.GetStart())[0],xy(d.GetEnd())[0]) >= 103.69999:
            b.Remove(d)
            continue
        cls=d.GetClass()
        if cls=='PCB_TEXT':
            d.SetPosition(translate(d.GetPosition()))
        elif cls=='PCB_SHAPE':
            if d.GetShape()==k.SHAPE_T_ARC:
                a,m,e=d.GetStart(),d.GetArcMid(),d.GetEnd()
                # The body corners move rigidly, preserving their 0.6 mm radius.
                if min(xy(a)[0],xy(e)[0])>=99.39999 and max(xy(a)[0],xy(e)[0])<=100.00001 and d.GetLayer()==k.Edge_Cuts:
                    d.Move(pt(TRIM,0))
                else:d.SetArcGeometry(translate(a),translate(m),translate(e))
            elif d.GetShape()==k.SHAPE_T_POLY:
                poly=d.GetPolyShape()
                for i in range(poly.OutlineCount()):
                    chain=poly.Outline(i)
                    for j in range(chain.PointCount()):chain.SetPoint(j,translate(chain.CPoint(j)))
                d.SetPolyShape(poly)
            else:
                a,e=d.GetStart(),d.GetEnd()
                d.SetStart(translate(a));d.SetEnd(translate(e))
                # Extend body top/bottom lines to the translated corner start.
                if d.GetLayer()==k.Edge_Cuts:
                    for getter,setter in [(d.GetStart,d.SetStart),(d.GetEnd,d.SetEnd)]:
                        x,y=xy(getter())
                        if abs(x-99.4)<1e-5 and (abs(y-95)<1e-5 or abs(y-105)<1e-5):setter(pt(x+TRIM,y))
    def line(a,e):
        d=k.PCB_SHAPE(b);d.SetShape(k.SHAPE_T_SEGMENT);d.SetLayer(k.Edge_Cuts);d.SetWidth(k.FromMM(.05));d.SetStart(pt(*a));d.SetEnd(pt(*e));b.Add(d)
    def arc(a,m,e):
        d=k.PCB_SHAPE(b);d.SetShape(k.SHAPE_T_ARC);d.SetLayer(k.Edge_Cuts);d.SetWidth(k.FromMM(.05));d.SetArcGeometry(pt(*a),pt(*m),pt(*e));b.Add(d)
    # Keep the old 0.4 slope and add 0.10 mm planar fillets to the new tip.
    x0=103.7+TRIM; x1=TIP
    y0=96.655; y1=y0+.4*(x1-x0)
    r=.10; ux,uy=1/math.sqrt(1.16),.4/math.sqrt(1.16)
    # Rounded intersection of chamfer and vertical nose, tangent on both edges.
    c=(x1-r,y1+r*(math.sqrt(1.16)-.4))
    a=(c[0]+r*uy,c[1]-r*ux);e=(x1,c[1])
    start=math.atan2(a[1]-c[1],a[0]-c[0]);mid=(c[0]+r*math.cos(start/2),c[1]+r*math.sin(start/2))
    line((x0,y0),a);arc(a,mid,e)
    line(e,(e[0],200-e[1]))
    arc((e[0],200-e[1]),(mid[0],200-mid[1]),(a[0],200-a[1]));line((a[0],200-a[1]),(x0,200-y0))
    return retained

if __name__=='__main__':
    import wx,os,shutil,json
    app=wx.AppConsole();root=Path(__file__).resolve().parents[1]
    src=root/'hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb'
    out=root/'hardware/variants/castellated-power33/FireFLY-short-lip.kicad_pcb';out.parent.mkdir(parents=True,exist_ok=True)
    b=k.LoadBoard(str(src));retained=make_space(b)
    title=b.GetTitleBlock();title.SetTitle('FireFLY - shorter lip mechanical study');title.SetRevision('MECHANICAL PROTOTYPE');b.SetTitleBlock(title)
    k.ZONE_FILLER(b).Fill(b.Zones())
    k.SaveBoard(str(out),b)
    shutil.copy2(src.with_suffix('.kicad_pro'),out.with_suffix('.kicad_pro'))
    print(out,flush=True);os._exit(0)
