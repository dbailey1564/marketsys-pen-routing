"""Create a review fabrication set from checked copper, never from unconnected pads."""
from pathlib import Path
import sys,json,math,collections,zipfile,hashlib
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliverable'
sys.path.insert(0,str(ROOT.parent/'tool-libs'))
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
from shapely import affinity
from PIL import ImageFont
design=json.loads((OUT/'checks'/'design.json').read_text())
def xy(p,x,y):
 return ((p['x']-x,p['y']-y) if p.get('angle')==180 else (p['x']+x,p['y']+y))

def polygons(g):
 if g.is_empty:return []
 if g.geom_type=='Polygon':return [g]
 if not hasattr(g,'geoms'):return []
 return [p for x in g.geoms for p in polygons(x)]
def gerber(path,geoms,H,function):
 lines=['G04 MarketSys Alpha - ENGINEERING REVIEW - NOT ORDER RELEASE*','%FSLAX46Y46*%','%MOMM*%','%TF.GenerationSoftware,MarketSys,alpha-export,0.1*%',f'%TF.FileFunction,{function}*%','%LPD*%','%ADD10C,0.100000*%','D10*','G01*']
 def coord(pt):return f'X{round(pt[0]*1e6)}Y{round((H-pt[1])*1e6)}'
 def region(coords,polarity):
  lines.extend([f'%LP{polarity}*%','G36*',coord(coords[0])+'D02*'])
  lines.extend(coord(p)+'D01*' for p in coords[1:]);lines.append('G37*')
 geom=unary_union(geoms).buffer(0)
 # Large containing polygons first, then copper islands inside their clear holes.
 for p in sorted(polygons(geom),key=lambda z:Polygon(z.exterior).area,reverse=True):
  region(list(p.exterior.coords),'D')
  for ring in p.interiors:region(list(ring.coords),'C')
 lines.append('M02*');path.write_text('\n'.join(lines)+'\n')

