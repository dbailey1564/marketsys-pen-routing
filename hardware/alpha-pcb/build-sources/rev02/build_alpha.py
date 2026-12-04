"""MarketSys alpha CAD. Library sources retained; no demo files are modified."""
from pathlib import Path
import sys,json,csv,math,re,collections,hashlib
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'tool-libs'))
from shapely.geometry import Polygon,Point,box,LineString
from shapely import affinity
OUT=ROOT/'deliverable';OUT.mkdir(exist_ok=True)
for d in ('schematic','pcb','assembly','checks','library'): (OUT/d).mkdir(exist_ok=True)
PARTS=[];LIB={};u=lambda v:round(v/.254,6)
def lib(c):
 if c=='PCB_TESTPOINT' and c not in LIB:
  pin='P~show~0~1~0~0~0~ggeTP~0^^0~0^^M 0 0 h 10~#880000^^1~12~3~0~TP~start~~7pt^^1~0~-3~0~1~start~~7pt^^0~0~0^^0~M 0 0'
  LIB[c]={'title':'PCB test point (fabricated copper)','uuid':'marketsys-tp-symbol','dataStr':{'head':{'docType':'2','c_para':{'pre':'TP?'}},'shape':[pin]},'packageDetail':{'title':'TESTPOINT_1MM','uuid':'marketsys-tp-1mm','dataStr':{'head':{'docType':'4','x':0,'y':0,'c_para':{'package':'TESTPOINT_1MM','Contributor':'MarketSys'}},'shape':['PAD~ELLIPSE~0~0~3.937008~3.937008~1~~1~0~~0~ggeTPpad~0~~Y~0']}}}
 if c not in LIB:
  LIB[c]=json.loads((ROOT.parent/'library-cache'/f'{c}.json').read_bytes())['result']
 return LIB[c]
def add(ref,c,nets,sheet,x=None,y=None,value=None,board='main',dnp=False):
 j=lib(c);pins={}
 for s in j['dataStr']['shape']:
  if s.startswith('P~'):
   a=s.split('^^');pins[a[0].split('~')[3]]=a[3].split('~')[4]
 nets={str(k):v for k,v in nets.items()}
 assert set(nets)<=set(pins),(ref,set(nets)-set(pins))
 p=dict(ref=ref,c=c,nets={n:nets.get(n) for n in pins},pins=pins,sheet=sheet,x=x,y=y,
        value=value or j['title'],board=board,dnp=dnp)
 PARTS.append(p);return p
def two(ref,c,a,b,sheet,x=None,y=None,value=None,**kw):return add(ref,c,{'1':a,'2':b},sheet,x,y,value,**kw)
def cap(ref,c,a,sheet,x=None,y=None,gnd='GND'):return two(ref,c,a,gnd,sheet,x,y)
def r(ref,c,a,b,sheet,x=None,y=None):return two(ref,c,a,b,sheet,x,y)

# Raw battery minus is isolated from system ground by the protection FET pair.
add('J_BAT','C131337',{1:'BAT',2:'CELL_MINUS'},'01-power',7,5)
add('J_NTC','C131339',{1:'CELL_TS',2:'GND'},'01-power',19,5)
add('U_PROT','C2876282',{2:'PROT_CHG',3:'PROT_DSG',4:'CELL_MINUS',5:'PROT_VBAT',6:'PROT_VMINUS'},'01-power',7,13)
add('Q_PROT','C16052',{1:'PROT_COMMON',8:'PROT_COMMON',2:'GND',3:'GND',4:'PROT_CHG',5:'PROT_DSG',6:'CELL_MINUS',7:'CELL_MINUS'},'01-power',8,19)
r('R_PROT_VBAT','C23138','BAT','PROT_VBAT','01-power',4,11)
r('R_PROT_VM','C4190','GND','PROT_VMINUS','01-power',11,13)
cap('C_PROT','C1591','PROT_VBAT','01-power',7,10,gnd='CELL_MINUS')
add('U_CHG','C54313',{1:'CELL_TS',2:'BAT',3:'BAT',4:'GND',5:'GND',6:'USB_ILIM_SELECT',7:'PGOOD_N',8:'GND',9:'CHG_N',10:'SYS',11:'SYS',12:'CHG_ILIM',13:'USB5V',16:'CHG_ISET',17:'GND'},'01-power',18,24)
r('R_ISET','C4211','CHG_ISET','GND','01-power',22,25)
r('R_ILIM','C4211','CHG_ILIM','GND','01-power',22,22)
r('R_ILIM_DEFAULT','C25803','USB_ILIM_SELECT','GND','01-power',17,29)
r('R_ILIM_500','C21189','USB_ILIM_SELECT','USB3V3','01-power',20,29)
PARTS[-1]['dnp']=True
cap('C_CHG_IN','C15849','USB5V','01-power',15,25)
cap('C_CHG_BAT','C15850','BAT','01-power',15,22)
cap('C_CHG_SYS','C15850','SYS','01-power',20,20)
add('U_REG','C15516',{1:'RAK3V3',2:'REG_L2',3:'GND',4:'REG_L1',5:'SYS',6:'REG_EN',7:'GND',8:'SYS',9:'GND',10:'RAK3V3',11:'GND'},'02-regulator',29,29)
two('L_REG','C83434','REG_L1','REG_L2','02-regulator',25,29)
cap('C_REG_IN','C15850','SYS','02-regulator',29,33)
cap('C_REG_OUT1','C15850','RAK3V3','02-regulator',32,27)
cap('C_REG_OUT2','C15850','RAK3V3','02-regulator',32,30)
cap('C_REG_A','C1591','SYS','02-regulator',30,25)
r('R_REG_EN','C25803','SYS','REG_EN','02-regulator',26,34)
# DNP service resistor closes EN to ground when fitted, leaving charging active.
two('R_OFF','C21189','REG_EN','GND','02-regulator',29,36,dnp=True)
# OFF clamps EN to ground; charger and protection stay connected. ON opens clamp.
add('SW_POWER','C431547',{1:'GND',2:'REG_EN',4:'GND',5:'GND'},'02-regulator',42,61.5)

