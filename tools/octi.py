import json,math
D=json.load(open('network.json'));N=D['N'];E=D['E']
P=lambda k:(N[k][1],N[k][2])
def ok(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    return dx==0 or dy==0 or abs(abs(dx)-abs(dy))<=1
bad=[]
for e in E:
    pts=[P(e['a'])]+[tuple(v) for v in (e.get('via') or [])]+[P(e['b'])]
    nb=sum(1 for i in range(len(pts)-1) if not ok(pts[i],pts[i+1]))
    if nb: bad.append((N[e['a']][0]+'–'+N[e['b']][0],e['line'],nb))
print(len(bad),'of',len(E),'edges have non-metro-angle pieces')
print(', '.join(f"{a} ({l})" for a,l,n in bad))
