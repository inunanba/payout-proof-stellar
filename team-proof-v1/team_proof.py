"""Read-only judge adapter for the three-line Full Orbit testnet demonstration."""
import csv
import hashlib
import io
import json
import re
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib import error, parse, request

BASE = Path(__file__).resolve().parent
ORIGIN = 'https://horizon-testnet.stellar.org'
NETWORK = 'Test SDF Network ; September 2015'
CSV_PIN = 'ac06ed19f6267fdc68a121a64c9d9201b71b0bc384f0beb034f07c3269a5c670'
JOURNAL_PIN = '43e66ca28a3b5c000b230c507a3257cbfd2e05330f72b7f5ea8e2b2f8d57dac9'
HEX = re.compile(r'[0-9a-f]{64}')
ACCOUNT = re.compile(r'G[A-Z2-7]{55}')
AMOUNT = re.compile(r'(?:0|[1-9][0-9]{0,11})\.[0-9]{7}')
UINT = re.compile(r'[1-9][0-9]{0,19}')
FIELDS = ['line_id', 'source', 'destination', 'asset', 'amount', 'memo_type', 'memo']


class Unverified(Exception):
    """Cannot establish the quality, coverage or identity of the read."""


class ExceptionFound(Exception):
    """An evidenced discrepancy; never an instruction to send value."""


def need(ok, message):
    if not ok:
        raise Unverified(message)


def same(ok, message):
    if not ok:
        raise ExceptionFound(message)


def read_inputs(csv_bytes, journal_bytes):
    same(hashlib.sha256(csv_bytes).hexdigest() == CSV_PIN,
         'manifest bytes differ from the independently retained as-executed version')
    need(hashlib.sha256(journal_bytes).hexdigest() == JOURNAL_PIN, 'unexpected journal bytes')
    reader = csv.DictReader(io.StringIO(csv_bytes.decode('ascii'), newline=''))
    need(reader.fieldnames == FIELDS, 'unexpected manifest columns')
    rows, journal = list(reader), json.loads(journal_bytes)
    check_inputs(rows, journal)
    return rows, journal


def check_inputs(rows, j):
    need(j['network'] == NETWORK and bool(ACCOUNT.fullmatch(j['source'])), 'network/source')
    lo, a, b = (j[k][0] for k in ('lower', 'A', 'B'))
    need(lo < a < b <= lo + 10, 'invalid bounds')
    need(all(HEX.fullmatch(j[k][1]) for k in ('lower','A','B')), 'unusable boundary hashes')
    need(len(rows) == len(j['lines']) == 3, 'three-line fixture required')
    ids = [r['line_id'] for r in rows]
    same(len(set(ids)) == len(ids) and set(ids) == {l['line'] for l in j['lines']}, 'line IDs are not one-to-one')
    for r in rows:
        need(None not in r and r['source'] == j['source'] and ACCOUNT.fullmatch(r['destination']) and
             r['asset'] == 'XLM' and AMOUNT.fullmatch(r['amount']) and
             r['memo_type'] in ('none','id','text') and isinstance(r['memo'],str), 'unsupported manifest row')
        need((r['memo_type'] != 'none' or r['memo'] == '') and
             (r['memo_type'] != 'id' or re.fullmatch(r'0|[1-9][0-9]{0,19}',r['memo'])), 'invalid memo')
    for l in j['lines']:
        need(HEX.fullmatch(l['hash']) and UINT.fullmatch(l['op']) and lo < l['ledger'] <= b
             and HEX.fullmatch(l['ledger_hash']), 'bad journal reference')
    same(len({l['op'] for l in j['lines']}) == len(rows), 'same operation assigned more than once')


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Unverified('redirect declined; only fixed testnet origin is allowed')


class Horizon:
    def __init__(self):
        self.until = time.monotonic() + 180

    def __call__(self, path):
        # Never accept pagination links, arbitrary addresses, upload data or credentials.
        need(re.fullmatch(r'/(?:|ledgers/[1-9][0-9]*(?:/operations\?[a-z0-9_=&]+)?|transactions/[a-f0-9]{64})', path),
             'path is not an approved read')
        for attempt in range(2):
            remain = self.until - time.monotonic()
            need(remain > 0, 'time budget exhausted')
            try:
                req = request.Request(ORIGIN+path, method='GET', headers={
                    'User-Agent':'PayoutProof-ReadOnly/1.0', 'Accept':'application/json'})
                with request.build_opener(NoRedirect()).open(req, timeout=min(18,remain)) as resp:
                    need(resp.geturl() == ORIGIN+path and resp.status == 200,'incorrect response')
                    raw = resp.read(1_500_001)
                need(len(raw) <= 1_500_000, 'response exceeds byte budget')
                value = json.loads(raw)
                need(isinstance(value,dict), 'malformed JSON resource')
                return value
            except error.HTTPError as exc:
                raise Unverified(f'HTTP {exc.code} reading {path.split("?")[0]}') from exc
            except (OSError, TimeoutError) as exc:
                if attempt:
                    raise Unverified(f'transport failure reading {path.split("?")[0]}: {exc}') from exc
        raise Unverified('unreachable')


