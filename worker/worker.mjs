const api = 'https://api.github.com/repos/OtterGamingGH/VitaGDPS-1p0-LEVELDATA';
const enc = new TextEncoder();
const hash = async s => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(s))),
  b=>b.toString(16).padStart(2,'0')).join('');
const text = (s,status=200) => new Response(String(s),{status,headers:{
  'Content-Type':'text/plain; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'
}});
const check = (v,status=400) => { if (!v) throw status; };
const numeric = s => /^[1-9][0-9]{4,8}$/.test(s);
const safe = (s,n) => typeof s==='string' && s.length<=n && /^[ -~]+$/.test(s) && !/[#:|~&<>]/.test(s);
function metadata(m) {
  check(numeric(m.id) && safe(m.title,31) && safe(m.author,23) && safe(m.desc,127)
    && /^[0-6]$/.test(m.song) && /^[0-4]$/.test(m.length));
}
export function geometry(s) {
  check(s && s.length<=98304 && s.endsWith(';') && /^[0-9kAS,;.\-]+$/.test(s));
  const rows=s.slice(0,-1).split(';');
  check(rows.length>=2 && rows.length<=5001);
  for (let i=0;i<rows.length;i++) {
    const a=rows[i].split(',');
    check(a.length<=20 && !(a.length%2));
    let mask=0;
    for (let j=0;j<a.length;j+=2) {
      const key=a[j], value=a[j+1];
      check(i ? /^([1-9]|10)$/.test(key) : /^k(S[1-6]|A1)$/.test(key));
      const k=i ? +key : key==='kA1'?7:+key[2];
      check(!(mask & (1<<k)));
      mask|=1<<k;
      check(value.length<=12 && /^-?\d+(\.\d+)?$/.test(value));
      const v=+value;
      check(Math.abs(v)<=100000);
      if (!i) check(Number.isInteger(v) && v>=0 && v<=(k===7?6:255));
      if (i && k===1) check(Number.isInteger(v) && v>=1 && v<=41);
      if (i && k===2) check(v>=0 && v<=60000);
      if (i && k===3) check(v>=-1024 && v<=5000);
    }
    check(i ? (mask&14)===14 : mask===254);
  }
}

async function body(req,limit) {
  check(req.body && +req.headers.get('content-length')<=limit,413);
  const bytes=new Uint8Array(limit);
  let count=0;
  for await (const chunk of req.body) {
    check(count+chunk.length<=limit,413);
    bytes.set(chunk,count);
    count+=chunk.length;
  }
  return new TextDecoder().decode(bytes.subarray(0,count));
}

async function github(env,path,method='GET',obj) {
  const r=await fetch(api+path,{method,redirect:'error',headers:{
    Authorization:'Bearer '+env.GH_TOKEN,'User-Agent':'VitaGDPS-1p0',
    Accept:'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',
    'Content-Type':'application/json'
  },body:obj && JSON.stringify(obj)});
  check(r.ok,[409,422].includes(r.status)?409:502);
  return r.json();
}
async function read(env,name,ref='main') {
  const file=await github(env,'/contents/levels/'+name+'.json?ref='+ref);
  check(file.encoding==='base64' && file.size<950000,502);
  return JSON.parse(atob(file.content.replace(/\s/g,'')));
}
async function publish(env,author,payload) {
  const fields=payload.split('|');
  check(fields.length===5);
  const [title,desc,song,length,data]=fields;
  const level={title,author,desc,song,length,data};
  const digest=await hash(JSON.stringify(level));
  const id=String(10000+parseInt(digest.slice(0,12),16)%99990000);
  const m={id,title,author,desc,song,length,digest};
  metadata(m);
  geometry(data);
  const head=await github(env,'/commits/main');
  const index=await read(env,'index',head.sha);
  const existing=index.find(row=>row.id===id);
  if (existing) {
    check(existing.digest===digest && !existing.hidden,409);
    return id;
  }
  const day=new Date().toISOString().slice(0,10);
  const today=index.filter(r=>r.day===day);
  check(index.length<2000 && today.length<100 && today.filter(r=>r.author===author).length<10,429);
  index.unshift({...m,day});
  const files=[[id,level],['index',index]].map(([name,value])=>({
    path:'levels/'+name+'.json',type:'blob',mode:'100644',content:JSON.stringify(value)+'\n'
  }));
  const tree=await github(env,'/git/trees','POST',{base_tree:head.commit.tree.sha,tree:files});
  const commit=await github(env,'/git/commits','POST',{
    message:'Publish GD 1.0 level '+id,tree:tree.sha,parents:[head.sha]
  });
  // A concurrent edit makes this fail. Never force the branch or merge stale state.
  await github(env,'/git/refs/heads/main','PATCH',{sha:commit.sha,force:false});
  return id;
}
function line(m) {
  metadata(m);
  return [m.id,m.title,m.author,m.desc,m.song,m.length].join('|');
}
let cached;
async function catalog(env) {
  if (!cached || cached.until<Date.now()) {
    const list=await read(env,'index');
    cached={list:list.filter(m=>!m.hidden),until:Date.now()+20000};
  }
  return cached.list;
}
export default {
  async fetch(req,env) {
    try {
      const path=new URL(req.url).pathname;
      if (path==='/health' && req.method==='GET') return text(env.GH_TOKEN?'ready':'setup required',env.GH_TOKEN?200:503);
      check(['/upload','/download','/search'].includes(path),404);
      check(req.method==='POST',405);
      check(env.GH_TOKEN,503);
      const ip=req.headers.get('CF-Connecting-IP') || 'local';
      const limiter=path==='/upload'?env.WRITES:env.READS;
      check((await limiter.limit({key:ip})).success,429);
      if (path==='/upload') {
        const match=/^Bearer ([a-f0-9]{64})$/.exec(req.headers.get('Authorization')||'');
        check(match && env.CREATORS,403);
        const key=await hash(match[1]);
        const author=JSON.parse(env.CREATORS)[key];
        check(safe(author,23),403);
        check((await env.WRITES.limit({key})).success,429);
        const id=await publish(env,author,await body(req,98600));
        cached=null;
        return text(id);
      }
      const input=await body(req,160);
      if (path==='/search') {
        const match=/^(\d{1,3})\|([^|\r\n]{0,127})$/.exec(input);
        check(match);
        const q=match[2].trim().toLowerCase(), start=+match[1]*10;
        const hits=(await catalog(env)).filter(m=>m.id===q || m.title.toLowerCase().includes(q));
        if (start>=hits.length) return text('-1');
        return text([hits.length,...hits.slice(start,start+10).map(line)].join('\n'));
      }
      check(numeric(input));
      const m=(await catalog(env)).find(m=>m.id===input);
      check(m,404);
      const level=await read(env,input);
      check(await hash(JSON.stringify(level))===m.digest,502);
      geometry(level.data);
      return text(line(m)+'|'+level.data);
    } catch (e) {
      return text('-1',typeof e==='number'?e:502);
    }
  }
};
