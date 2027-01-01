#!/usr/bin/env python3
"""식품 안전 → okjeong/food.json (2027-01-01 사용자 "당연히 알아야 하는 정보다"). 지도는 sims/food/block.html.
식품안전나라(openapi.foodsafetykorea.go.kr, FOODSAFETY_KEY 하나로 모두): C004 식품안심업소(전 이름 위생등급), I0490 회수·판매중지, I2630·I0470 행정처분.
food.json {at, ok: [[이름, 업종, x, z, 주소, 층, 언제까지]], rc: [[제품, 만든 곳, 까닭, 올린 날, 갈래, 소비기한, 양, 번호]], ad: [[이름, x, z, 주소, 처분한 날, 무엇을, 처분, 시작, 끝]], far 자리가 지도 밖이거나 못 찾은 안심업소 수}
★ 안심업소는 받은 곳만 적고 등급은 안 적음(2026-03-16부터 등급이 없어짐). 안 받은 곳을 나쁘게 말하지 않음.
★ 행정처분은 지금 그 자리에서 영업하는 음식점과 이름·주소가 모두 맞고, 허가가 처분보다 앞선 것만(주인이 바뀐 가게에 안 붙게). 이미 없어진 가게를 정리한 '영업소폐쇄'·'허가취소'는 안 적음(사용자: 문 닫은 것은 안 보임). 가게 번호(LCNS_NO)·사장 이름·전화도 안 적음
★ 회수 제품은 제품 소식일 뿐이라 가게에 붙이지 않음"""
import datetime, json, os, re, sys, time, urllib.parse, urllib.request
import kid, store
from steady import MISS, PART
from kid import No, inside, place, way

OUT = 'okjeong/food.json'; NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date(); ymd = lambda d: str(d).replace('-', '')
DAYS = 60   # 회수 소식을 보일 날 수