def walk(get, n, direction):
    sign = 1 if direction == 'asc' else -1
    cursor, result, sizes = None, [], []
    for _ in range(10):
        args = {'include_failed':'true','order':direction,'limit':'100'}
        if cursor is not None:
            args['cursor'] = str(cursor)
        page = get(f'/ledgers/{n}/operations?' + parse.urlencode(args))
        records = page['_embedded']['records']
        need(isinstance(records,list) and len(records) <= 100,'malformed operations page')
        sizes.append(len(records))
        if not records:
            return result, sizes
        for op in records:
            token = op['id']
            need(isinstance(token,str) and UINT.fullmatch(token) and op['paging_token'] == token,
                 'missing operation ID/cursor')
            num = int(token)
            need(num >> 32 == n and (cursor is None or (num-cursor)*sign > 0),
                 'wrong ledger, repeated or non-monotonic cursor')
            cursor = num
            result.append(op)
    raise Unverified('page limit; nonempty tail')


def selected(op):
    # Exclude hosted links (order/cursor metadata can legitimately differ).
    return {k:v for k,v in op.items() if k != '_links'}


def census(get, n):
    head = get(f'/ledgers/{n}')
    need(head['sequence'] == n and HEX.fullmatch(head['hash']) and HEX.fullmatch(head['prev_hash']),
         'unusable ledger header')
    asc, sa = walk(get,n,'asc')
    desc, sd = walk(get,n,'desc')
    need([selected(x) for x in asc] == [selected(x) for x in reversed(desc)],'directions disagree')
    parents = {}
    for op in asc:
        h, ok = op['transaction_hash'], op['transaction_successful']
        need(isinstance(h,str) and HEX.fullmatch(h) and type(ok) is bool, 'malformed operation parent/success')
        need(h not in parents or parents[h] is ok,'contradictory parent success')
        parents[h] = ok
    for k in ('tx_set_operation_count','operation_count','successful_transaction_count','failed_transaction_count'):
        need(type(head[k]) is int and head[k] >= 0,'missing ledger total')
    need(len(asc) == head['tx_set_operation_count'] and
         sum(op['transaction_successful'] for op in asc) == head['operation_count'] and
         sum(parents.values()) == head['successful_transaction_count'] and
         sum(not v for v in parents.values()) == head['failed_transaction_count'],
         'ledger operation/transaction totals disagree; read incomplete')
    return head, asc, sa, sd


def collect(get, journal):
    lo, b = journal['lower'][0], journal['B'][0]
    need(get('/')['network_passphrase'] == NETWORK, 'wrong network passphrase')
    lower = get(f'/ledgers/{lo}')
    need(lower['sequence'] == lo and lower['hash'] == journal['lower'][1], 'wrong lower bound')
    with ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(lambda n:census(get,n), range(lo+1,b+1)))
    previous, all_ops, coverage = journal['lower'][1], [], {}
    heads = {}
    for head, ops, sa, sd in parts:
        n = head['sequence']
        need(head['prev_hash'] == previous,'broken contiguous ledger chain')
        heads[n] = head['hash']; previous = head['hash']
        coverage[n] = {'operations':len(ops), 'asc_pages':sa, 'desc_pages':sd}
        for op in ops:
            # Any operation initiated by distributor (not just payments) is retained.
            # Horizon uses G... base accounts for source_account; muxed paths are not supported.
            if op['source_account'] == journal['source'] or op.get('from') == journal['source']:
                all_ops.append(op)
    for label in ('A','B'):
        n,h = journal[label]; need(heads[n] == h,'wrong checkpoint '+label)
    for l in journal['lines']:
        need(heads[l['ledger']] == l['ledger_hash'],'payment ledger differs from retained header')
    hashes = list(dict.fromkeys(o['transaction_hash'] for o in all_ops))
    need(len(hashes) <= 32, 'too many account parents for this demonstration')
    with ThreadPoolExecutor(max_workers=3) as pool:
        txs = dict(zip(hashes, pool.map(lambda h:get('/transactions/'+h), hashes)))
    for n in (lo, journal['A'][0], b):
        again = get(f'/ledgers/{n}')
        need(again['sequence'] == n and again['hash'] == (journal['lower'][1] if n==lo else heads[n]),
             'ledger changed while reading')
    return all_ops, txs, coverage


