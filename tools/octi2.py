import json,math
D=json.load(open('network_pre_octi.json'));N=D['N'];E=D['E']
P=lambda k:(N[k][1],N[k][2])
key=lambda e:e['a']+'-'+e['b']
MAN={ # hand-drawn metro paths (via points)
 'het-glm':[[1000,590],[775,590],[755,570]],
 'sin-het':[[1236,590],[1110,590],[1060,640]],
 'gai-sin':[[1278,602]],
 'sur-dad':[[392,455],[233,455]],
 'ktm-het':[[1085,445],[1085,605]],
 'rid-kus':[[651,451],[651,409],[700,360]],
}
def ok(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];return dx==0 or dy==0 or abs(abs(dx)-abs(dy))<=1
def segdist(p,a,b):
    ax,ay=a;bx,by=b;px,py=p;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L));return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
def paths():
    out=[]
    for e in E:
        pts=[P(e['a'])]+[tuple(v) for v in (e.get('via') or [])]+[P(e['b'])];out.append((e,pts))
    return out
def score(segs,e,others):
    s=0
    for a,b in segs:
        if math.hypot(b[0]-a[0],b[1]-a[1])<6: s+=30
        for k,n in N.items():
            if k in (e['a'],e['b']): continue
            if segdist((n[1],n[2]),a,b)<11: s+=100
        for (oa,ob) in others:  # near-parallel overlap with other lines
            m=((a[0]+b[0])/2,(a[1]+b[1])/2)
            if segdist(m,oa,ob)<4: s+=60
    return s
changed=0
for e in E:
    k=key(e);k2=e['b']+'-'+e['a']
    if k in MAN or k2 in MAN: e['via']=MAN.get(k,MAN.get(k2));changed+=1;continue
for e in E:
    k=key(e)
    if k in MAN or (e['b']+'-'+e['a']) in MAN: continue
    pts=[P(e['a'])]+[tuple(v) for v in (e.get('via') or [])]+[P(e['b'])]
    if all(ok(pts[i],pts[i+1]) for i in range(len(pts)-1)): continue
    others=[(p[i],p[i+1]) for oe,p in paths() if oe is not e for i in range(len(p)-1)]
    new=[pts[0]]
    for i in range(len(pts)-1):
        a,b=pts[i],pts[i+1]
        if ok(a,b): new.append(b);continue
        dx,dy=b[0]-a[0],b[1]-a[1];m=min(abs(dx),abs(dy));sx,sy=(1 if dx>0 else -1),(1 if dy>0 else -1)
        c1=(a[0]+sx*m,a[1]+sy*m); c2=(b[0]-sx*m,b[1]-sy*m)
        s1=score([(a,c1),(c1,b)],e,others); s2=score([(a,c2),(c2,b)],e,others)
        new+= [c1 if s1<=s2 else c2, b]
    e['via']=[list(map(round,p)) for p in new[1:-1]] or None; changed+=1
# parallel 'shared section' lines follow their base edge's path
for e in E:
    if 'o' in e['fl']:
        for b in E:
            if b is not e and 'o' not in b['fl'] and {b['a'],b['b']}=={e['a'],e['b']}:
                v=b.get('via');e['via']=(v if b['a']==e['a'] else (v[::-1] if v else None));break
json.dump(D,open('network.json','w'),ensure_ascii=False,separators=(',',':'))
left=[N[e['a']][0]+'–'+N[e['b']][0] for e,pts in paths() if not all(ok(pts[i],pts[i+1]) for i in range(len(pts)-1))]
print('changed',changed,'| still off-angle:',left)
