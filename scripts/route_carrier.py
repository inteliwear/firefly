"""Conservative two-layer grid router for the FireFLY carrier; KiCad Python."""
from pathlib import Path
import json,math,heapq,os,time
import numpy as np,shapely
from shapely.geometry import Point,Polygon,box,LineString
from shapely.affinity import rotate
from shapely.ops import unary_union
import pcbnew as k,wx
def contains(poly,x,y):
 shapely.prepare(poly)
 return shapely.contains_xy(poly,x,y)
ROOT=Path(__file__).resolve().parents[1];P=ROOT/'hardware/carrier-cr2032';R=ROOT/'reports/carrier-cr2032'
g=json.loads((R/'geometry.json').read_text());outline=Polygon(g['outline']);pads=g['pads']
for p in pads:
 p['shape']=Polygon(p['polygon'])
step=.05;xs=np.arange(85,111.001,step);ys=np.arange(87,113.001,step);X,Y=np.meshgrid(xs,ys);H,W=X.shape;N=H*W
width=.15;clear=.10;margin=.015;vr=.3
hole=Point(*g['eye_center']).buffer(g['eye_hole']/2)
touch=Point(*g['touch_keepout'][:2]).buffer(g['touch_keepout'][2])
inside=contains(outline.buffer(-(.25+width/2+margin)),X,Y)&~contains(hole.buffer(.25+width/2+margin),X,Y)&~contains(touch.buffer(width/2+margin),X,Y)
vinside=contains(outline.buffer(-(.25+vr+margin)),X,Y)&~contains(hole.buffer(.25+vr+margin),X,Y)&~contains(touch.buffer(vr+margin),X,Y)
# Reserve fan-out for the 0.5 mm-pitch sensor before routing long runs.
# 0.6/0.3 mm standard vias sit outside the solder lands.
escapes=[
 ('U2.1','3V3',[(98.57,92.175),(97.8,92.175),(97.6,91.9)]),
 ('U2.2','GND',[(98.57,92.825),(98.0,92.825),(97.8,93.3)]),
 ('U2.5','GND',[(99,92.5),(99,93.8)]),
 ('U2.3','VCC',[(99.43,92.825),(100.1,92.825),(100.3,93.1)]),
 ('U2.4','VCC',[(99.43,92.175),(100.1,92.175),(100.3,93.1)]),
 ('C3.2','GND',[(94.28,104.8),(94.28,104),(93.8,103.8)]),
 ('C3.1','3V3',[(93.32,104.8),(92.7,104.8)]),
 ('U1.1','3V3',[(95.3375,105.35),(95.0,105.0125),(95.0,104.2)]),
 ('U1.2','D0',[(95.3375,105.85),(94.35,105.85),(94.0,105.5)]),
 ('U1.3','3V3',[(95.3375,106.35),(94.5,106.35)]),
 ('U1.4','GND',[(95.3375,106.85),(94.8,106.85),(94.5,107.15)]),
 ('U1.5','D2',[(95.85,106.8625),(95.85,108.1)]),
 ('U1.7','3V3',[(96.8625,106.85),(97.3,107.2875),(97.3,107.7),(97.0,108.0)]),
 ('U1.8','GND',[(96.8625,106.35),(97.45,106.35),(97.7,106.1)]),
 ('U1.9','GND',[(96.8625,105.85),(97.45,105.85),(97.7,106.1)]),
 ('U1.10','3V3',[(96.8625,105.35),(97.2,105.0125),(97.2,104.7)]),
 ('U1.12','D1',[(95.85,105.3375),(95.85,104.55)]),
 ('R2.1','3V3',[(97.7,103.73),(97.7,104.3),(98.0,104.6)]),
]
netnames=[n for n in sorted({p['net'] for p in pads if p['net']}) if sum(p['net']==n for p in pads)>1]
base={};starts={};vbase={}
for net in netnames:
 masks=[];seeds={}
 for z in (0,1):
  obs=unary_union([p['shape'] for p in pads if p['net']!=net and z in p['layers']])
  mask=inside&~contains(obs.buffer(clear+width/2+margin),X,Y);masks.append(mask)
  for p in pads:
   if p['net']==net and z in p['layers']:
    s=np.flatnonzero(contains(p['shape'].buffer(-.035),X,Y)&mask)+z*N
    seeds.setdefault(p['ref']+'.'+p['pin'],[]).extend(s)
 for name,en,ps in escapes:
  if en!=net:continue
  region=LineString(ps).buffer(width/2-.015)
  seeds[name].extend(np.flatnonzero(contains(region,X,Y)&masks[0]))
  vp=Point(ps[-1]).buffer(vr-.035)
  for z in (0,1):seeds[name].extend(np.flatnonzero(contains(vp,X,Y)&masks[z])+z*N)
 base[net]=np.stack(masks);starts[net]={n:np.array(v,dtype=np.int32) for n,v in seeds.items()}
 # No drill holes through any solder lands, even on the same net.
 foreign=unary_union([p['shape'] for p in pads if p['net']!=net]);allpads=unary_union([p['shape'] for p in pads])
 vbase[net]=vinside&~contains(foreign.buffer(clear+vr+margin),X,Y)&~contains(allpads.buffer(.17+margin),X,Y)

def pxy(i):
 y,x=divmod(i%N,W);return(float(xs[x]),float(ys[y]))