for board in ('main','led'):
 report=json.loads((OUT/'checks'/f'{board}-copper-check.json').read_text())
 assert not any(report[k] for k in ['open_nets','clearance_errors','mounting_hole_clearance_errors','copper_outside_edge_margin']),f'{board}: copper check failed, refusing fabrication export'
 W,H=(64,64) if board=='main' else (20,22);ps=[p for p in design if p['board']==board]
 route=json.loads((OUT/'checks'/f'{board}-routes.json').read_text())
 folder=OUT/'fabrication-review'/board;folder.mkdir(parents=True,exist_ok=True)
 copper={1:[],2:[]};by_net={1:collections.defaultdict(list),2:collections.defaultdict(list)};mask={1:[],2:[]};paste=[];drills=[]
 for p in ps:
  lib=json.loads((OUT/'library'/f'{p["c"]}-footprint.json').read_text());hh=lib['head'];hx=float(hh['x']);hy=float(hh['y'])
  raw={s.split('~')[8]:s.split('~') for s in lib['shape'] if s.startswith('PAD~')}
  for pad in p['pads']:
   g=Polygon(pad['polygon']);layers=(1,2) if pad['layer']==11 else (pad['layer'],)
   for l in layers:
    copper[l].append(g);by_net[l][pad['net'] or 'NC'].append(g);mask[l].append(g.buffer(.04,resolution=8))
   if not p['dnp'] and pad['layer']==1:
    # Reduced stencil area; large thermal pads divided into four windows.
    if g.area>2.0:
     a,b,c,d=g.bounds;mx=(a+c)/2;my=(b+d)/2
     for xx1,xx2 in ((a+.1,mx-.15),(mx+.15,c-.1)):
      for yy1,yy2 in ((b+.1,my-.15),(my+.15,d-.1)):
       if xx2>xx1 and yy2>yy1:paste.append(g.intersection(box(xx1,yy1,xx2,yy2)))
    else:paste.append(g.buffer(-.03))
   if pad['hole']>0:
    a=raw[pad['pin']];x,y=xy(p,(float(a[2])-hx)*.254,(float(a[3])-hy)*.254);diam=2*float(a[9])*.254
    pts=None
    if len(a)>14 and a[14].strip():
     v=list(map(float,a[14].split()));pts=[xy(p,(v[k]-hx)*.254,(v[k+1]-hy)*.254) for k in range(0,len(v),2)]
    drills.append(dict(x=x,y=y,diameter=diam,points=pts,plated=True))
 for t in route['traces']:
  g=LineString(t['points']).buffer(t['width']/2,resolution=12);copper[t['layer']].append(g);by_net[t['layer']][t['net']].append(g)
 for v in route['vias']:
  g=Point(v['x'],v['y']).buffer(v['diameter']/2,resolution=20)
  for l in (1,2):copper[l].append(g);by_net[l][v['net']].append(g)
  drills.append(dict(x=v['x'],y=v['y'],diameter=v['hole'],points=None,plated=True))
 holes=[(3,3),(61,3),(3,61),(61,61)] if board=='main' else [(3,3),(17,3)]
 for x,y in holes:drills.append(dict(x=x,y=y,diameter=2.7,points=None,plated=False))
 # Ground fill with foreign-net clearance; remove islands without a ground connection.
 # The LED carrier uses its common-anode copper as the heat spreader, not ground.
 plane_net='GND' if board=='main' else 'LED_PLUS';fill_native=[]
 for l in (1,2):
  others=[g for n,gs in by_net[l].items() if n!=plane_net for g in gs]
  gap=.15;excluded=unary_union([g.buffer(gap,resolution=8) for g in others]+[Point(x,y).buffer(1.55,resolution=20) for x,y in holes])
  fill=box(.3,.3,W-.3,H-.3).difference(excluded)
  own=unary_union(by_net[l].get(plane_net,[]))
  keep=[g for g in polygons(fill) if g.area>.3 and g.intersects(own)]
  copper[l].extend(keep)
  # Embed the exact same fill polygons as solid regions in the EasyEDA document.
  for g in keep:
   fill_native.append((l,plane_net,g))
 for l,name in [(1,'GTL'),(2,'GBL')]:gerber(folder/f'{board}.{name}',copper[l],H,f'Copper,L{l},{"Top" if l==1 else "Bot"}')
 gerber(folder/f'{board}.GTS',mask[1],H,'Soldermask,Top');gerber(folder/f'{board}.GBS',mask[2],H,'Soldermask,Bot');gerber(folder/f'{board}.GTP',paste,H,'Paste,Top')
 # Simple assembly silkscreen raster outlines, clipped away from exposed pads.
 font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',14);silk=[]
 for p in ps:
  lib=json.loads((OUT/'library'/f'{p["c"]}-footprint.json').read_text());hh=lib['head'];hx=float(hh['x']);hy=float(hh['y'])
  for sh in lib['shape']:
   a=sh.split('~')
   if a[0]=='TRACK' and a[2]=='3':
    v=list(map(float,a[4].split()));pts=[xy(p,(v[k]-hx)*.254,(v[k+1]-hy)*.254) for k in range(0,len(v),2)]
    if len(pts)>1:silk.append(LineString(pts).buffer(float(a[1])*.254/2))
   if a[0]=='CIRCLE' and a[5]=='3':
    xx,yy=xy(p,(float(a[1])-hx)*.254,(float(a[2])-hy)*.254);rr=float(a[3])*.254;ww=float(a[4])*.254
    silk.append(Point(xx,yy).buffer(rr+ww/2).difference(Point(xx,yy).buffer(max(0,rr-ww/2))))
  if p['ref']=='J_BAT':
   for pad in p['pads']:
    xx,yy=Polygon(pad['polygon']).centroid.coords[0];yy+=1.6
    silk.append(LineString([(xx-.3,yy),(xx+.3,yy)]).buffer(.08))
    if pad['pin']=='1':silk.append(LineString([(xx,yy-.3),(xx,yy+.3)]).buffer(.08))
  if p['dnp']:continue
  txt=p['ref'];bb=font.getbbox(txt);maskfont=font.getmask(txt,mode='1');fw,fh=maskfont.size;data=list(maskfont)
  unit=.052;x=p['x']-fw*unit/2;y=p['y']-2.5
  for iy in range(fh):
   start=None
   for ix in range(fw+1):
    on=ix<fw and data[iy*fw+ix]>0
    if on and start is None:start=ix
    if not on and start is not None:silk.append(box(x+start*unit,y+iy*unit,x+ix*unit,y+(iy+1)*unit));start=None
 # Preserve general PCB labels, including top-access POWER marking, in Gerber.
 for sh in json.loads((OUT/'pcb'/f'MarketSys-alpha-{board}.json').read_text())['shape']:
  a=sh.split('~')
  if a[0]!='TEXT' or a[1]!='L' or a[7]!='3':continue
  txt=a[10];maskfont=font.getmask(txt,mode='1');fw,fh=maskfont.size;data=list(maskfont)
  unit=.052;x=float(a[2])*.254;y=float(a[3])*.254-.7
  for iy in range(fh):
   start=None
   for ix in range(fw+1):
    on=ix<fw and data[iy*fw+ix]>0
    if on and start is None:start=ix
    if not on and start is not None:silk.append(box(x+start*unit,y+iy*unit,x+ix*unit,y+(iy+1)*unit));start=None
 openings=unary_union(mask[1]).buffer(.08);silkgeom=unary_union(silk).difference(openings).intersection(box(.5,.5,W-.5,H-.5))
 gerber(folder/f'{board}.GTO',[silkgeom],H,'Legend,Top')
 # Outline is a stroked closed profile, not filled board copper.
 outline=['G04 MarketSys board outline*','%FSLAX46Y46*%','%MOMM*%','%ADD10C,0.100000*%','D10*','G01*','X0Y0D02*',f'X{round(W*1e6)}Y0D01*',f'X{round(W*1e6)}Y{round(H*1e6)}D01*',f'X0Y{round(H*1e6)}D01*','X0Y0D01*','M02*'];(folder/f'{board}.GKO').write_text('\n'.join(outline)+'\n')
 for plated,name in [(True,'PTH'),(False,'NPTH')]:
  dd=[d for d in drills if d['plated']==plated];tools=sorted(set(round(d['diameter'],4) for d in dd));lines=['M48',';FILE_FORMAT=4:6','METRIC,TZ']+[f'T{i+1:02}C{v:.4f}' for i,v in enumerate(tools)]+['G90','%','G05']
  for i,diam in enumerate(tools):
   lines.append(f'T{i+1:02}')
   for d in dd:
    if round(d['diameter'],4)!=diam:continue
    c=lambda x,y:f'X{x:.6f}Y{H-y:.6f}'
    if d['points'] and len(d['points'])>=2:lines.extend(['G00'+c(*d['points'][0]),'M15','G01'+c(*d['points'][-1]),'M16','G05'])
    else:lines.append(c(d['x'],d['y']))
  lines+=['M30'];(folder/f'{board}-{name}.drl').write_text('\n'.join(lines)+'\n')
 # Add fill to native file as individual simple polygons. Holes require triangulation.
 from shapely.ops import triangulate
 native=json.loads((OUT/'pcb'/f'MarketSys-alpha-{board}-routed.json').read_text())
 idx=0
 for layer,net,g in fill_native:
  for xx in range(0,W,8):
   for yy in range(0,H,8):
    tile=g.intersection(box(xx,yy,min(xx+8,W),min(yy+8,H)))
    for piece in polygons(tile):
     for tri in triangulate(piece):
      z=tri.intersection(piece)
      for poly in polygons(z):
       if poly.area<.00001:continue
       pts=' '.join(str(round(v/.254,6)) for xy in poly.exterior.coords for v in xy)
       native['shape'].append(f'SOLIDREGION~{layer}~{net}~{pts}~solid~ggeFILL_{board}_{idx}~0');idx+=1
 (OUT/'pcb'/f'MarketSys-alpha-{board}-filled.json').write_text(json.dumps(native,indent=2))
 (OUT/'checks'/f'{board}-fill-check.json').write_text(json.dumps({'fill_net':plane_net,'foreign_net_clearance_mm':.15,'removed_unconnected_islands':True,'note':'Geometric fill generation; native CAD review and RF return-path assessment still required.'},indent=2))
 print(board,'review Gerbers/drills and filled EasyEDA source exported')
