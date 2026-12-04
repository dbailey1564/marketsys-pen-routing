"""Import actual Specctra routes, independently check copper, and render previews."""
from pathlib import Path
import sys,json,re,collections,math
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliverable'
sys.path.insert(0,str(ROOT.parent/'tool-libs'))
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from PIL import Image,ImageDraw,ImageFont
def sexpr(s):
 tok=re.findall(r'"[^"\\]*(?:\\.[^"\\]*)*"|[()]|[^\s()]+',s);stack=[];root=None
 for t in tok:
  if t=='(':
   n=[]
   if stack:stack[-1].append(n)
   else:root=n
   stack.append(n)
  elif t==')':stack.pop()
  else:stack[-1].append(t.strip('"'))
 assert not stack
 return root
def children(node,name):return [a for a in node if isinstance(a,list) and a and a[0]==name]
design=json.loads((OUT/'checks'/'design.json').read_text())
for board in sys.argv[1:] or ['main','led']:
 path=OUT/'pcb'/f'{board}.ses';W,H=(64,64) if board=='main' else (20,22)
 if not path.exists():print(board,'routing result not yet available');continue
 root=sexpr(path.read_text());routes=children(root,'routes')[0];res=children(routes,'resolution')[0];scale=1000*float(res[2])
 netout=children(routes,'network_out')[0];traces=[];vias=[];items=[]
 for net in children(netout,'net'):
  n=net[1]
  for wire in children(net,'wire'):
   p=children(wire,'path')[0];layer=1 if p[1]=='F.Cu' else 2;width=float(p[2])/scale
   coords=list(map(lambda v:float(v)/scale,p[3:]));pts=list(zip(coords[::2],coords[1::2]))
   traces.append(dict(net=n,layer=layer,width=width,points=pts));items.append(dict(net=n,layer=layer,g=LineString(pts).buffer(width/2,resolution=12),kind='trace'))
  for via in children(net,'via'):
   x,y=float(via[2])/scale,float(via[3])/scale;vias.append(dict(net=n,x=x,y=y,diameter=.6,hole=.3))
   for layer in (1,2):items.append(dict(net=n,layer=layer,g=Point(x,y).buffer(.3,resolution=20),kind='via'))
 ps=[p for p in design if p['board']==board]
 for p in ps:
  for pad in p['pads']:
   g=Polygon(pad['polygon']);net=pad['net'] or 'NC_'+p['ref']+'_'+pad['pin']
   for layer in ((1,2) if pad['layer']==11 else (pad['layer'],)):
    items.append(dict(net=net,layer=layer,g=g,kind='pad',pin=p['ref']+'.'+pad['pin']))
 # Geometric continuity check against actual pad copper, rather than route count.
 grouped=collections.defaultdict(list)
 for a in items:grouped[(a['net'],a['layer'])].append(a)
 opens=[]
 for net in set(pad['net'] for p in ps for pad in p['pads'] if pad['net']):
  ni=[a for a in items if a['net']==net];parent=list(range(len(ni)))
  def find(i):
   while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
   return i
  for i,a in enumerate(ni):
   for k,b in enumerate(ni[:i]):
    connected=a['layer']==b['layer'] and a['g'].distance(b['g'])<.003
    if a['layer']!=b['layer'] and a['g'].distance(b['g'])<.003:
     connected=(a['kind']=='via' and b['kind']=='via') or (a.get('pin')==b.get('pin') and a.get('pin') is not None)
    if connected:parent[find(i)]=find(k)
  groups=collections.defaultdict(list)
  for i,a in enumerate(ni):
   if a['kind']=='pad':groups[find(i)].append(a.get('pin'))
  if len(groups)>1:opens.append({'net':net,'islands':[sorted(set(v)) for v in groups.values()]})
 clearance=[]
 for layer in (1,2):
  arr=[a for a in items if a['layer']==layer];tree=STRtree([a['g'] for a in arr])
  for i,a in enumerate(arr):
   for k in tree.query(a['g'].buffer(.149)):
    k=int(k)
    if k<=i:continue
    b=arr[k]
    if a['net']==b['net']:continue
    dist=a['g'].distance(b['g'])
    if dist<.149:clearance.append({'layer':layer,'net1':a['net'],'net2':b['net'],'kind1':a['kind'],'kind2':b['kind'],'distance_mm':round(dist,5)})
 holes=[(3,3),(61,3),(3,61),(61,61)] if board=='main' else [(3,3),(17,3)]
 hole_errors=[]
 for a in items:
  for x,y in holes:
   if a['g'].distance(Point(x,y))<1.55:hole_errors.append({'net':a['net'],'kind':a['kind'],'hole':[x,y]})
 outside=[a['net'] for a in items if not box(.25,.25,W-.25,H-.25).covers(a['g'])]
 report=dict(board=board,trace_count=len(traces),via_count=len(vias),open_nets=opens,clearance_errors=clearance,mounting_hole_clearance_errors=hole_errors,copper_outside_edge_margin=outside,
             scope='Independent geometric check only; not native EasyEDA ERC/DRC or electrical/RF validation')
 (OUT/'checks'/f'{board}-copper-check.json').write_text(json.dumps(report,indent=2))
 doc=json.loads((OUT/'pcb'/f'MarketSys-alpha-{board}.json').read_text());u=lambda v:round(v/.254,6)
 doc['shape']=[s for s in doc['shape'] if not s.startswith(('TRACK~ROUTED','VIA~ROUTED'))]
 for i,t in enumerate(traces):doc['shape'].append(f'TRACK~{u(t["width"])}~{t["layer"]}~{t["net"]}~'+ ' '.join(str(u(v)) for pt in t['points'] for v in pt)+f'~ggeROUTED_{i}~0')
 for i,v in enumerate(vias):doc['shape'].append(f'VIA~{u(v["x"])}~{u(v["y"])}~{u(.6)}~{v["net"]}~{u(.15)}~ggeROUTEDVIA_{i}~0')
 (OUT/'pcb'/f'MarketSys-alpha-{board}-routed.json').write_text(json.dumps(doc,indent=2))
 (OUT/'checks'/f'{board}-routes.json').write_text(json.dumps({'traces':traces,'vias':vias},indent=2))
 # Top-view preview of the actual pads/traces, not a photorealistic mock-up.
 scale_img=16;pad_img=60;im=Image.new('RGB',(int(W*scale_img)+2*pad_img,int(H*scale_img)+2*pad_img+60),'#18242b');dr=ImageDraw.Draw(im)
 pt=lambda xy:(pad_img+xy[0]*scale_img,pad_img+xy[1]*scale_img)
 dr.rectangle([pt((0,0)),pt((W,H))],fill='#123c30',outline='#dfddd2',width=2)
 for layer,color in [(2,'#396aa2'),(1,'#d76b45')]:
  for t in traces:
   if t['layer']==layer:dr.line([pt(a) for a in t['points']],fill=color,width=max(2,round(t['width']*scale_img)))
 for p in ps:
  for pad in p['pads']:dr.polygon([pt(a) for a in pad['polygon']],fill='#d5b85b')
  dr.text(pt((p['x']+.6,p['y']+.6)),p['ref'],fill='#f5f0dc')
 for v in vias:
  x,y=pt((v['x'],v['y']));dr.ellipse((x-4,y-4,x+4,y+4),outline='#e6d8ac',width=2)
 for x,y in holes:
  xx,yy=pt((x,y));rad=1.35*scale_img;dr.ellipse((xx-rad,yy-rad,xx+rad,yy+rad),fill='#18242b',outline='#e6d8ac')
 dr.text((pad_img,im.height-44),f'MarketSys ALPHA {board}: {W} x {H} mm - ENGINEERING REVIEW',fill='white')
 im.save(OUT/'pcb'/f'{board}-layout-preview.png')
 print(board,'traces',len(traces),'vias',len(vias),'open nets',len(opens),'clearance errors',len(clearance),'mount errors',len(hole_errors),'edge errors',len(outside))
