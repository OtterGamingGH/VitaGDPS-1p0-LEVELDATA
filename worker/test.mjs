import assert from 'node:assert/strict';
import { createHash, randomBytes } from 'node:crypto';
import worker from './worker.mjs';
const code=randomBytes(32).toString('hex');
const digest=createHash('sha256').update(code).digest('hex');
const ok={limit:async()=>({success:true})};
const env={GH_TOKEN:'mock-token',CREATORS:JSON.stringify({[digest]:'Tester'}),READS:ok,WRITES:ok};
const files={'levels/index.json':'[]'};
let pending, commits=0, conflict=false;
globalThis.fetch=async (url,options)=>{
  const {pathname}=new URL(url);
  const base='/repos/OtterGamingGH/VitaGDPS-1p0-LEVELDATA';
  assert(pathname.startsWith(base+'/'));
  const route=pathname.slice(base.length);
  const obj=options.body && JSON.parse(options.body);
  if (route==='/commits/main') return Response.json({sha:'abc',commit:{tree:{sha:'def'}}});
  if (route.startsWith('/contents/')) {
    const data=files[route.slice(10)];
    return Response.json({encoding:'base64',size:data.length,content:Buffer.from(data).toString('base64')});
  }
  if (route==='/git/trees') {
    assert.equal(obj.base_tree,'def');
    assert.equal(obj.tree.length,2);
    pending={};
    for (const f of obj.tree) {
      assert.match(f.path,/^levels\/(index|[0-9]+)\.json$/);
      pending[f.path]=f.content;
    }
    return Response.json({sha:'tree'});
  }
  if (route==='/git/commits') {
    assert.deepEqual(obj.parents,['abc']);
    return Response.json({sha:'new'});
  }
  assert.equal(route,'/git/refs/heads/main');
  assert.deepEqual(obj,{sha:'new',force:false});
  if (conflict) return new Response(null,{status:422});
  Object.assign(files,pending);
  commits++;
  return Response.json({});
};
const call=(path,body,token=code,settings=env)=>worker.fetch(
  new Request('https://example.test/'+path,{method:'POST',body,headers:{Authorization:'Bearer '+token}}),settings);
const data='kS1,40,kS2,125,kS3,255,kS4,0,kS5,102,kS6,255,kA1,0;1,1,2,405,3,105;';
const post='Sky Run|Demo|0|0|'+data;
assert.equal((await call('upload',post,'bad')).status,403);
assert.equal((await call('upload',post,code,{...env,WRITES:{limit:async()=>({success:false})}})).status,429);
assert.equal((await call('upload','x'.repeat(100000))).status,413);
assert.equal((await call('upload',post.replace('Demo','a:b'))).status,400);
assert.equal((await call('upload',post.replace('405','NaN'))).status,400);
assert.equal((await call('delete','1')).status,404);
assert.equal((await call('download','../secret')).status,400);
assert.equal(commits,0);
const id=await (await call('upload',post)).text();
assert.match(id,/^\d{5,8}$/);
assert.equal(await (await call('upload',post)).text(),id);
assert.equal(commits,1);
assert.equal(await (await call('search','0|sky','')).text(),'1\n'+id+'|Sky Run|Tester|Demo|0|0');
assert.equal(await (await call('download',id,'')).text(),id+'|Sky Run|Tester|Demo|0|0|'+data);
assert.equal(await (await call('search','0|not found')).text(),'-1');
conflict=true;
assert.equal((await call('upload','Other'+post)).status,409);
conflict=false;
assert.equal(commits,1);
assert(!JSON.stringify(files).includes(code));
console.log('PASS auth, rate limits, sizes, syntax, fixed paths, deduplication, search, download and conflict protection');
if (process.env.LOCAL_TLS_TEST) {
  const {createServer}=await import('node:https');
  const {readFileSync,writeFileSync}=await import('node:fs');
  const server=createServer({key:readFileSync('key.pem'),cert:readFileSync('ca.pem')},async (req,res)=>{
    const chunks=[];
    for await(const chunk of req) chunks.push(chunk);
    const r=await call(req.url.slice(1),Buffer.concat(chunks).toString(),req.headers.authorization?.slice(7)||'');
    console.log(req.url,r.status);
    res.writeHead(r.status);res.end(await r.text());
  });
  server.listen(18443,'127.0.0.1',()=>writeFileSync('cloud.txt','https://127.0.0.1:18443\n'+code+'\n',{mode:0o600}));
}
