import concurrent.futures,hashlib,json,os,pathlib,re,subprocess,urllib.request,urllib.parse
repo='Synlife/Dota66Launcher-Releases';release_id=470114778;tag='electron-v0.1.2-preview.1'
items=json.loads(os.environ.pop('DOTA66_RELEASE_SOURCE_FILES'))
assert len(items)==18 and len({a['name'] for a in items})==18
for a in items:
 assert re.fullmatch(r'DOTA66-0\.1\.2-[A-Za-z0-9._-]+',a['name']) and re.fullmatch(r'sha256:[a-f0-9]{64}',a['digest'])
 url=urllib.parse.urlparse(a['url']);assert url.scheme=='https' and url.hostname in ['release-assets.githubusercontent.com','objects.githubusercontent.com']
def api(endpoint):return json.loads(subprocess.check_output(['gh','api',endpoint],text=True))
r=api(f'repos/{repo}/releases/{release_id}');assert r['draft'] and r['prerelease'] and r['tag_name']==tag
expected={a['name']:a for a in items};existing={a['name']:a for a in r['assets']};assert set(existing)<=set(expected)
for name,a in list(existing.items()):
 e=expected[name]
 if a['state']=='uploaded':assert a['size']==e['size'] and a['digest']==e['digest'],name
 else:
  assert a['state']=='starter' and a['size']==0,name
  subprocess.run(['gh','api','--method','DELETE',f"repos/{repo}/releases/assets/{a['id']}"],check=True);del existing[name]
directory=pathlib.Path(os.environ['RUNNER_TEMP'])/'verified-release-assets';directory.mkdir()
def transfer(a):
 name=a['name']
 if name in existing:return {'name':name,'alreadyVerified':True}
 file=directory/name;h=hashlib.sha256();size=0
 try:
  with urllib.request.urlopen(a['url'],timeout=90) as response,file.open('wb') as output:
   while chunk:=response.read(1024*1024):output.write(chunk);h.update(chunk);size+=len(chunk)
  assert size==a['size'] and 'sha256:'+h.hexdigest()==a['digest'],name
  subprocess.run(['gh','release','upload',tag,'--repo',repo,str(file)],check=True,timeout=300)
  return {'name':name,'uploadedVerified':True}
 except Exception as error:
  print(json.dumps({'failedFile':name,'errorType':type(error).__name__,'httpStatus':getattr(error,'code',None)}),flush=True)
  raise RuntimeError('Asset transfer failed; see sanitized status above') from None
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for result in pool.map(transfer,items):print(json.dumps(result),flush=True)
r=api(f'repos/{repo}/releases/{release_id}');assert r['draft'] and r['prerelease'] and len(r['assets'])==18
for a in r['assets']:assert a['state']=='uploaded' and a['size']==expected[a['name']]['size'] and a['digest']==expected[a['name']]['digest']
proof={'passed':True,'releaseId':release_id,'tag':tag,'draft':True,'prerelease':True,'assets':[{k:a[k] for k in ['name','size','digest']} for a in r['assets']]}
pathlib.Path('promotion-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps({'draftVerified':True,'files':18}),flush=True)
