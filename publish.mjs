import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {inflateSync} from 'node:zlib';
import {pathToFileURL} from 'node:url';
const check=(x)=>{if(!x) throw Error("Invalid GD1 submission or catalog");};
const hash=s=>createHash("sha256").update(s).digest("hex");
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

const indexPath='levels/index.json';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const write=(p,v)=>fs.writeFileSync(p,JSON.stringify(v)+'\n');
// IDs fit the original Android client's nine-digit limit. UTC dates use
// YYMMDD followed by a three-digit daily sequence.
function nextId(index, day) {
  check(/^20[1-9][0-9]-[0-9]{2}-[0-9]{2}$/.test(day));
  const prefix=day.slice(2).replaceAll('-','');
  const used=new Set(index.flatMap(row=>[row.id,row.legacyId]));
  for(let n=1;n<=999;n++) {
    const id=prefix+String(n).padStart(3,'0');
    if(!used.has(id)) return id;
  }
  throw Error("No IDs left for "+day);
}
function render(index) {
  const lines=[], stats=[], totals=[];
  const ids=new Set();
  for (const m of index) {
    metadata(m);
    check(!ids.has(m.id));
    ids.add(m.id);
    if (m.hidden) {
      if (m.legacyId) fs.rmSync('levels/'+m.legacyId+'.gd1',{force:true});
      continue;
    }
    const level=read('levels/'+m.id+'.json');
    check(hash(JSON.stringify(level))===m.digest);
    for(const k of ['title','desc','author','song','length']) check(m[k]===level[k]);
    geometry(level.data);
    const author=m.displayAuthor ?? m.author;
    const description=m.displayDescription ?? m.desc;
    check(safe(author,23) && safe(description,127));
    const line=[m.id,m.title,author,description,m.song,m.length].join('|');
    lines.push(line);
    const votes=Object.values(m.votes || {});
    const likes=votes.filter(v=>v.like).length;
    const downloads=votes.filter(v=>v.download).length;
    const ratings=votes.map(v=>v.rating).filter(Boolean);
    const sum=ratings.reduce((a,b)=>a+b,0);
    const difficulty=m.difficulty || (ratings.length ? Math.round(sum/ratings.length) : 0);
    totals.push({id:m.id,title:m.title,downloads,likes});
    stats.push([line,difficulty,downloads,likes,ratings.length,sum].join('|'));
    fs.writeFileSync('levels/'+m.id+'.gd1',line+'|'+level.data+'\n');
    if (m.legacyId) {
      check(numeric(m.legacyId) && !index.some(row=>row.id===m.legacyId));
      fs.writeFileSync('levels/'+m.legacyId+'.gd1',m.legacyId+line.slice(m.id.length)+'|'+level.data+'\n');
    }
  }
  fs.writeFileSync('levels/stats.json',JSON.stringify(totals,null,2)+'\n');
  fs.writeFileSync('levels/browse.txt',stats.join('\n')+'\n');
  fs.writeFileSync('levels/catalog.txt',lines.join('\n')+'\n');
}

export function decode(body,author) {
  check(typeof body==='string' && body.length<65000);
  const match=/^GD1v1 ([A-Za-z0-9+/]+={0,2})$/.exec(body.trim());
  check(match);
  const plain=inflateSync(Buffer.from(match[1],'base64'),{maxOutputLength:98600});
  check(plain.every(c=>c>=32 && c<127));
  const fields=plain.toString('ascii').split('|');
  check(fields.length===5);
  const [title,desc,song,length,data]=fields;
  const level={title,author:author.slice(0,23),desc,song,length,data};
  const digest=hash(JSON.stringify(level));
  const m={title,author:level.author,desc,song,length,digest};
  metadata({...m,id:"10000"});
  geometry(data);
  return {m,level};
}

export function publish(issue) {
  check(!issue.pull_request && Number.isSafeInteger(issue.number) && issue.number>0);
  check(issue.user?.type==='User' && Number.isSafeInteger(issue.user.id) && issue.user.id>0);
  const {m,level}=decode(issue.body,issue.user.login);
  const index=read(indexPath);
  const existing=index.find(row=>row.digest===m.digest || row.issue===issue.number);
  if(existing) check(existing.digest===m.digest && !existing.hidden);
  else {
    const day=new Date().toISOString().slice(0,10);
    check(index.length<2000 && index.filter(r=>r.day===day && (r.userId==null ? r.author===m.author : r.userId===issue.user.id)).length<10);
    const uploadDate=new Date(issue.created_at).toISOString().slice(0,10);
    m.id=nextId(index,uploadDate);
    m.uploadDate=uploadDate;
    const path='levels/'+m.id+'.json';
    check(!fs.existsSync(path) && !fs.existsSync('levels/'+m.id+'.gd1'));
    write(path,level);
    index.unshift({...m,day,issue:issue.number,userId:issue.user.id});
  }
  render(index);
  write(indexPath,index);
  const id=existing?.id ?? m.id;
  fs.writeFileSync('level-id.txt',id);
  return id;
}
function recordActivity(event) {
  const {issue, sender}=event;
  check(event.action==='opened' && !issue.pull_request &&
    issue.user.type==='User' && sender.id===issue.user.id &&
    Number.isSafeInteger(sender.id) && sender.id>0);
  const match=/^VITA1 ([1-9][0-9]{4,8}) (download|like|rating [1-5])$/.exec(issue.body.trim());
  check(match);
  const [,id,activity]=match;
  const index=read(indexPath);
  const level=index.find(m=>(m.id===id || m.legacyId===id) && !m.hidden);
  check(level);
  level.votes ??= {};
  const user=String(sender.id);
  const vote=level.votes[user] ??= {};
  if (activity.startsWith('rating ')) vote.rating=Number(activity.at(-1));
  else vote[activity]=true;
  render(index);
  write(indexPath,index);
  fs.writeFileSync('level-id.txt',level.id);
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  if(process.argv[2]==='--rebuild') render(read(indexPath));
  else if(process.argv[2]==='--inspect') {
    const {m}=decode(fs.readFileSync(process.argv[3],'utf8'),'Preview');
    console.log(JSON.stringify(m,null,2));
  } else {
    const event=read(process.env.GITHUB_EVENT_PATH);
    if(event.repository.full_name==='OtterGamingGH/VitaGDPS-1p0-LEVELDATA' &&
       event.action==='opened' && event.issue.body?.startsWith('VITA1 ')) {
      recordActivity(event);
      process.exit(0);
    }
    const isOwner = (entry) => entry?.author_association === 'OWNER' &&
      entry?.user?.id === 315025075;
    const automatic = event.action === 'opened' &&
      event.issue?.user?.type === 'User' &&
      event.sender?.id === event.issue.user.id &&
      event.issue.body?.startsWith('GD1v1 ');
    const approved = event.action === 'created' && isOwner(event.comment) &&
      event.comment.body === '/publish';
    check(event.repository.full_name === 'OtterGamingGH/VitaGDPS-1p0-LEVELDATA' &&
      (automatic || approved));
    console.log('Published level',publish(event.issue));
  }
}