# Radio reference implementation follows RAK's RAK3272-SiP schematic.
rn={1:'SWDIO',2:'SWCLK',3:'RAK3V3',4:'RAK3V3',6:'RAK3V3',7:'RAK3V3',
 10:'SMPS_CORE',11:'RAK_SMPS_IN',13:'SMPS_SW',14:'GPIO_BLUE',15:'GPIO_RED',16:'GPIO_GREEN',
 29:'RAK_TX',30:'RAK_RX',37:'RF_OUT',43:'BOOT0',44:'NRST',53:'RAK_PA',54:'RAK_RF',55:'RAK3V3',
 58:'BAT_ADC',59:'BAT_SAMPLE_EN'}
for i in [12,28,35,36,38,39,46,47,52,56,*range(65,74)]:rn[i]='GND'
add('U_RAK','C19818883',rn,'03-radio',44,16)
two('FB_SMPS','C12391','RAK3V3','RAK_SMPS_IN','03-radio',33,18)
two('FB_PA','C12391','RAK3V3','RAK_PA','03-radio',47,6)
two('FB_RF','C12391','RAK3V3','RAK_RF','03-radio',43,6)
two('L_SMPS','C83434','SMPS_SW','SMPS_CORE','03-radio',34,22)
for ref,c,net,x,y in [('C_RAK1','C19666','RAK3V3',34,11),('C_RAK2','C1591','RAK3V3',34,13.5),
 ('C_RTC','C15849','RAK3V3',34,8),('C_ANALOG','C15849','RAK3V3',34,16),
 ('C_VDD2','C19666','RAK3V3',41,6),('C_VDD2_HF','C1591','RAK3V3',39,6),
 ('C_PA','C15849','RAK_PA',49,8),('C_RF','C15849','RAK_RF',45,8),
 ('C_SMPS_IN','C1591','RAK_SMPS_IN',31,18),('C_SMPS_CORE','C1623','SMPS_CORE',35,25),
 ('C_SMPS_CORE_HF','C1591','SMPS_CORE',38,25)]:cap(ref,c,net,'03-radio',x,y)
r('R_RESET','C25804','RAK3V3','NRST','03-radio',53,11)
cap('C_RESET','C1591','NRST','03-radio',56,11)
r('R_BOOT','C25804','BOOT0','GND','03-radio',56,14)
# RF series zero-ohm and optional shunt matching capacitors.
r('R_RF','C21189','RF_OUT','ANT','03-radio',53,18.1)
add('J_ANT','C434808',{1:'GND',2:'ANT',3:'GND'},'03-radio',58,18.75)
# No shunt footprints: avoid unloaded RF stubs in the alpha launch.

add('J_DAP','C131342',{1:'GND',2:'SWDIO',3:'SWCLK',4:'NRST',5:'DAP_TX',6:'RAK_TX'},'03-radio',44,55)
r('R_UART_USB','C21189','USB_TX_RAK','RAK_RX','03-radio',32,45)
two('R_UART_DAP','C21189','DAP_TX','RAK_RX','03-radio',32,48,dnp=True)
r('R_RX_IDLE','C25803','RAK3V3','RAK_RX','03-radio',35,48)

