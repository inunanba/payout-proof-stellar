import hashlib,json,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
HOST='https://horizon-testnet.stellar.org'
L=6271699
MAX=time.monotonic()+108
def get(path,args=None):
 assert path.startswith(f'/ledgers/{L}') and time.monotonic()<MAX
 with urlopen(HOST+path+('?' + urlencode(args) if args else ''),timeout=12) as r:
  assert r.geturl().startswith(HOST+'/') and r.status==200
  raw=r.read(900000)
  return json.loads(raw),hashlib.sha256(raw).hexdigest()
def pages(kind, direction, size):
 cursor=None; ids=[]; tx=[]; meta=[]; types={}
 for _ in range(20):
  args={'order':direction,'limit':size,'include_failed':'true'}
  if cursor:args['cursor']=cursor
  j,h=get(f'/ledgers/{L}/{kind}',args); items=j['_embedded']['records']
  meta.append({'cursor':cursor,'count':len(items),'digest':h})
  if not items:return {'ids':ids,'tx':tx,'pages':meta,'types':types}
  for x in items:
   token=x['paging_token']; n=int(token)
   assert not ids or (n>int(ids[-1]) if direction=='asc' else n<int(ids[-1]))
   ids.append(token)
   tx.append(x.get('transaction_hash',x.get('hash')))
   ok=x.get('transaction_successful',x.get('successful'))
   key=str(ok); types[key]=types.get(key,0)+1
   assert x.get('ledger',L)==L
  cursor=ids[-1]
 raise RuntimeError('page cap before empty tail')
before,_=get(f'/ledgers/{L}')
with ThreadPoolExecutor(max_workers=3) as pool:
 aa=[pool.submit(pages,*args) for args in [('operations','asc',2),('operations','desc',7),('transactions','asc',11)]]
 a,b,t=[x.result() for x in aa]
after,_=get(f'/ledgers/{L}')
same=(before['hash']==after['hash'] and before['sequence']==after['sequence']==L)
expected=(a['types'].get('True',0)==before['operation_count'] and len(a['ids'])==before['tx_set_operation_count'])
parents=set(a['tx']).issubset(t['tx'])
tx_count=(t['types'].get('True',0)==before['successful_transaction_count'] and t['types'].get('False',0)==before['failed_transaction_count'])
comparable=set(a['ids'])==set(b['ids'])
known='26936742095384577' in a['ids']
all_ok=all([same,expected,parents,tx_count,comparable,known])
saved={'ledger':L,'hash':before['hash'],'counts':{k:before[k] for k in ('operation_count','tx_set_operation_count','successful_transaction_count','failed_transaction_count')},'operations_asc':len(a['ids']),'operations_desc':len(b['ids']),'transactions':len(t['ids']),'asc_pages':a['pages'],'desc_pages':b['pages'],'transaction_pages':t['pages'],'checks':dict(same_hash=same,operation_totals=expected,parents_in_scope=parents,tx_totals=tx_count,both_id_sets_match=comparable,known_operation=known),'known_removed_copy_detected':set(a['ids'])-{'26936742095384577'}!=set(b['ids']),'status':'COMPLETE_FOR_THIS_LEDGER' if all_ok else 'UNVERIFIED'}
Path('RESULT.json').write_text(json.dumps(saved,indent=2)+'\n')
print(json.dumps({k:v for k,v in saved.items() if not k.endswith('pages')},indent=2))
