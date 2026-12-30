#!/usr/bin/env python3
"""시내버스 자료가 받아지는지 한 번 보는 시험(지도에는 안 쓰임, 합치기 전에 지움). 공공데이터포털의 열린 파일만 받음, 열쇠 없음"""
import base64, collections, csv, gzip, io, json, re, sys, zipfile, urllib.parse
sys.path.insert(0, '.github/scripts')
import park
def f(no):
    pg = f'/data/{no}/fileData.do'; h = park.get(pg, pg).decode('utf-8', 'replace')
    t = re.search(r'<title>([^<]*)', h); u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, h)
    if not u: print(no, '내려받기 번호 없음', t and t[1].strip()); return []
    a = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', park.get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u[1], atchFileId='', fileDetailSn=1)), pg).decode())
    b = park.get(f'/cmm/cmm/fileDownload.do?atchFileId={a[1]}&fileDetailSn=1', pg)
    if b[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(b)); print(no, 'zip', z.namelist()[:5]); b = z.read(z.namelist()[0])
    s = b.decode('utf-8-sig') if b[:3] == b'\xef\xbb\xbf' else b.decode('cp949', 'replace')
    L = list(csv.reader(io.StringIO(s))); print(no, t and t[1].strip(), len(b), '바이트', len(L), '줄', L[0], L[1:3], flush=True); return L
def out(tag, x): s = base64.b64encode(gzip.compress(json.dumps(x, ensure_ascii=False, separators=(',', ':')).encode(), 9)).decode(); [print(f'@@{tag} {s[i:i + 4000]}') for i in range(0, len(s), 4000)]; print('끝', tag, len(s), flush=True)
S = f('15067528'); H = {k: i for i, k in enumerate(S[0])}; print(H)
P = {}
for r in S[1:]:
    try: la, lo = float(r[H['위도']]), float(r[H['경도']])
    except (ValueError, IndexError): continue
    if 37.765 < la < 37.875 and 126.99 < lo < 127.135: P[r[H['정류장번호']]] = r
out('stop', list(P.values())); near = {k[3:] for k in P if k.startswith('GGB')}; print('둘레 정류장', len(P), len(near))
for no in ('15124068', '15124067', '15124089', '15123979', '15123980', '15124002'):
    try: L = f(no)
    except Exception as e: print(no, '못 받음', type(e).__name__, str(e)[:80]); continue
    if not L: continue
    h = L[0]; ri = next((i for i, q in enumerate(h) if '노선' in q and ('ID' in q.upper() or '아이디' in q)), None); si = next((i for i, q in enumerate(h) if ('정류' in q) and ('ID' in q.upper() or '아이디' in q)), None)
    if no == '15124068' and ri is not None and si is not None:
        c = collections.Counter(r[ri] for r in L[1:] if len(r) > si and r[si] in near); R = {k for k, n in c.items() if n >= 3}; print('둘레를 지나는 노선', len(R)); out('seq', [h] + [r for r in L[1:] if r[ri] in R])
    elif ri is not None and 'R' in globals(): out('t' + no, [h] + [r for r in L[1:] if len(r) > ri and r[ri] in R][:4000])