# USB bridge powered only by USB. Dual-supply isolation prevents UART backpower.
usb={'A1B12':'GND','B1A12':'GND','A4B9':'VBUS','B4A9':'VBUS','A5':'CC1','B5':'CC2',
 'B7':'USB_DN','A7':'USB_DN','A6':'USB_DP','B6':'USB_DP','1':'GND','2':'GND','3':'GND','4':'GND'}
add('J_USB','C165948',usb,'04-usb',10,59)
r('R_CC1','C23186','CC1','GND','04-usb',16,55)
r('R_CC2','C23186','CC2','GND','04-usb',4,55)
two('F_USB','C206993','VBUS','USB5V','04-usb',20,55)
add('D_USB','C12333',{1:'GND',2:'USB_DN',3:'USB_DP',4:'USB5V'},'04-usb',9,53)
add('U_USB_LDO','C82942',{1:'USB5V',2:'GND',3:'USB5V',5:'USB3V3'},'04-usb',20,49)
cap('C_USB_LDO_IN','C15849','USB5V','04-usb',17,49)
cap('C_USB_LDO_OUT','C15849','USB3V3','04-usb',23,49)
r('R_USB_DISCHARGE','C25804','USB3V3','GND','04-usb',20,46)
add('U_USB','C84681',{1:'GND',2:'CH_TX',3:'CH_RX',4:'USB3V3',5:'USB_DP',6:'USB_DN',9:'USB3V3',10:'USB3V3',11:'USB3V3',12:'USB3V3',15:'GND',16:'USB3V3'},'04-usb',10,43)
cap('C_USB_HF','C1591','USB3V3','04-usb',6,36)
add('U_ISO_TX','C7843',{1:'USB3V3',2:'GND',3:'CH_TX',4:'USB_TX_RAK',5:'USB3V3',6:'RAK3V3'},'04-usb',24,39)
add('U_ISO_RX','C7843',{1:'RAK3V3',2:'GND',3:'RAK_TX',4:'CH_RX',5:'RAK3V3',6:'USB3V3'},'04-usb',24,43)
for ref,net,x,y in [('C_ISOT_A','USB3V3',21,36),('C_ISOT_B','RAK3V3',27,36),
 ('C_ISOR_A','RAK3V3',27,46),('C_ISOR_B','USB3V3',21,43)]:cap(ref,'C1591',net,'04-usb',x,y)
r('R_CH_RX_IDLE','C25803','USB3V3','CH_RX','04-usb',17,40)

# One current source; mutually exclusive low-side MOSFET selection.
add('U_LED','C35634',{1:'LED_ISET',2:'GND',3:'SYS',4:'SYS',5:'LED_PLUS',6:'LED_PLUS',8:'LED_EN',9:'GND'},'05-led',44,35)
r('R_LED_SET','C22797','LED_ISET','GND','05-led',39,32)
cap('C_LED','C15849','SYS','05-led',44,30)
r('R_LED_EN_PD','C25803','LED_EN','GND','05-led',39,38)
for color,x,pin in [('BLUE',50,14),('RED',55,15),('GREEN',60,16)]:
 add('Q_'+color,'C20917',{1:'GATE_'+color,2:'GND',3:color+'_K'},'05-led',x,41)
 r('R_GATE_'+color,'C21190','GPIO_'+color,'GATE_'+color,'05-led',x,45)
 r('R_PD_'+color,'C25804','GATE_'+color,'GND','05-led',x,48)
 add('D_EN_'+color,'C2991936',{1:'LED_EN',2:'GPIO_'+color},'05-led',x,32)
add('J_LED','C131334',{1:'LED_PLUS',2:'RED_K',3:'GREEN_K',4:'BLUE_K'},'05-led',54,5)

# Switched divider: no permanent battery -> unpowered ADC injection path.
add('Q_SENSE','C181094',{1:'SENSE_GATE',2:'BAT',3:'BAT_SENSE_ON'},'06-battery-sense',6,29)
add('Q_SENSE_CTL','C20526',{1:'SENSE_BASE',2:'GND',3:'SENSE_GATE'},'06-battery-sense',6,33)
r('R_SENSE_GATE','C25803','BAT','SENSE_GATE','06-battery-sense',3,27)
r('R_SENSE_BASE','C25803','BAT_SAMPLE_EN','SENSE_BASE','06-battery-sense',3,35)
r('R_SENSE_PD','C25803','SENSE_BASE','GND','06-battery-sense',8,36)
r('R_ADC_TOP','C25803','BAT_SENSE_ON','BAT_ADC','06-battery-sense',6,25)
r('R_ADC_BOTTOM','C25803','BAT_ADC','GND','06-battery-sense',9,25)
cap('C_ADC','C1591','BAT_ADC','06-battery-sense',9,28)