def ask(svc, a, b, more=''):
    k = os.environ.get('FOODSAFETY_KEY', '').strip(); err = ''
    if not k: raise No('인증키가 아직 없음')
    for n in range(5):
        time.sleep(n * 8)
        try:
            with urllib.request.urlopen(urllib.request.Request(f'http://openapi.foodsafetykorea.go.kr/api/{k}/{svc}/json/{a}/{b}{more}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60) as r: j = json.loads(r.read())
            j = j.get(svc) or {}; c = (j.get('RESULT') or {}).get('CODE', '')
            if c == 'INFO-000': return int(j.get('total_count') or 0), j.get('row') or []
            err = '응답 ' + str(c or list(j)[:3])
        except Exception as e: err = type(e).__name__   # 주소에 인증키가 있어 종류만 적음
        print(f'  {svc} {n + 1}번째 {err}', flush=True)
    raise No(err)


def every(svc, more=''):
    n, R = ask(svc, 1, 1000, more)
    while len(R) < n:
        _, L = ask(svc, len(R) + 1, len(R) + 1000, more)
        if not L: break
        R += L
    if n < 1 or len(R) < n * .98: raise No(f'{n}줄 가운데 {len(R)}줄만 옴')
    return R


tidy = lambda t: re.sub(r'\s+', ' ', re.sub(r'&lt;|&gt;|&amp;|<[^>]*>', ' ', str(t or ''))).strip()
road = lambda t: way(re.sub(r'\(.*$|,.*$', '', t))


def level(t):   # 주소의 층: '1층', '103호', '지하1층'
    m = re.search(r'지하\s*(\d)?\s*층?|[Bb](\d)\d*호?', t)
    if m: return -1
    m = re.search(r'(\d{1,2})\s*층', t) or re.search(r'(?<!\d)(\d{1,2})\d{2}\s*[,호~]', t); return int(m[1]) if m else 0


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'ok': [], 'rc': [], 'ad': [], 'far': 0}; new = dict(old, at=ymd(NOW)); late = 0
    def keep(what, f):
        nonlocal late
        try: new.update(f())
        except No as e: late += 1; print(f'{what}: 못 받음(지난 값 그대로)', e)
    A = {}; L = []
    try:
        A = {k: tuple(v) for k, v in kid.stores().items()}; L = kid.LIFE
    except No as e: print('자리 자료를 못 받음', e)

    def ok():
        R = [r for r in every('C004', '/ADDR=' + urllib.parse.quote('양주시')) if r.get('ADDR', '').startswith('경기도 양주시') and r.get('CLSBIZ_DVS_CD_NM') == '정상' and not tidy(r.get('ASGN_CANCEL_YMD')) and r.get('HG_ASGN_LV') and (r.get('ASGN_TO') or '') >= ymd(NOW)]
        if len(R) < len(old['ok']) * .6: raise No(f"갑자기 줄어 안 씀({len(old['ok'])} → {len(R)})")
        P = {q[4]: q[2:4] for q in old['ok']}; O, far = [], 0
        for r in R:
            ad = re.sub(r'^경기도 양주시\s*', '', tidy(r['ADDR'])); k = road(ad); q = A.get(k); xz = place(*q) if q else P.get(ad)
            if not xz and k and A:   # 같은 번지의 딸린 번호
                b = k.split('-')[0]; N = [v for w, v in A.items() if w.split('-')[0] == b]; xz = place(*N[0]) if N else None
            if xz and inside(*xz): O.append([tidy(r['BSSH_NM']), {'휴게음식점': '카페·간식', '일반음식점': '음식점', '제과점영업': '빵집'}.get(r.get('INDUTY_NM'), tidy(r.get('INDUTY_NM'))), *xz, ad, level(ad), r['ASGN_TO']])
            else: far += 1
        return {'ok': sorted(O), 'far': far}

    def rc():
        R = every('I0490'); D = {}
        for r in R:
            d = re.sub(r'\D', '', r.get('CRET_DTM') or '')[:8]
            if d < ymd(NOW - datetime.timedelta(DAYS)): continue
            e = tidy(r.get('DISTBTMLMT')); D[r.get('RTRVLDSUSE_SEQ')] = [tidy(r.get('PRDTNM')), tidy(r.get('BSSHNM')), tidy(r.get('RTRVLPRVNS')), d, tidy(r.get('PRDLST_TYPE') or '식품'), '' if e in ('-', '데이터없음') else re.sub(r'^\(소비기한\)\s*', '', e), tidy(r.get('FRMLCUNIT')), str(r.get('RTRVLDSUSE_SEQ') or '')]
        return {'rc': sorted(D.values(), key=lambda q: (q[3], q[7]), reverse=True)}

    def ad():
        R = {r.get('DSPSDTLS_SEQ'): r for s in ('I2630', 'I0470') for r in every(s) if r.get('ADDR', '').startswith('경기도 양주시')}; O = []; S = json.load(open(store.STATE, encoding='utf-8')) if os.path.exists(store.STATE) else {}
        Y = [(q[0], q[1], str(q[2])) for u in ('general_restaurants_v2', 'rest_cafes_v2', 'bakeries') for q in S.get(u, {}).get('y', [])]; X = 0
        for r in R.values():
            t, d = r.get('DSPS_TYPECD_NM') or '', r.get('DSPS_DCSNDT') or ''
            if re.search(r'폐쇄|취소', t) or not re.search(r'음식점|제과점', r.get('INDUTY_CD_NM') or ''): X += 1; continue
            a = re.sub(r'^경기도 양주시\s*', '', tidy(r['ADDR'])); k = road(a); n = store.core(r.get('PRCSCITYPOINT_BSSHNM'))
            if not any(w == k and store.core(m) == n and y[:8] < d for m, w, y in Y): X += 1; continue
            q = A.get(k); xz = place(*q) if q else None
            if xz and inside(*xz): O.append([tidy(r['PRCSCITYPOINT_BSSHNM']), *xz, a, d, re.sub(r'^\(\d+\)', '', tidy(r.get('VILTCN')))[:160], tidy(r.get('DSPSCN') or t)[:80], r.get('DSPS_BGNDT', ''), r.get('DSPS_ENDDT', '')])
        print('행정처분', len(R), '안 적은 것(없어진 가게, 음식점 아님, 지금 가게와 안 맞음)', X, '적을 것', len(O)); return {'ad': sorted(O, key=lambda q: q[4], reverse=True)}

    keep('식품안심업소', ok); keep('회수', rc); keep('행정처분', ad)
    print('안심업소', len(new['ok']), '지도 밖', new['far'], '층', sum(bool(q[5]) for q in new['ok']), '회수', len(new['rc']), '처분', len(new['ad']))
    if os.environ.get('GITHUB_REF_NAME', 'main') != 'main': print('FOOD', json.dumps(new, ensure_ascii=False, separators=(',', ':')))
    if late < 3: json.dump(new, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return MISS if late == 3 else PART if late else 0


if __name__ == '__main__':
    sys.exit(main())
