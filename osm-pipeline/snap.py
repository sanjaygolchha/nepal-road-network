import pickle,math,json
from coords import P
adj=pickle.load(open('graph.pkl','rb'));comp,BIG=pickle.load(open('comp.pkl','rb'))
def hav(a,b):
    R=6371.0;la1,lo1=math.radians(a[1]),math.radians(a[0]);la2,lo2=math.radians(b[1]),math.radians(b[0])
    return 2*R*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin((lo2-lo1)/2)**2))
grid={}
for p,es in adj.items():
    if comp[p]!=BIG: continue
    best=min(e[1] for _,e in es)
    grid.setdefault((int(p[0]*20),int(p[1]*20)),[]).append((p,best))
snap={}
for k,pt in P.items():
    gx,gy=int(pt[0]*20),int(pt[1]*20);cand=[]
    for dx in (-2,-1,0,1,2):
        for dy in (-2,-1,0,1,2): cand+=grid.get((gx+dx,gy+dy),[])
    main=[(hav(pt,p),p) for p,w in cand if w<=1.3]
    anyc=[(hav(pt,p),p) for p,w in cand]
    m=min(main) if main else (99,None); a=min(anyc) if anyc else (99,None)
    snap[k]=(m if m[0]<=4 or m[0]<=a[0]+1 else a)
bad={k:round(v[0],1) for k,v in snap.items() if v[0]>2.5}
print('snapped',len(snap),'far (>2.5km):',bad)
pickle.dump({k:(v[1] if v[0]<20 else None) for k,v in snap.items()},open('snap.pkl','wb'))