# Fabricated test points have no purchased BOM/CPL item.
for ref,net,x,y in [('TP_USB','USB5V',25,59),('TP_BAT','BAT',29,59),('TP_SYS','SYS',33,59),('TP_3V3','RAK3V3',29,62),('TP_GND','GND',33,62),('TP_LED','LED_PLUS',25,62),('TP_ADC','BAT_ADC',35,53),('TP_BOOT','BOOT0',61,13)]:
 add(ref,'PCB_TESTPOINT',{1:net},'06-battery-sense',x,y)

# LED carrier: LED pad 2 is red anode AND thermal copper, never ground.
add('LED1','C5137302',{1:'LED_PLUS',2:'LED_PLUS',3:'LED_PLUS',4:'BLUE_K',5:'RED_K',6:'GREEN_K'},'07-led-carrier',10,8,board='led')
add('J_LED_CARRIER','C131334',{1:'LED_PLUS',2:'RED_K',3:'GREEN_K',4:'BLUE_K'},'07-led-carrier',10,16,board='led')

def padgeom(a,hx,hy):
 x=(float(a[2])-hx)*.254;y=(float(a[3])-hy)*.254;w=float(a[4])*.254;h=float(a[5])*.254
 if a[1]=='POLYGON' and len(a)>10 and a[10].strip():
  nums=list(map(float,a[10].split()));g=Polygon([((xx-hx)*.254,(yy-hy)*.254) for xx,yy in zip(nums[::2],nums[1::2])])
 elif a[1]=='ELLIPSE':g=affinity.scale(Point(x,y).buffer(1,resolution=16),w/2,h/2,origin=(x,y))
 elif a[1]=='OVAL':
  if w>=h:g=LineString([(x-(w-h)/2,y),(x+(w-h)/2,y)]).buffer(h/2,resolution=12)
  else:g=LineString([(x,y-(h-w)/2),(x,y+(h-w)/2)]).buffer(w/2,resolution=12)
 else:g=box(x-w/2,y-h/2,x+w/2,y+h/2)
 # Polygon coordinates already contain rotation. Other pad primitives use field 11.
 if a[1]!='POLYGON' and len(a)>11 and a[11]:g=affinity.rotate(g,float(a[11]),origin=(x,y))
 return g
def footprint(p):
 j=lib(p['c']);d=j['packageDetail']['dataStr'];hx=float(d['head']['x']);hy=float(d['head']['y']);pads=[]
 for s in d['shape']:
  if s.startswith('PAD~'):
   a=s.split('~');pads.append(dict(pin=a[8],net=p['nets'].get(a[8]),shape=padgeom(a,hx,hy),layer=int(a[6]),hole=2*float(a[9])*.254,raw=a))
 p['pads']=pads
 # Courtyard uses copper plus silkscreen extent where available, then assembly margin.
 xs=[];ys=[]
 for s in d['shape']:
  a=s.split('~')
  if a[0]=='TRACK' and a[2] in ('3','12'):
   v=list(map(float,a[4].split()));xs.extend((v[i]-hx)*.254 for i in range(0,len(v),2));ys.extend((v[i]-hy)*.254 for i in range(1,len(v),2))
 for q in pads:
  a,b,c,e=q['shape'].bounds;xs.extend((a,c));ys.extend((b,e))
 p['body']=box(min(xs)-.3,min(ys)-.3,max(xs)+.3,max(ys)+.3)
for p in PARTS:footprint(p)

# Flag physical overlaps before creating an import document. Initial layout is editable.
def placed_body(p):return affinity.translate(p['body'],p['x'],p['y'])
def adjust_passives(board):
 parts=[p for p in PARTS if p['board']==board]
 # Keep major parts fixed; choose nearby free locations for the small supporting parts.
 fixed=[p for p in parts if p['ref'].startswith(('U_','J_','Q_','L_','LED','TP_','SW_'))]
 occupied=[placed_body(p) for p in fixed]
 W,H=(64,64) if board=='main' else (20,22)
 for p in [q for q in parts if q not in fixed]:
  ox,oy=p['x'],p['y'];candidates=[]
  offsets=sorted(((dx*dx+dy*dy,dx,dy) for dy in range(-20,21) for dx in range(-20,21)))
  for cost,dx,dy in offsets:
   x=ox+dx*.5;y=oy+dy*.5;g=affinity.translate(p['body'],x,y)
   if not box(.8,.8,W-.8,H-.8).contains(g):continue
   if any(g.intersects(t) for t in occupied):continue
   candidates.append((cost,x,y,g));break
  if not candidates:raise ValueError('No placement for '+p['ref'])
  _,p['x'],p['y'],g=min(candidates,key=lambda a:a[0]);occupied.append(g)
