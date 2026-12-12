"""Run locally with Python 3 and Node.js 24. No secrets go into the repository."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parent
os.chdir(root)
os.umask(0o077)
private=Path.home()/'.vitagdps-1p0'
private.mkdir(mode=0o700,exist_ok=True)
registry=private/'creators.json'
endpoint=private/'endpoint'
wrangler=['npx','--yes','wrangler@4.173.1']
os.environ['WRANGLER_SEND_METRICS']='false'
os.environ['WRANGLER_HIDE_BANNER']='true'

def run(*args,**kw):
    return subprocess.run(wrangler+list(args),check=True,text=True,**kw)

def save(path,data):
    temp=path.with_suffix('.tmp')
    temp.write_text(data,encoding='utf-8')
    temp.replace(path)

def main():
    cmd=sys.argv[1] if len(sys.argv)>1 else 'deploy'
    if cmd not in ('deploy','invite','revoke','rotate'):
        sys.exit('Use deploy, invite, revoke or rotate.')
    users=json.loads(registry.read_text()) if registry.exists() else {}
    if cmd=='deploy':
        if not os.getenv('CLOUDFLARE_API_TOKEN'):
            run('login')
        token=getpass.getpass('Fine-grained GitHub token for the level repo only: ').strip()
        if not token.startswith('github_pat_'):
            sys.exit('Expected a fine-grained GitHub token.')
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'secrets.json'
            f.write_text(json.dumps({'GH_TOKEN':token,'CREATORS':json.dumps(users)}))
            r=run('deploy','--secrets-file',str(f),stdout=subprocess.PIPE)
        print(r.stdout)
        match=re.search(r'https://vitagdps-1p0\.[A-Za-z0-9-]+\.workers\.dev',r.stdout)
        url=match.group(0) if match else input('Deployed HTTPS Worker origin: ').strip().rstrip('/')
        if not re.fullmatch(r'https://[A-Za-z0-9.-]+',url):
            sys.exit('Invalid Worker URL')
        save(endpoint,url)
        save(private/'cloud.txt',url+'\n')
        print('Read-only client file:',private/'cloud.txt')
        if users: return
        cmd='invite'
    if not endpoint.exists(): sys.exit('Run deploy first.')
    name=input('Creator name (1 to 23 letters, spaces or digits): ').strip()
    if not re.fullmatch(r'[A-Za-z0-9 ]{1,23}',name): sys.exit('Invalid creator name')
    matches=[h for h,n in users.items() if n.lower()==name.lower()]
    if matches and cmd=='invite': sys.exit('Name exists. Use rotate to replace the code.')
    if not matches and cmd!='invite': sys.exit('Unknown name')
    for h in matches:
        name=users.pop(h)
    path=private/name/'cloud.txt'
    if cmd!='revoke':
        code=secrets.token_hex(32)
        users[hashlib.sha256(code.encode()).hexdigest()]=name
        path.parent.mkdir(mode=0o700,exist_ok=True)
    data=json.dumps(users,separators=(',',':'))
    if len(data)>4800: sys.exit('Creator list full. Revoke an unused code first.')
    run('secret','put','CREATORS',input=data)
    save(registry,data)
    if cmd=='revoke':
        path.unlink(missing_ok=True)
        print('Creator revoked.')
    else:
        save(path,endpoint.read_text()+'\n'+code+'\n')
        print('Private creator file:',path)
        print('Copy this file to ux0:data/GD1/cloud.txt on that creator’s Vita.')

if __name__=='__main__':
    main()
