from pathlib import Path
import json,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'tool-libs'))
from shapely.geometry import Polygon
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'deliverable'
baseline=ROOT.parent/'deliverable/checks/design.json'
if not baseline.exists():baseline=ROOT.parent.parent/'engineering-0.1/checks/design.json'
old=json.loads(baseline.read_text());new=json.loads((OUT/'checks/design.json').read_text())
a={p['ref']:p for p in old};b={p['ref']:p for p in new}
assert set(b)-set(a)=={'SW_POWER'} and not set(a)-set(b)
for ref,p in a.items():assert p['nets']==b[ref]['nets'],ref
sw=b['SW_POWER'];assert sw['nets']['2']=='REG_EN' and sw['nets']['1']=='GND' and sw['nets']['3'] is None
assert b['U_CHG']['nets']==a['U_CHG']['nets']
assert b['J_USB']['y']<6 and sw['y']<3 and b['J_LED']['y']>58
for p in new:
 if p['board']=='main':assert p['angle']==180
 else:
  for k,v in a[p['ref']].items():
   if k!='pads':assert p[k]==v,(p['ref'],k)
  for oldpad,newpad in zip(a[p['ref']]['pads'],p['pads']):
   assert oldpad['net']==newpad['net'] and oldpad['pin']==newpad['pin']
   assert Polygon(oldpad['polygon']).hausdorff_distance(Polygon(newpad['polygon']))<.00001
pcb=json.loads((OUT/'pcb/MarketSys-alpha-main.json').read_text());checked=0
for shape in pcb['shape']:
 if not shape.startswith('LIB~'):continue
 head,*parts=shape.split('#@$');ref=head.split('~')[6][3:]
 for s in parts:
  if not s.startswith('PAD~'):continue
  v=s.split('~');pad=next(z for z in b[ref]['pads'] if z['pin']==v[8]);poly=pad['polygon']
  xx=(min(z[0] for z in poly)+max(z[0] for z in poly))/2; yy=(min(z[1] for z in poly)+max(z[1] for z in poly))/2
  assert math.hypot(float(v[2])*.254-xx,float(v[3])*.254-yy)<.001,(ref,v[8])
  checked+=1
report={'revision':'0.2','checks_passed':['Only SW_POWER added; previous pin/net assignments preserved','OFF clamps regulator EN; charger pin/net assignments unchanged','USB-C and switch on top edge; LED connector on bottom edge','LED carrier geometry and connectivity unchanged','Native PCB pad centers agree with routed pad model'],'main_pad_centers_checked':checked,'scope':'Design consistency only, not physical charging/shutdown or native ERC/DRC verification'}
(OUT/'checks/revision-02-consistency.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