adjust_passives('main');adjust_passives('led')
# Rigid 180-degree orientation: former USB edge is now enclosure TOP (y=0).
for p in PARTS:
 p['angle']=180 if p['board']=='main' else 0
 if p['angle']:
  p['x'],p['y']=64-p['x'],64-p['y']
  p['body']=affinity.rotate(p['body'],180,origin=(0,0))
  for pad in p['pads']:pad['shape']=affinity.rotate(pad['shape'],180,origin=(0,0))


def translate_shape(s,dx,dy,ref,nets,rot=0,cx=0,cy=0):
 a=s.split('~');t=a[0]
 def trans(z,i):
  v=z+(dx if i%2==0 else dy)
  return round(2*(cx if i%2==0 else cy)-v if rot else v,6)
 def shift(i,j):a[i]=str(trans(float(a[i]),0));a[j]=str(trans(float(a[j]),1))
 if t=='PAD':
  shift(2,3);a[11]=str((float(a[11])+rot)%360);a[7]=nets.get(a[8]) or '';a[12]=ref+'_'+a[12]
  for idx in (10,14):
   if len(a)>idx and a[idx].strip():
    try:
     v=list(map(float,a[idx].split()));a[idx]=' '.join(str(trans(z,i)) for i,z in enumerate(v))
    except ValueError:pass
  if len(a)>19 and ',' in a[19]:
   xx,yy=map(float,a[19].split(','));a[19]=f'{trans(xx,0)},{trans(yy,1)}'
 elif t=='TRACK':
  v=list(map(float,a[4].split()));a[4]=' '.join(str(trans(z,i)) for i,z in enumerate(v));a[5]=ref+'_'+a[5]
 elif t=='CIRCLE':shift(1,2);a[6]=ref+'_'+a[6]
 elif t=='HOLE':shift(1,2)
 elif t=='TEXT':return None # Add unique reference/value text below.
 elif t in ('SVGNODE','ARC','SOLIDREGION','RECT'):return None # Pads retained; package body is drawn separately.
 else:return None
 return '~'.join(a)
