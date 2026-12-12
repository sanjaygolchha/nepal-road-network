const fs=require('fs');const D=JSON.parse(fs.readFileSync('net3.json'));const N=D.N,E=D.E.filter(e=>!e.fl.includes('o'));
function sp(a,b,car=true){const d={},Q=new Set(Object.keys(N));for(const k of Q)d[k]=1e9;d[a]=0;
 while(Q.size){let u=null;for(const k of Q)if(u===null||d[k]<d[u])u=k;if(d[u]>=1e9)break;Q.delete(u);if(u===b)break;
  for(const e of E){if(/[gux]/.test(e.fl)||(car&&e.fl.includes('s')))continue;const v=e.a===u?e.b:e.b===u?e.a:null;if(!v||!Q.has(v))continue;if(d[u]+e.km<d[v])d[v]=d[u]+e.km;}}return d[b];}
for(const [a,b,ref] of [['ktm','pok','~200'],['ktm','brg','~135-150'],['ktm','brt','~380-400 via BP'],['ktm','kak','~450-470'],['ktm','nep','~520'],['ktm','mnr','~690'],['btw','pok','~157'],['nar','btw','~115'],['ktm','jan','~225 via BP'],['sur','jum','~232'],['ktm','dhg','~650']])
 console.log(`${N[a][0]}–${N[b][0]}: ${sp(a,b)} km (reference ${ref})`);
