import pickle,json,heapq,math
adj=pickle.load(open('graph.pkl','rb'));snap=pickle.load(open('snap.pkl','rb'))
net=json.load(open('net.json'))
def route(a,b,limit):
    s,t=snap[a],snap[b];dist={s:0};prev={};pq=[(0,s)];seen=set()
    while pq:
        d,u=heapq.heappop(pq)
        if u in seen: continue
        seen.add(u)
        if u==t: break
        if d>limit: return None
        for v,e in adj[u]:
            nd=d+e[0]*e[1]
            if nd<dist.get(v,1e18): dist[v]=nd;prev[v]=(u,e);heapq.heappush(pq,(nd,v))
    if t not in prev and s!=t: return None
    L=0;pv=0;br=0;cls={};nm={};x=t
    while x!=s:
        u,e=prev[x];L+=e[0];pv+=e[0] if e[4] else 0;br+=e[5];cls[e[2]]=cls.get(e[2],0)+e[0]
        if e[3]: nm[e[3]]=nm.get(e[3],0)+e[0]
        x=u
    return dict(km=round(L,1),paved=round(100*pv/L) if L else 0,bridges=br,cls=max(cls,key=cls.get) if cls else '',name=max(nm,key=nm.get) if nm else '')
out={}
for e in net['E']:
    if 'o' in e['fl']: continue
    r=route(e['a'],e['b'],max(e['km']*4,80)) if snap.get(e['a']) and snap.get(e['b']) else None
    out[e['i']]=r
json.dump(out,open('osm_edges.json','w'))
N=net['N']
rows=[]
for e in net['E']:
    if 'o' in e['fl']: continue
    r=out[e['i']]
    if r is None or r['km']<0.5: rows.append((99,f"{N[e['a']][0]}–{N[e['b']][0]} ({e['line']}): ours {e['km']} | OSM: no route"));continue
    ratio=r['km']/max(e['km'],1)
    rows.append((abs(math.log(ratio)),f"{N[e['a']][0]}–{N[e['b']][0]} ({e['line']}): ours {e['km']} | OSM {r['km']} ({r['cls']}, {r['paved']}% paved, {r['name'][:30]})"))
rows.sort(reverse=True)
print('segments',len(rows))
for s,t in rows[:60]: print(round(s,2),t)
