import pickle
adj=pickle.load(open('graph.pkl','rb'))
comp={};cid=0;sizes={}
for s in adj:
    if s in comp: continue
    cid+=1;st=[s];comp[s]=cid;n=0
    while st:
        u=st.pop();n+=1
        for v,_ in adj[u]:
            if v not in comp: comp[v]=cid;st.append(v)
    sizes[cid]=n
big=sorted(sizes,key=sizes.get,reverse=True)[:3];print('largest components',[sizes[b] for b in big])
pickle.dump((comp,big[0]),open('comp.pkl','wb'))
