import json,re,pickle,math,heapq
from coords import P
D=json.load(open('net_full.json'));N=D['N'];E=D['E'];LINES=D['LINES']
key=lambda e:e['a']+'-'+e['b']
def find(a,b,line=None):
    for e in E:
        if {e['a'],e['b']}=={a,b} and (line is None or e['line']==line) and 'o' not in e['fl']: return e
    raise Exception('no edge %s-%s'%(a,b))
def drop(a,b,line=None): E.remove(find(a,b,line))
def add(a,b,km,line,cls,fl='',via=None,d='b',off=None,mk=None):
    E.append(dict(a=a,b=b,km=km,line=line,cls=cls,fl=fl,via=via,d=d,off=off,mk=mk))
# 1. Mahendra Hwy order: Kohalpur - Lamahi - Bhalubang - Chandrauta
for a,b in [('koh','bhl'),('bhl','lmh'),('lmh','cnd')]: drop(a,b,'EW')
add('koh','lmh',109,'EW','T');add('lmh','bhl',27,'EW','T',d='-');add('bhl','cnd',34,'EW','T')
N['bhl'][1]=605; N['bhl'][4]=[0,20,'middle']
N['pyu'][1:3]=[625,595]; N['pyu'][4]=[0,16,'middle']; N['pyu'][5]=None
# 2. Postal order: Lumbini - Taulihawa - Krishnanagar - Rajpur; feeders
for a,b in [('lum','krn'),('krn','tau'),('tau','rjp')]: drop(a,b,'PO')
add('lum','tau',25,'PO','P',d='a');add('tau','krn',29,'PO','P',d='a');add('krn','rjp',70,'PO','P',d='ll')
N['tau'][1]=674; N['tau'][4]=[-4,-9,'end']
N['krn'][1]=632; N['krn'][4]=[-4,20,'end']; N['krn'][6]['tg']=[-4,36,'end']
add('grs','tau',20,'FD','P',d='-')
# 3. Salleri via Okhaldhunga; Diktel-Salleri planned
add('okh','sll',47,'FD','R','h',d='-'); find('dik','sll')['fl']='hsu'
# 4. Mid-Hill west via Baitadi-Khodpe-Dadeldhura-Dipayal-Sanfebagar; Chainpur via Khodpe
N['khd']=['Khodpe',173,395,'j',[8,4,'start'],None]
drop('dad','bai','SE'); add('dad','khd',27,'SE','R','h',d='-'); add('khd','bai',58,'SE','R','h',via=[[148,370]],d='ur')
drop('bai','sfb','MH'); add('dip','sfb',67,'MH','P','h',d='r')
add('bai','khd',0,'MH','R','ox',via=[[148,370]],off=[5,0]); add('khd','dad',0,'MH','R','ox',off=[4,4]); add('dad','dip',0,'MH','R','ox',off=[0,5])
e=find('dip','chn'); e['a']='khd'; e['via']=None
N['mgl'][1]=360
# 5. Malekhu-Dhadingbesi
N['mlk']=['Malekhu',982,420,'j',[0,-8,'middle'],None]
drop('mug','gal','PR'); add('mug','mlk',40,'PR','T','h',d='-'); add('mlk','gal',20,'PR','T','h',d='-'); add('mlk','dhd',18,'FD','R','h',d='-')
# 6. Siraha direct link
add('mir','sir',18,'FD','R','',d='r')
json.dump({'N':N,'E':E,'LINES':LINES},open('net2.json','w'))
print('edges',len(E),'nodes',len(N))