def pcb(board):
 shapes=[];ps=[p for p in PARTS if p['board']==board];W,H=(64,64) if board=='main' else (20,22)
 for p in ps:
  j=lib(p['c']);d=j['packageDetail']['dataStr'];dx=u(p['x'])-float(d['head']['x']);dy=u(p['y'])-float(d['head']['y'])
  para=f"package`{j['packageDetail']['title']}`Supplier`LCSC`Supplier Part`{p['c']}`Manufacturer Part`{j['title']}`pre`{p['ref']}`Contributor`JLCEDA/EasyEDA Official Library`"
  bits=[f"LIB~{u(p['x'])}~{u(p['y'])}~{para}~{p['angle']}~~gge{p['ref']}~1~{j['packageDetail']['uuid']}~{int(p['dnp'])}"]
  for s in d['shape']:
   q=translate_shape(s,dx,dy,p['ref'],p['nets'],p['angle'],u(p['x']),u(p['y']))
   if q:bits.append(q)
  bits.append(f"TEXT~P~{u(p['x'])}~{u(p['y']-2)}~0.5~0~none~3~~3~{p['ref']}~~~ggeREF_{p['ref']}~~0~")
  bits.append(f"TEXT~N~{u(p['x'])}~{u(p['y']+2)}~0.5~0~none~12~~3~{p['value']}~~~ggeVAL_{p['ref']}~~0~")
  shapes.append('#@$'.join(bits))
  for q in p['pads']:q['global']=affinity.translate(q['shape'],p['x'],p['y'])
 if board=='main':
  for value,xx,yy in [('BATTERY',7,2),('CELL NTC',19,2),('LED + R G B',54,2),('DAP: GND IO CK RST TX RX',44,60),('USB-C',10,63),('POWER',42,58.5),('ENCLOSURE TOP',26,63)]:
   xx,yy=64-xx,64-yy
   shapes.append(f'TEXT~L~{u(xx)}~{u(yy)}~0.45~0~none~3~~2.6~{value}~~~ggeLABEL_{xx}_{yy}~~0~')
 shapes.append('TRACK~0.4~10~~'+f'0 0 {u(W)} 0 {u(W)} {u(H)} 0 {u(H)} 0 0'+f'~ggeOUTLINE_{board}~0')
 for i,(x,y) in enumerate([(3,3),(61,3),(3,61),(61,61)] if board=='main' else [(3,3),(17,3)]):
  shapes.append(f'HOLE~{u(x)}~{u(y)}~{u(2.7)}~ggeMOUNT_{board}{i}~0')
 doc={'head':{'docType':'3','editorVersion':'6.5.61','newgId':True,'c_para':{'name':'MarketSys Alpha '+board,'STATUS':'ENGINEERING REVIEW - NOT ORDER RELEASE'}},
 'canvas':'CA~1600~1600~#000000~yes~#FFFFFF~1~1600~1600~line~1~mm~1~45~visible~0.5~0~0',
 'layers':['1~TopLayer~#FF0000~true~true~true','2~BottomLayer~#0000FF~true~false~true','3~TopSilkLayer~#FFFF00~true~false~true','4~BottomSilkLayer~#66CC33~false~false~true','5~TopPasterLayer~#808080~false~false~true','6~BottomPasterLayer~#800000~false~false~true','7~TopSolderLayer~#800080~false~false~true','8~BottomSolderLayer~#AA00FF~false~false~true','10~BoardOutLine~#FF00FF~true~false~true','11~Multi-Layer~#C0C0C0~true~false~true','12~Document~#FFFFFF~true~false~true'],
 'shape':shapes,'BBox':{'x':0,'y':0,'width':u(W),'height':u(H)},'DRCRULE':{'trackWidth':u(.18),'clearance':u(.15),'track2Track':u(.15),'pad2Pad':u(.15),'track2Pad':u(.15),'hole2Hole':u(.25),'holeSize':u(.3),'viaHoleDiameter':u(.3),'viaDiameter':u(.6)}}
 (OUT/'pcb'/f'MarketSys-alpha-{board}.json').write_text(json.dumps(doc,indent=2))
 return doc
DOCS={b:pcb(b) for b in ('main','led')}

def schematic(sheet):
 ps=[p for p in PARTS if p['sheet']==sheet];shapes=[];gx=80;gy=100;colwidth=570;rowheight=0;maxx=0
 def txt(v,x,y,kind='L'):return f'T~{kind}~{x}~{y}~0~#000080~Arial~10pt~~~~comment~{v}~1~start~ggeTXT{len(shapes)}_{x}_{y}~0~'
 shapes.append(txt('MarketSys Alpha / '+sheet+' / engineering review',60,50))
 for i,p in enumerate(ps):
  pins=list(p['pins']);rows=math.ceil(len(pins)/2);height=max(50,rows*20+10)
  if gy+height>1700:gx+=colwidth;gy=100
  x=gx+200;y=gy;bits=[f"LIB~{x}~{y}~package`{lib(p['c'])['packageDetail']['title']}`Supplier`LCSC`Supplier Part`{p['c']}`Manufacturer Part`{lib(p['c'])['title']}`spicePre`X`~~0~gge{p['ref']}~~{lib(p['c'])['uuid']}~~0~",txt(p['ref']+(' DNP' if p['dnp'] else ''),x-80,y-30,'P'),txt(p['value'],x-80,y-15,'N'),f'R~{x-80}~{y}~~~160~{height}~#880000~1~0~none~ggeBODY_{p["ref"]}~0']
  for n,pin in enumerate(pins):
   side=-1 if n<rows else 1;py=y+15+(n%rows)*20;px=x+side*100;angle=180 if side<0 else 0
   bits.append(f'P~show~0~{pin}~{px}~{py}~{angle}~ggePIN_{p["ref"]}_{pin}~0^^{px}~{py}^^M {px} {py} h {-side*20}~#880000^^1~{x+side*75}~{py+3}~0~{p["pins"][pin]}~{"end" if side>0 else "start"}~~7pt^^1~{px-side*8}~{py-3}~0~{pin}~start~~7pt^^0~{px}~{py}^^0~M {px} {py}')
   net=p['nets'][pin]
   if net:
    ex=px+side*70;shapes.append(f'W~{px} {py} {ex} {py}~#008800~1~0~none~ggeW_{p["ref"]}_{pin}~0')
    shapes.append(f'N~{ex}~{py}~0~#0000FF~{net}~ggeN_{p["ref"]}_{pin}~start~{ex+2}~{py-3}~Arial~7pt~0')
   else:shapes.append(f'O~{px}~{py}~ggeNC_{p["ref"]}_{pin}~M{px-3},{py-3} L{px+3},{py+3} M{px-3},{py+3} L{px+3},{py-3}~#0000FF~0')
  shapes.append('#@$'.join(bits));gy+=height+90;maxx=max(maxx,x+300)
 doc={'head':{'docType':'1','editorVersion':'6.5.61','newgId':True,'c_para':{'name':'MarketSys Alpha '+sheet}},'canvas':f'CA~{maxx+100}~1800~#FFFFFF~yes~#CCCCCC~5~{maxx+100}~1800~line~5~pixel~5~0~0','shape':shapes,'BBox':{'x':40,'y':30,'width':maxx,'height':1740},'colors':{}}
 (OUT/'schematic'/f'{sheet}.json').write_text(json.dumps(doc,indent=2))
