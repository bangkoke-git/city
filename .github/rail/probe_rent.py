# 시험용(합치기 전에 지움): LH 단지 목록(15080989)의 양주시 줄과 청약홈 공공지원민간임대 공고(odcloud)를 찍어 봄. 비밀값은 찍지 않음
import csv, http.cookiejar, io, json, os, re, urllib.parse, urllib.request
P = '15080989'; ua = {'User-Agent': 'Mozilla/5.0', 'Referer': f'https://www.data.go.kr/data/{P}/fileData.do'}
o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())); get = lambda u: o.open(urllib.request.Request(u, headers=ua), timeout=60).read()
try:
    h = get(ua['Referer']).decode(); pk = re.search(rf"fn_fileDataDown\('{P}', '(uddi:[^']+)'", h).group(1); print(pk, re.findall(r'20\d\d-\d\d-\d\d', h)[:6])
    q = {'publicDataPk': P, 'publicDataDetailPk': pk, 'atchFileId': '', 'fileDetailSn': '1'}
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(q)).decode()).group(1)
    b = get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1'); print(len(b), b[:4])
    t = b.decode('utf-8-sig') if b[:3] == b'\xef\xbb\xbf' else b.decode('cp949', 'replace'); R = list(csv.reader(io.StringIO(t))); print(R[0], len(R))
    for r in R[1:]:
        if '양주시' in ' '.join(r) and '남양주' not in ' '.join(r): print('LH', r)
    import collections; print(collections.Counter(r[5] for r in R[1:]).most_common(30)); print(collections.Counter(r[6] for r in R[1:]).most_common(30))
except Exception as e: print('LH 못 받음', type(e).__name__, str(e)[:100])
K = os.environ.get('DATA_GO_KR_KEY', '').strip()
for op in ('getPblPvtRentLttotPblancDetail', 'getUrbtyOfctlLttotPblancDetail', 'getAPTLttotPblancDetail', 'getOPTLttotPblancDetail'):
    try:
        u = f'https://api.odcloud.kr/api/ApplyhomeInfoDetailSvc/v1/{op}?' + urllib.parse.urlencode({'page': 1, 'perPage': 50, 'serviceKey': K, 'cond[HSSPLY_ADRES::LIKE]': '양주시'})
        d = json.loads(urllib.request.urlopen(urllib.request.Request(u), timeout=40).read()); print(op, d.get('matchCount'), d.get('totalCount'))
        for r in d.get('data', []):
            if '남양주' not in (r.get('HSSPLY_ADRES') or ''): print('AH', {k: r.get(k) for k in ('HOUSE_NM', 'HOUSE_SECD_NM', 'HOUSE_DTL_SECD_NM', 'SEARCH_HOUSE_SECD', 'RENT_SECD_NM', 'HSSPLY_ADRES', 'TOT_SUPLY_HSHLDCO', 'RCRIT_PBLANC_DE', 'MVN_PREARNGE_YM')})
    except Exception as e: print(op, type(e).__name__, getattr(e, 'code', ''))