def search(mask,vm,tree,tg):
 goals=np.zeros(2*N,bool)
 for s in tg.values():goals[s]=True
 ix=np.flatnonzero(goals)
 if not len(ix):return None
 gy,gx=np.divmod(ix%N,W);x0,x1=int(gx.min()),int(gx.max());y0,y1=int(gy.min()),int(gy.max())
 def heur(i):
  y,x=divmod(i%N,W);dx=max(x0-x,0,x-x1);dy=max(y0-y,0,y-y1);return max(dx,dy)+.41421356237*min(dx,dy)
 af=mask.ravel();vf=vm.ravel();dist=np.full(2*N,np.inf);prev=np.full(2*N,-1,np.int32);heap=[]
 for i in tree:
  if af[i]:dist[i]=0;heap.append((heur(int(i)),0,int(i)))
 heapq.heapify(heap)
 while heap:
  _,cost,i=heapq.heappop(heap)
  if cost>dist[i]+1e-8:continue
  if goals[i]:
   path=[i]
   while prev[path[-1]]!=-1:path.append(int(prev[path[-1]]))
   return path[::-1]
  z,cell=divmod(i,N);y,x=divmod(cell,W)
  for dy,dx,dc in [(0,1,1),(0,-1,1),(1,0,1),(-1,0,1),(1,1,1.41421356237),(1,-1,1.41421356237),(-1,1,1.41421356237),(-1,-1,1.41421356237)]:
   ny,nx=y+dy,x+dx
   if not (0<=ny<H and 0<=nx<W):continue
   j=z*N+ny*W+nx
   if not af[j]:continue
   if dy and dx and (not af[z*N+y*W+nx] or not af[z*N+ny*W+x]):continue
   nc=cost+dc
   if nc<dist[j]:dist[j]=nc;prev[j]=i;heapq.heappush(heap,(nc+heur(j),nc,j))
  if vf[cell]:
   j=(1-z)*N+cell;nc=cost+60
   if af[j] and nc<dist[j]:dist[j]=nc;prev[j]=i;heapq.heappush(heap,(nc+heur(j),nc,j))
 return None
tracks=[(n,0,LineString(ps).buffer(width/2)) for _,n,ps in escapes]
vias=list({(n,tuple(ps[-1])):Point(ps[-1]) for _,n,ps in escapes}.items())
vias=[(key[0],p) for key,p in vias]
out=[[n,0,ps,width] for _,n,ps in escapes];failed=[]
for net in ['D0','D1','D2','3V3','VCC','BAT','D3','D4','GND']:
 print('Routing',net,flush=True)
 mask=base[net].copy();vm=vbase[net].copy()
 for z in (0,1):
  obs=unary_union([s for n,l,s in tracks if n!=net and l==z]+[p.buffer(vr) for n,p in vias if n!=net])
  mask[z]&=~contains(obs.buffer(clear+width/2+margin),X,Y)
 obs=unary_union([s for n,l,s in tracks if n!=net]+[p.buffer(vr) for n,p in vias if n!=net])
 vm&=~contains(obs.buffer(clear+vr+margin),X,Y)
 for n,p in vias:vm&=~contains(p.buffer(.6+margin),X,Y)
 tg={n:s[mask.ravel()[s]] for n,s in starts[net].items()}
 assert all(len(s) for s in tg.values()),(net,[(n,len(s)) for n,s in tg.items()])
 first=min(tg,key=lambda n:len(tg[n]));tree=set(tg.pop(first))
 while tg:
  path=search(mask,vm,tree,tg)
  if path is None:failed.append((net,list(tg)));break
  reached=[n for n,s in tg.items() if path[-1] in s]
  for n in reached:tree.update(tg.pop(n))
  tree.update(path);pts=[pxy(path[0])];prevdir=None
  for i,j in zip(path,path[1:]):
   z,zz=i//N,j//N
   if z!=zz:
    if len(pts)>1:out.append([net,z,pts,width]);tracks.append((net,z,LineString(pts).buffer(width/2)))
    p=Point(pxy(i));vias.append((net,p));pts=[pxy(j)];prevdir=None
   else:
    dr=j-i
    if dr==prevdir:pts[-1]=pxy(j)
    else:pts.append(pxy(j));prevdir=dr
  if len(pts)>1:out.append([net,path[-1]//N,pts,width]);tracks.append((net,path[-1]//N,LineString(pts).buffer(width/2)))
 print(net,'remaining',list(tg),'vias',len(vias),flush=True)
(R/'routing.json').write_text(json.dumps({'failed':failed,'paths':out,'vias':[(n,[p.x,p.y]) for n,p in vias]},indent=2))
# Preserve partial routes for diagnostic DRC; failures remain explicit in routing.json.
app=wx.AppConsole();b=k.LoadBoard(str(P/'FireFLY-CR2032.kicad_pcb'))
for t in list(b.GetTracks()):b.Remove(t)
ns={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()}
def pt(p):return k.VECTOR2I(k.FromMM(p[0]),k.FromMM(p[1]))
for net,z,points,w in out:
 for a,c in zip(points,points[1:]):
  t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetLayer(k.F_Cu if z==0 else k.B_Cu);t.SetWidth(k.FromMM(w));t.SetNet(ns[net]);b.Add(t)
for net,p in vias:
 v=k.PCB_VIA(b);v.SetPosition(pt((p.x,p.y)));v.SetWidth(k.FromMM(.6));v.SetDrill(k.FromMM(.3));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetNet(ns[net]);b.Add(v)
project=(P/'FireFLY-CR2032.kicad_pro').read_text()
k.SaveBoard(str(P/'FireFLY-CR2032.kicad_pcb'),b)
(P/'FireFLY-CR2032.kicad_pro').write_text(project)
print('Routed',len(out),'paths;',len(vias),'vias',flush=True);os._exit(0)