for sheet in sorted(set(p['sheet'] for p in PARTS)):schematic(sheet)

# Machine-readable assembly and design connectivity, generated from the same assignments.
for board in ('main','led'):
 ps=[p for p in PARTS if p['board']==board]
 with (OUT/'assembly'/f'{board}-BOM.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Comment','Designator','Footprint','LCSC Part #','Quantity','Assembly'])
  for p in ps:
   if not p['dnp'] and p['c']!='PCB_TESTPOINT':w.writerow([p['value'],p['ref'],lib(p['c'])['packageDetail']['title'],p['c'],1,'THT' if any(q['hole']>0 for q in p['pads']) else 'SMT'])
 with (OUT/'assembly'/f'{board}-CPL.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
  H=64 if board=='main' else 22
  for p in ps:
   if not p['dnp'] and p['c']!='PCB_TESTPOINT':w.writerow([p['ref'],f'{p["x"]:.4f}mm',f'{H-p["y"]:.4f}mm','Top',p['angle']])
 with (OUT/'assembly'/f'{board}-DNP.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['Reference','MPN','Reason'])
  for p in ps:
   if p['dnp']:w.writerow([p['ref'],p['value'],'Optional configuration/matching; do not populate'])
with (OUT/'checks'/'pin-net-map.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Board','Reference','Pin','Function','Net'])
 for p in PARTS:
  for pin,name in p['pins'].items():w.writerow([p['board'],p['ref'],pin,name,p['nets'][pin] or 'NC'])

# Specctra input for a real router. Netless NC pads remain physical obstacles.
def dsn(board):
 ps=[p for p in PARTS if p['board']==board];W,H=(64,64) if board=='main' else (20,22)
 # micron coordinates; same positive-down convention through routing/import.
 q=lambda v:str(round(v*1000,3));ss=[f'(pcb "MarketSys-{board}"',' (parser (string_quote ") (space_in_quoted_tokens on))',' (resolution um 10)',' (unit um)',' (structure','  (layer F.Cu (type signal) (property (index 0)))','  (layer B.Cu (type signal) (property (index 1)))',f'  (boundary (path pcb 0 0 0 {q(W)} 0 {q(W)} {q(H)} 0 {q(H)} 0 0))','  (via VIA_06_03)','  (rule (width 180) (clearance 150))', '  (autoroute_settings (fanout off) (autoroute on) (postroute off) (vias on))', ' )',' (placement']
 # Keepouts are inserted before structure closure, not in placement.
 end=ss.index(' )')
 if board=='main':
  ss.insert(end,'  (keepout RF_RETURN (rect B.Cu 3800 43200 13800 47600))');end+=1
 holes=[(3,3),(61,3),(3,61),(61,61)] if board=='main' else [(3,3),(17,3)]
 for layer in ('F.Cu','B.Cu'):
  for side,rect in [('L',(0,0,250,H*1000)),('R',(W*1000-250,0,W*1000,H*1000)),('T',(0,0,W*1000,250)),('B',(0,H*1000-250,W*1000,H*1000))]:
   ss.insert(end,f'  (keepout EDGE_{side}_{layer} (rect {layer} '+ ' '.join(str(v) for v in rect)+'))');end+=1
 for i,(xx,yy) in enumerate(holes):
  for layer in ('F.Cu','B.Cu'):
   ss.insert(end,f'  (keepout MOUNT_{i}_{layer} (circle {layer} 3400 {q(xx)} {q(yy)}))');end+=1
 for p in ps:ss.append(f'  (component PKG_{p["ref"]} (place {p["ref"]} {q(p["x"])} {q(p["y"])} front 0))')
 ss+=[' )',' (library'];stacks=[]
 for p in ps:
  ss.append(f'  (image PKG_{p["ref"]}')
  for k,pad in enumerate(p['pads']):
   pin=pad['pin'];name='PS_'+p['ref']+'_'+str(k);g=pad['shape'];cx,cy=g.centroid.coords[0]
   ss.append(f'   (pin {name} {pin} {q(cx)} {q(cy)})')
   local=affinity.translate(g,-cx,-cy);coords=list(local.exterior.coords)[:-1]
   # Rounded shapes are represented exactly enough for router clearance.
   poly=' '.join(q(v) for xy in coords for v in xy)
   layers=['F.Cu','B.Cu'] if pad['layer']==11 else ['F.Cu' if pad['layer']==1 else 'B.Cu']
   stacks.append('  (padstack '+name+' '+ ' '.join(f'(shape (polygon {la} 0 {poly}))' for la in layers)+' (attach off))')
  ss.append('  )')
 ss+=stacks;ss+=['  (padstack VIA_06_03 (shape (circle F.Cu 600)) (shape (circle B.Cu 600)) (attach off))',' )',' (network']
 nets=collections.defaultdict(list)
 for p in ps:
  for pad in p['pads']:
   if pad['net']:nets[pad['net']].append(p['ref']+'-'+pad['pin'])
 for n,pins in nets.items():ss.append('  (net '+n+' (pins '+' '.join(pins)+'))')
 ss.append('  (class default '+' '.join(nets)+' (circuit (use_via VIA_06_03)) (rule (width 180) (clearance 150)))')
 ss+=[' )',' (wiring']
 if board=='main':
  fixed=[('RF_OUT',.18,[(49.649976,18.100072),(51.1,18.100072)]),
         ('RF_OUT',1.4,[(51.1,18.100072),(51.85,18.1)]),
         ('RF_OUT',.3,[(51.85,18.1),(52.246636,18.1)]),
         ('ANT',.3,[(53.753364,18.1),(54.15,18.1)]),
         ('ANT',1.4,[(54.15,18.1),(54.5,18.1)]),
         ('ANT',.3,[(54.5,18.1),(54.9,17.7),(54.9,16.7),(58,16.7),(58,18.099887)]),
         ('REG_L1',.35,[(26.150112,29),(26.65,29.500126),(27.842522,29.500126)]),
         ('REG_L2',.35,[(23.849888,29),(23.0,29),(23.0,26.4),(27.0,26.4),(27.1,26.5),(27.1,28.500128),(27.842522,28.500128)])]
  for net,width,pts in fixed:
   coord=' '.join(q(64-v) for xy in pts for v in xy)
   ss.append(f'  (wire (path F.Cu {q(width)} {coord}) (net {net}) (type protect))')
 ss+=[' )',')'];(OUT/'pcb'/f'{board}.dsn').write_text('\n'.join(ss))
for b in ('main','led'):dsn(b)

# Physical placement check, including non-populated footprints.
overlaps=[]
for board in ('main','led'):
 ps=[p for p in PARTS if p['board']==board]
 for i,p in enumerate(ps):
  for z in ps[i+1:]:
   if placed_body(p).intersection(placed_body(z)).area>.02:overlaps.append([board,p['ref'],z['ref']])
(OUT/'checks'/'placement-check.json').write_text(json.dumps({'courtyard_overlaps':overlaps},indent=2))
serial=[]
for p in PARTS:
 z={k:v for k,v in p.items() if k not in ('pads','body')};z['pads']=[{'pin':a['pin'],'net':a['net'],'layer':a['layer'],'hole':a['hole'],'polygon':list(a['global'].exterior.coords)} for a in p['pads']];serial.append(z)
(OUT/'checks'/'design.json').write_text(json.dumps(serial,indent=2))
for c,j in LIB.items():
 (OUT/'library'/f'{c}-symbol.json').write_text(json.dumps(j['dataStr'],indent=2))
 (OUT/'library'/f'{c}-footprint.json').write_text(json.dumps(j['packageDetail']['dataStr'],indent=2))
(OUT/'library'/'SOURCE.md').write_text('Component geometry: JLCEDA/EasyEDA Official Library. Original source metadata and license fields retained in library JSON. https://lceda.cn/ https://easyeda.com\n')
print(f'Generated {len(PARTS)} component instances, seven schematic sheets, two placed boards and assembly CSVs.')
print('Courtyard overlaps:',overlaps)
print('STATUS: routing and native-editor checks pending. NOT ORDER RELEASE.')
