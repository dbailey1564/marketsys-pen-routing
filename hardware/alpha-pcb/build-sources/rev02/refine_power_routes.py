from pathlib import Path
import sys,json,re
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliverable';sys.path.insert(0,str(ROOT.parent/'tool-libs'))
from shapely.geometry import Polygon,LineString,Point,box
path=OUT/'pcb'/'main.ses';tok=re.findall(r'"[^"\\]*(?:\\.[^"\\]*)*"|[()]|[^\s()]+',path.read_text());stack=[]
for t in tok:
 if t=='(':
  a=[]
  if stack:stack[-1].append(a)
  else:root=a
  stack.append(a)
 elif t==')':stack.pop()
 else:stack[-1].append(t)
def children(n,k):return [a for a in n if isinstance(a,list) and a and a[0]==k]
routes=children(root,'routes')[0];scale=float(children(routes,'resolution')[0][2])*1000
items=[];wires=[]
for net in children(children(routes,'network_out')[0],'net'):
 for wire in children(net,'wire'):
  p=children(wire,'path')[0];v=[float(z)/scale for z in p[3:]];pts=list(zip(v[::2],v[1::2]));g=LineString(pts).buffer(float(p[2])/scale/2)
  a={'net':net[1],'layer':p[1],'g':g,'path':p,'points':pts};items.append(a);wires.append(a)
 for v in children(net,'via'):
  x,y=float(v[2])/scale,float(v[3])/scale
  for l in ['F.Cu','B.Cu']:items.append({'net':net[1],'layer':l,'g':Point(x,y).buffer(.3)})
for p in json.loads((OUT/'checks'/'design.json').read_text()):
 if p['board']!='main':continue
 for pad in p['pads']:
  for l in (['F.Cu','B.Cu'] if pad['layer']==11 else ['F.Cu' if pad['layer']==1 else 'B.Cu']):items.append({'net':pad['net'] or 'NC','layer':l,'g':Polygon(pad['polygon'])})
power={'SYS','BAT','CELL_MINUS','RAK3V3','GND','LED_PLUS','RED_K','GREEN_K','BLUE_K','PROT_COMMON','RAK_SMPS_IN','RAK_RF','RAK_PA'};changed=[]
for a in wires:
 if a['net'] not in power:continue
 old=float(a['path'][2])/scale
 for width in [.5,.35,.25]:
  if width<=old:continue
  g=LineString(a['points']).buffer(width/2,resolution=12)
  if box(.25,.25,63.75,63.75).covers(g) and all(b['net']==a['net'] or b['layer']!=a['layer'] or g.distance(b['g'])>=.15 for b in items):
   a['g']=g;a['path'][2]=str(round(width*scale));changed.append({'net':a['net'],'old_mm':old,'new_mm':width});break
def emit(n):return '('+' '.join(emit(z) if isinstance(z,list) else z for z in n)+')'
path.write_text(emit(root));(OUT/'checks'/'power-track-refinement.json').write_text(json.dumps({'widened_segments':changed,'note':'Widened only where foreign-net clearance permits; does not replace current/thermal validation.'},indent=2))
print('Widened',len(changed),'power/LED/ground trace segments without violating 0.15 mm clearance')
