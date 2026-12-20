import argparse,json,sys
from pathlib import Path
import alien_cache as lib
p=argparse.ArgumentParser()
p.add_argument('terms',nargs='*')
p.add_argument('--sync',action='store_true')
p.add_argument('--case')
p.add_argument('--shot')
p.add_argument('--script',action='store_true')
args=p.parse_args()
bundle=Path(__file__).resolve().parents[1]/'library'
if args.sync and (lib.root/'reader.bin').exists():
 try:lib.sync()
 except Exception:print('未更新，使用本地缓存',file=sys.stderr)
base=lib.root if lib.index()['version']>=lib.index(bundle)['version'] else bundle
idx=lib.index(base)
print('library',idx['version'],base,file=sys.stderr)
for r in idx['cases']:
 if args.case and args.case!=r['id']:continue
 c=lib.case(r,base)
 if args.script:print(c['script']);continue
 if args.shot:
  for m in c['shots']:
   if m['code']==args.shot:
    print(json.dumps(m,ensure_ascii=False))
    if m.get('pic'):
     path=lib.obj(m['pic'],'.jpg',base)
     if not path.exists():lib.photo(m['pic']);path=lib.obj(m['pic'],'.jpg')
     print(path)
  continue
 hits=[m['code'] for m in c['shots']+c['lines'] if any(t.lower() in str(m).lower() for t in args.terms)]
 if not args.terms or hits or any(t.lower() in str([c[k] for k in ['id','tags','guide','title','stages']]).lower() for t in args.terms):
  print(json.dumps({**{k:c[k] for k in ['id','title','tags','status','guide','stages','sales']},'hits':hits[:30]},ensure_ascii=False))

