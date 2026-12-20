"""Read-only, content-addressed cache. Only JSON and JPEGs can cross this boundary."""
import ctypes,hashlib,json,os,re,time,uuid,urllib.request,threading
from pathlib import Path
API='https://api.github.com/repos/guangxuezhang/alien-visual-studio/contents/library/'
root=Path(os.getenv('ALIEN_CACHE') or Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'GuangWorkbench'/'library'/'alien')
def sha(data):return hashlib.sha256(data).hexdigest()
def safe(h):
 if not re.fullmatch('[a-f0-9]{64}',h):raise ValueError('digest')
 return h
def put(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name(uuid.uuid4().hex+'.part')
 try:
  tmp.write_bytes(data);os.replace(tmp,p)
 finally:tmp.unlink(missing_ok=True)
def dp(raw,enc):
 class B(ctypes.Structure):_fields_=[('n',ctypes.c_ulong),('p',ctypes.c_void_p)]
 buf=ctypes.create_string_buffer(raw);a=B(len(raw),ctypes.addressof(buf));b=B()
 fn=ctypes.windll.crypt32.CryptProtectData if enc else ctypes.windll.crypt32.CryptUnprotectData
 if not fn(ctypes.byref(a),None,None,None,None,1,ctypes.byref(b)):raise OSError('credential')
 try:return ctypes.string_at(b.p,b.n)
 finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(b.p))
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args):return None
def remote(path,token=None):
 if token is None:token=dp((root/'reader.bin').read_bytes(),False).decode()
 req=urllib.request.Request(API+path,headers={'User-Agent':'GuangLibrary','Accept':'application/vnd.github.raw+json','Authorization':'Bearer '+token})
 with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as r:data=r.read(16*1024*1024+1)
 if len(data)>16*1024*1024:raise ValueError('size')
 return data
def index(base=None):
 p=(base or root)/'index.json'
 return json.loads(p.read_bytes()) if p.exists() else {'version':0,'cases':[]}
def obj(h,ext,base=None):return (base or root)/'objects'/(safe(h)+ext)
def getdata(h,ext,fetch,base=None):
 p=obj(h,ext,base)
 if p.exists():
  b=p.read_bytes()
  if sha(b)==h:return b
 b=fetch('objects/'+p.name)
 if sha(b)!=h:raise ValueError('checksum')
 put(p,b);return b
def sync(fetch=remote,base=None):
 base=base or root
 raw=fetch('index.json');d=json.loads(raw);ids=set()
 if not isinstance(d['version'],int) or d['version']<index()['version'] or not d['cases']:raise ValueError('version')
 for entry in d['cases']:
  c=json.loads(getdata(entry['hash'],'.json',fetch))
  if c['id']!=entry['id'] or c['id'] in ids or not c['shots'] or not c['stages']:raise ValueError('case')
  ids.add(c['id'])
  if not all(isinstance(c.get(k),str) for k in ['title','tags','guide','status','id','script']):raise ValueError('format')
  if not isinstance(c['sales'],int) or not all(isinstance(t.get('title'),str) and 1<=t['start']<=len(c['shots']) for t in c['stages']):raise ValueError('stages')
  if not all(len(x['fields'])>=n and all(isinstance(f,str) for f in [x['start'],x['end'],x['code'],*x['fields']]) for seq,n in [(c['shots'],9),(c['lines'],4)] for x in seq):raise ValueError('timeline')
  if entry['photos']!=[x['pic'] for x in c['shots'] if x.get('pic')]:raise ValueError('photos')
  for shot in c['shots']:
   if shot.get('pic'):safe(shot['pic'])
 put(root/'index.json',raw)
def case(row,base=None):return json.loads(obj(row['hash'],'.json',base).read_bytes())
def photo(h):
 return getdata(h,'.jpg',remote)
def register(app,data,origin):
 global root
 root=data/'library'/'alien'
 from fastapi import HTTPException,Depends,Response,Body
 from starlette.requests import Request
 from filelock import FileLock
 from fastapi import APIRouter
 def guard(request:Request):
  if request.headers.get('X-GW-Library')!='alien' or request.headers.get('origin',origin)!=origin:raise HTTPException(403)
 router=APIRouter(prefix='/short-drama-api/library/alien',dependencies=[Depends(guard)])
 key=root/'reader.bin';state={'busy':False,'failed':False,'checked':0}
 lock=threading.Lock()
 def run(token=None):
  if not lock.acquire(False):return False
  state['busy']=True
  try:
   root.mkdir(parents=True,exist_ok=True)
   with FileLock(str(root/'pull.lock'),timeout=25):
    if token:
     if not re.fullmatch('github_pat_[A-Za-z0-9_]+',token):raise ValueError()
     encrypted=dp(token.encode(),True)
     sync(lambda path:remote(path,token));put(key,encrypted)
    elif key.exists():sync()
    else:return False
    put(root/'checked',str(int(time.time())).encode())
   state.update(failed=False,checked=int(time.time()));return True
  except Exception:state['failed']=True;return False
  finally:state['busy']=False;lock.release()
 def loop():
  while True:
   if key.exists():run()
   time.sleep(1800)
 threading.Thread(target=loop,daemon=True).start()
 @router.get('')
 def status():
  return {**index(),**state,'configured':key.exists(),'checked':state['checked'] or (int((root/'checked').read_text()) if (root/'checked').exists() else 0)}
 @router.post('/refresh')
 def refresh(body:dict=Body(...)):
  if not run(body.get('token')):raise HTTPException(409,'sync_failed')
  return status()
 @router.post('/disconnect')
 def disconnect():
  with lock:key.unlink(missing_ok=True)
  return status()
 @router.get('/case/{h}')
 def detail(h:str):
  for row in index()['cases']:
   if row['hash']==h:return case(row)
  raise HTTPException(404)
 @router.get('/photo/{h}')
 def image(h:str):
  if not any(h in row.get('photos',[]) for row in index()['cases']):raise HTTPException(404)
  try:return Response(photo(h),media_type='image/jpeg',headers={'Cache-Control':'private, max-age=86400'})
  except Exception:raise HTTPException(503)
 app.include_router(router)
