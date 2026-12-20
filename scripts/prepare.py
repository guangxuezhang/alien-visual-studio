import sys,json,re,subprocess
from pathlib import Path
from alien_cache import put,sha,obj,index
def encode(d):return json.dumps(d,ensure_ascii=False,sort_keys=True).encode()
def prepare(src,meta,images,out):
 subprocess.run(['node',str(Path(__file__).with_name('validate-v4.mjs')),str(src)],check=True)
 d={k:meta[k] for k in 'id title tags guide status sales stages'.split()}
 assert re.fullmatch('(REF|OWN)-[0-9]{3,}',d['id'])
 d.update(script=src.read_text('utf-8-sig'),shots=[],lines=[])
 pics=[]
 for l in d['script'].splitlines():
  if not l.startswith(('【视觉','【台词')):continue
  a,*f=l.split('｜');name,t=a.split('】');code=name.split()[-1];start,end=t.split('-')
  rec=dict(code=code,start=start,end=end,fields=f)
  if code.startswith('M'):
   path=images/(code+'.jpg')
   if path.exists() or d['id'].startswith('REF'):
    b=path.read_bytes()
    assert b.startswith(b'\xff\xd8') and b.endswith(b'\xff\xd9') and len(b)<2000000
    rec['pic']=sha(b);pics.append(sha(b));put(obj(sha(b),'.jpg',out),b)
   d['shots'].append(rec)
  else:d['lines'].append(rec)
 assert 1<=d['sales']<=len(d['shots']) and d['stages'] and all(1<=x['start']<=len(d['shots']) for x in d['stages'])
 b=encode(d);h=sha(b);put(obj(h,'.json',out),b)
 idx=index(out)
 row={k:d[k] for k in ['id','title','tags','status','guide']}
 row.update(hash=h,photos=pics,count=len(d['shots']))
 if row in idx['cases']:return
 if any(x['id']==row['id'] or json.loads(obj(x['hash'],'.json',out).read_bytes())['script']==d['script'] for x in idx['cases']):raise ValueError('duplicate')
 idx['cases'].append(row);idx['version']+=1
 put(out/'index.json',encode(idx))
if __name__=='__main__':
 src,meta,images,out=map(Path,sys.argv[1:]);prepare(src,json.loads(meta.read_text('utf-8-sig')),images,out)
