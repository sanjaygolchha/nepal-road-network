import sqlite3, struct, math, pickle, time
t0=time.time()
c=sqlite3.connect('roads.gpkg')
CLS={'motorway':1.0,'trunk':1.0,'trunk_link':1.0,'primary':1.0,'primary_link':1.0,'secondary':1.1,'secondary_link':1.1,'tertiary':1.3,'tertiary_link':1.3,'road':1.6,'unclassified':1.6,'track':2.2}
def parse(b):
    flags=b[3]; env=(flags>>1)&7; off=8+{0:0,1:32,2:48,3:48,4:64}[env]
    w=b[off:]; bo='<' if w[0]==1 else '>'; typ=struct.unpack(bo+'I',w[1:5])[0]
    dims=3 if (typ>1000 and typ<2000) or typ&0x80000000 else 2
    base=typ%1000 if typ<0x80000000 else typ&0xFFFF
    def ls(p):
        n=struct.unpack(bo+'I',w[p:p+4])[0];p+=4;pts=[]
        for i in range(n):
            x,y=struct.unpack(bo+'dd',w[p:p+16]);pts.append((x,y));p+=8*dims
        return pts,p
    if base==2: return [ls(5)[0]]
    if base==5:
        n=struct.unpack(bo+'I',w[5:9])[0];p=9;out=[]
        for i in range(n):
            bo2='<' if w[p]==1 else '>';p+=5;pts,p=ls(p);out.append(pts)
        return out
    return []
def hav(a,b):
    R=6371.0;la1,lo1=math.radians(a[1]),math.radians(a[0]);la2,lo2=math.radians(b[1]),math.radians(b[0])
    return 2*R*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))
ways=[]
q="select geom,highway,name,name_en,surface,bridge from roads where highway in (%s)"%','.join("'%s'"%k for k in CLS)
for g,hw,nm,nme,sf,br in c.execute(q):
    for pts in parse(g):
        if len(pts)>1: ways.append(([(round(x,6),round(y,6)) for x,y in pts],hw,nme or nm or '',sf or '',br or ''))
print('ways',len(ways),round(time.time()-t0,1))
cnt={}
for pts,*_ in ways:
    for i,p in enumerate(pts): cnt[p]=cnt.get(p,0)+(2 if i in (0,len(pts)-1) else 1)
adj={}
for pts,hw,nm,sf,br in ways:
    w=CLS[hw];seg=0.0;start=pts[0];paved=sf in ('asphalt','paved','concrete','sett','paving_stones','chipseal')
    for i in range(1,len(pts)):
        seg+=hav(pts[i-1],pts[i])
        if cnt[pts[i]]>1 or i==len(pts)-1:
            e=(seg,w,hw,nm,paved,br=='yes')
            adj.setdefault(start,[]).append((pts[i],e));adj.setdefault(pts[i],[]).append((start,e))
            start=pts[i];seg=0.0
print('graph nodes',len(adj),round(time.time()-t0,1))
pickle.dump(adj,open('graph.pkl','wb'))
