# 시험(이 브랜치에서만, 읽기만 함): 평형 목록이 빈 단지에서 건축물대장 집 수가 왜 안 맞는지. 주소·인증키는 찍지 않음.
import collections, re, sys
sys.path.insert(0, '.github/scripts')
from fee import call, item, items, num, ApiError, reachable
if not reachable(): raise SystemExit('정부 서버에 연결 안 됨')
C = collections.Counter
for name, code in [('14단지', 'A10023328'), ('15단지', 'A10022729'), ('10단지', 'A10022665'), ('트루엘', 'A10022547'), ('25단지(잘 되는 곳)', 'A10019917')]:
    try:
        i = item(call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code)); b = str(i.get('bjdCode') or '')
        print('##', name, 'K-apt', {k: i.get(k) for k in ('kaptAddr', 'hoCnt', 'kaptdaCnt', 'kaptDongCnt', 'privArea', 'kaptMparea60', 'kaptMparea85', 'kaptMparea135', 'codeSaleNm', 'bjdCode')}, flush=True)
        m = re.search(r'[동리]\s+(\d+(?:-\d+)?)(?:\s|$)', i.get('kaptAddr') or ''); lot = m.group(1) if m else ''
        bun, _, ji = lot.partition('-'); q = dict(sigunguCd=b[:5], bjdongCd=b[5:], platGbCd='0', bun=bun.zfill(4), ji=(ji or '0').zfill(4), numOfRows=100)
        print('  읽은 땅 번호', repr(lot))
        t = call('BldRgstHubService', 'getBrTitleInfo', pageNo=1, **q); T = items(t)
        print('  표제부', t.get('totalCount'), [(x.get('dongNm'), x.get('regstrGbCdNm'), x.get('mainPurpsCdNm'), x.get('hhldCnt'), x.get('hoCnt')) for x in T if num(x.get('hhldCnt')) or num(x.get('hoCnt'))], '세대 합', sum(num(x.get('hhldCnt')) for x in T), flush=True)
        n = pages = 1; rows = 0; own = {}; kinds = C()
        while n <= pages:
            r = call('BldRgstHubService', 'getBrExposPubuseAreaInfo', pageNo=n, **q); tot = int(num(r.get('totalCount'))); pages, n = -(-tot // 100), n + 1
            for x in items(r):
                rows += 1; kinds[x.get('exposPubuseGbCdNm')] += 1
                if x.get('exposPubuseGbCdNm') == '전유': own.setdefault((x.get('dongNm'), x.get('hoNm')), []).append((x.get('mainPurpsCdNm'), x.get('etcPurps'), num(x.get('area'))))
        print('  전유공용', '전체', tot, '받은 줄', rows, dict(kinds), '전유 집', len(own))
        home = {k: v for k, v in own.items() if any(re.search('아파트|연립|다세대', str(p)) for p, _, _ in v)}
        print('  아파트로 센 집', len(home), '동마다', dict(C(k[0] for k in home)), '집마다 줄 수', dict(C(len(v) for v in home.values())))
        print('  용도 글자', C((p, e) for v in own.values() for p, e, _ in v).most_common(12))
        print('  면적', sorted(C(round(sum(a for *_, a in v), 1) for v in home.values()).items())[:40], flush=True)
    except ApiError as e: print('  실패', e, flush=True)