def evaluate(rows, j, ops, parents, cutoff):
    # Only call this on a certified complete source census (or labeled adversarial tests).
    need(cutoff in (j['A'][0],j['B'][0]), 'unsupported checkpoint')
    by_id = {op['id']:op for op in ops if (int(op['id']) >> 32) <= cutoff}
    need(len(by_id) == sum((int(op['id']) >> 32) <= cutoff for op in ops),'duplicate operation observations')
    refs = {l['line']:l for l in j['lines']}
    expected_ids = set()
    result = []
    for r in rows:
        l = refs[r['line_id']]
        if l['ledger'] > cutoff:
            need(l['op'] not in by_id, 'future ref is present before its ledger')
            result.append((r['line_id'],'NOT YET OBSERVED'));continue
        expected_ids.add(l['op'])
        op = by_id.get(l['op'])
        if op is None:
            raise ExceptionFound(f"{l['line']}: reference absent from this complete sender window")
        need(int(op['id'])>>32 == l['ledger'],'journal ledger does not match operation ID')
        same(op['transaction_hash'] == l['hash'], l['line']+': wrong transaction reference')
        tx = parents[l['hash']]
        need(tx['id'] == tx['hash'] == l['hash'] and tx['ledger'] == l['ledger'] and
             tx['successful'] is op['transaction_successful'] and type(tx['successful']) is bool,
             'missing or contradictory parent/header')
        need(type(tx['operation_count']) is int and tx['operation_count']>=1 and
             isinstance(tx['source_account'],str) and ACCOUNT.fullmatch(tx['source_account']) and
             isinstance(op['source_account'],str) and ACCOUNT.fullmatch(op['source_account']) and
             isinstance(op['type'],str), 'malformed transaction/operation fields')
        if op['type']=='payment':
            need(isinstance(op['asset_type'],str) and isinstance(op['from'],str) and isinstance(op['to'],str)
                 and isinstance(op['amount'],str) and AMOUNT.fullmatch(op['amount']),
                 'malformed payment; cannot verify')
        same(tx['successful'],l['line']+': transaction failed; investigate, do not resend')
        same(tx['operation_count'] == 1 and tx['source_account'] == r['source'] and
             op['type']=='payment' and op['source_account']==r['source'] and
             op['from']==r['source'] and op['to']==r['destination'] and
             op['asset_type']=='native' and op['amount']==r['amount'] and
             not any(k in op for k in ('from_muxed','to_muxed','source_account_muxed')),
             l['line']+': payment fields differ from the plan')
        kind = tx['memo_type']
        need(kind in ('none','text','id','hash','return') and (kind=='none' or isinstance(tx.get('memo'),str)),
             'parent missing memo value or unsupported memo type')
        same(kind == r['memo_type'] and (tx.get('memo') is None if kind=='none' else tx['memo']==r['memo']),
             l['line']+': typed memo differs')
        result.append((r['line_id'],'MATCH'))
    extra = set(by_id)-expected_ids
    same(not extra,'unexpected outgoing operation(s): '+', '.join(sorted(extra)))
    return result


def archived(rows, journal, raw):
    """Verify a pinned historical projection; never substitute its result for Stage B."""
    need(hashlib.sha256(raw).hexdigest() ==
         'b851692e43454e0d33d7689353e4a8a8c0f8fea1c61ea0324d3a3f6363bbf1ba', 'archived team projection changed')
    ar=json.loads(raw)
    for stage in ('A','B'):
        h=ar['boundary_headers'][stage]
        need([h['sequence'],h['hash']]==journal[stage],'archived checkpoint not pinned')
    asc,desc=(ar['account_pages'][x] for x in ('asc','desc'))
    need(len(asc)==len(desc)==2 and asc[-1]==desc[-1]==[] and len(asc[0])==4 and
         asc[0]==desc[0][::-1], 'archived successful-payment pages disagree')
    after=[i for i in asc[0] if journal['lower'][0] < int(i)>>32 <= journal['B'][0]]
    need(after==[o['id'] for o in ar['operations']], 'archived success listing differs')
    return {k:evaluate(rows,journal,ar['operations'],ar['transactions'],journal[k][0]) for k in ('A','B')}


def run(get=None, path=BASE):
    rows, journal = read_inputs((path/'as-executed-v1.csv').read_bytes(),(path/'journal.json').read_bytes())
    ops, txs, coverage = collect(get or Horizon(),journal)
    print('Independent questions: Which version? Which operation? Was the read complete?')
    for r in rows:
        print(f"  {r['line_id']} | {r['amount']} test XLM | {r['destination'][-8:]} | {r['memo_type']}:{r['memo'] or '(none)'}")
    print('Two 5-XLM lines go to the same account. Equal amounts are not interchangeable receipts.')
    for key in ('A','B'):
        result = evaluate(rows,journal,ops,txs,journal[key][0])
        print(f'{key} @ {journal[key][0]} | '+' | '.join(f'{i}: {s}' for i,s in result))
    print('Coverage (includes failed ops and unrelated operations; six closed ledgers):')
    print(json.dumps(coverage,sort_keys=True,separators=(',',':')))
    for l in journal['lines']:
        print(f"{l['line']}: op {l['op']} / {ORIGIN}/transactions/{l['hash']}")
    print('Action: all 3 test operations match at B. File this comparison; do not send again.')
    print('As-executed manifest, not proof of advance authorization, real money or exchange credit.')
