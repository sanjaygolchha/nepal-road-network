import pickle,json,heapq,math
adj=pickle.load(open('graph.pkl','rb'));snap=pickle.load(open('snap.pkl','rb'))
D=json.load(open('net2.json'));N=D['N'];E=D['E']
def route(a,b,limit):
    s,t=snap.get(a),snap.get(b)
    if not s or not t: return None
    dist={s:0};prev={};pq=[(0,s)];seen=set()
    while pq:
        d,u=heapq.heappop(pq)
        if u in seen: continue
        seen.add(u)
        if u==t: break
        if d>limit: return None
        for v,e in adj[u]:
            nd=d+e[0]*e[1]
            if nd<dist.get(v,1e18): dist[v]=nd;prev[v]=(u,e);heapq.heappush(pq,(nd,v))
    if t not in prev: return None
    L=0;nm={};x=t
    while x!=s:
        u,e=prev[x];L+=e[0]
        if e[3]: nm[e[3]]=nm.get(e[3],0)+e[0]
        x=u
    return round(L,1),(max(nm,key=nm.get) if nm else '')
# distances kept on purpose (OSM path unreliable here, or official/old-map figure preferred)
KEEP={'bas-rnk','man-ngm','phi-chy','hil-khb','sfb-dai','krn-rjp','dik-sll','lal-mal'}
OVR={'nau-gal':22,'lmk-chs':13,'kal-brg':14,'par-bhw':24,'kha-brh':30,'cnd-krn':20,'bas-myg':26,'bhl-pyu':68,'cnp-lal':27,'lal-bar':32,'nij-cnp':22,'pat-nij':18,'ila-rnk':47,'lmh-bhl':27,'bhl-cnd':34,'koh-lmh':109,'mug-mlk':40,'mlk-gal':20,'mlk-dhd':18,'mir-sir':18,'okh-sll':47,'dad-khd':27,'khd-bai':58,'dip-sfb':67,'khd-chn':110,'grs-tau':20,'lum-tau':25,'tau-krn':29}
log=[];acc=0
for e in E:
    k=e['a']+'-'+e['b']
    if 'o' in e['fl']: continue
    e['src']='est'
    k2=e['b']+'-'+e['a']
    if k in OVR or k2 in OVR: e['km']=OVR.get(k,OVR.get(k2));e['src']='checked';continue
    if k in KEEP or k2 in KEEP or any(f in e['fl'] for f in 'gux'): continue
    r=route(e['a'],e['b'],max(e['km']*4,80))
    if not r or r[0]<1: continue
    ratio=r[0]/e['km']
    if 0.55<=ratio<=1.85:
        old=e['km'];e['km']=max(1,round(r[0]));e['src']='osm';acc+=1
        if abs(old-e['km'])>=8: log.append(f"{N[e['a']][0]}–{N[e['b']][0]}: {old} → {e['km']} km")
    else: log.append(f"KEPT {N[e['a']][0]}–{N[e['b']][0]}: ours {e['km']}, OSM {r[0]} (ratio {ratio:.2f})")
json.dump(D,open('net3.json','w'),ensure_ascii=False)
print('OSM-measured:',acc,'checked:',sum(1 for e in E if e.get('src')=='checked'),'estimates:',sum(1 for e in E if e.get('src')=='est'))
print('\n'.join(log))
