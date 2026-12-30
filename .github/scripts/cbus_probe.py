#!/usr/bin/env python3
"""양주시 버스정보 열린 파일 찾기(합치기 전에 지움). 열쇠 없음"""
import base64, csv, gzip, io, re, sys, zipfile, urllib.parse
sys.path.insert(0, '.github/scripts')
import park
def dump(no):
    pg = f'/data/{no}/fileData.do'; h = park.get(pg, pg).decode('utf-8', 'replace'); t = re.search(r'<title>([^<]*)', h); t = t[1].split('|')[0].strip() if t else ''; u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, h); print(no, t, bool(u), flush=True)
    if not u or '양주' not in t or not re.search('노선|정류|버텍스|링크|노드|경로', t): return
    a = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', park.get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u[1], atchFileId='', fileDetailSn=1)), pg).decode()); b = park.get(f'/cmm/cmm/fileDownload.do?atchFileId={a[1]}&fileDetailSn=1', pg)
    try: s = b.decode('utf-8-sig')
    except UnicodeDecodeError: s = b.decode('cp949', 'replace')
    L = s.splitlines(); print('   ', len(b), len(L), L[:3], flush=True)
    if len(b) < 9e6: q = base64.b64encode(gzip.compress(s.encode(), 9)).decode(); [print(f'@@{no} {q[i:i + 6000]}') for i in range(0, len(q), 6000)]
for no in [*range(15150926, 15150952), 15160290]:
    try: dump(str(no))
    except Exception as e: print(no, type(e).__name__, str(e)[:60], flush=True)
