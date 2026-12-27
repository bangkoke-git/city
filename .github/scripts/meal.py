"""학교 급식·일정·기본 정보(지도의 학교 창, sims/sch/block.html) 자료 okjeong/meal.json을 새로 받음(meal.yml이 날마다 새벽). 출처 = 나이스 교육정보 개방 포털(NEIS_KEY, 찍지 않음).
학교는 나이스 학교 목록에서 '경기도 양주시' 주소로 저절로 찾음 → 지도에 새 학교를 지어도 할 일 없음(남양주시·다른 시의 같은 이름 학교는 주소로 빠짐).
meal.json = {at: 받은 날, to: 물어본 마지막 날, m: {학교 이름: {날짜: [[끼니, 열량, [[음식, '알레르기 번호.번호'], …], [단백질 g, 칼슘 mg, 탄수화물 g, 지방 g](없는 값은 null, 하나도 없으면 이 칸이 없음)], …]}}}. 오늘부터 급식이 있는 날 KEEP일치만 둠(며칠 못 받아도 이어서 보이게). 급식이 하나도 안 올라온 학교는 {}
s: {학교: [[첫날, 끝날, 이름, 학년('12' = 1·2학년만, 모두면 '')], …]} 아직 안 끝난 일정(토요휴업일과 공휴일은 뺌, 방학처럼 날마다 한 줄씩 오는 것은 하나로), i: {학교: [전화, 홈페이지, 세운 날]}
한 학교만 안 받아지면 그 학교는 지난 자료를 그대로 두고, 절반 넘게 안 받아지면 지난 파일을 통째로 두고 끝 번호 75(steady.py)"""
import concurrent.futures, datetime, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

from steady import MISS, report
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../okjeong/meal.json')
KEEP, AHEAD = 7, 60
BACK, FAR, MOST = 60, 150, 14   # 일정: 지난 며칠부터(이미 시작한 방학), 앞으로 며칠까지, 많아야 몇 개
#  # 두는 급식 날 수, 앞으로 며칠까지 물을지(방학이 길어도 다음 급식 날이 나오게)


class No(Exception):
    pass


def ask(hub, page, tries=4, **q):
    """한 쪽. 자료가 없으면 []. 인증키가 없으면 다섯 줄까지만 옴(시험용)"""
    k = urllib.parse.unquote(os.environ.get('NEIS_KEY', '')).strip(); size, err = 1000 if k else 5, ''
    u = f'https://open.neis.go.kr/hub/{hub}?' + urllib.parse.urlencode({**({'KEY': k} if k else {}), 'Type': 'json', 'pIndex': page, 'pSize': size, 'ATPT_OFCDC_SC_CODE': 'J10', **q})
    for n in range(tries):
        time.sleep(n * 8)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
                J = json.load(r)
            if hub in J:
                return J[hub][1]['row'], J[hub][0]['head'][0]['list_total_count']
            err = str(J.get('RESULT', {}).get('CODE'))
            if err == 'INFO-200':   # 해당하는 자료 없음
                return [], 0
        except urllib.error.HTTPError as e:
            err = f'HTTP {e.code}'
        except Exception as e:   # 주소에 인증키가 들어 있으므로 오류 글은 종류만
            err = type(e).__name__
    raise No(err)


def every(hub, **q):
    L, n = [], 1
    while True:
        P, all_ = ask(hub, n, **q); L += P; n += 1
        if not P or len(L) >= all_ or not os.environ.get('NEIS_KEY'):   # 인증키가 없으면 둘째 쪽을 물어도 첫 쪽이 또 옴
            return L


def dish(t):
    R, A = re.compile(r'\(\s*(\d[\d.,\s]*)\)'), []   # 괄호 안 숫자 = 알레르기 번호(이름 가운데에 낀 것도 있음)
    t = R.sub(lambda m: A.extend(re.findall(r'\d+', m.group(1))) or '', t)
    return [re.sub(r'\s+', ' ', t).strip(), '.'.join(dict.fromkeys(A))]


def food(t):
    """나이스의 NTR_INFO '단백질(g) : 40.2<br/>…' → [단백질, 칼슘, 탄수화물, 지방]. 0이거나 없으면 None"""
    v = {k: float(x) for k, x in re.findall(r'([가-힣]+)\s*\([^)]*\)\s*:\s*([\d.]+\d|\d)', t or '')}
    L = [v.get(k) or None for k in ('단백질', '칼슘', '탄수화물', '지방')]
    return [L] if any(L) else []


def meals(code, a, b):
    D = {}
    R = {(r['MLSV_YMD'], r['MMEAL_SC_CODE']): r for r in every('mealServiceDietInfo', SD_SCHUL_CODE=code, MLSV_FROM_YMD=a, MLSV_TO_YMD=b)}
    for _, r in sorted(R.items()):
        L = [e for e in (dish(html.unescape(t)) for t in re.split(r'<br\s*/?>', r['DDISH_NM'] or '')) if e[0]]
        if L:
            D.setdefault(r['MLSV_YMD'], []).append([r['MMEAL_SC_NM'], (lambda c: round(float(c.group())) if c else None)(re.search(r'[\d.]+', r.get('CAL_INFO') or '')), L, *food(r.get('NTR_INFO'))])
    return {d: D[d] for d in sorted(D)[:KEEP]}


def plans(code, a, b, now):
    D = {}
    for r in every('SchoolSchedule', SD_SCHUL_CODE=code, AA_FROM_YMD=a, AA_TO_YMD=b):
        n = re.sub(r'\s+', ' ', html.unescape(r.get('EVENT_NM') or '')).strip()
        if not n or '토요휴업' in n or r.get('SBTR_DD_SC_NM') == '공휴일' and not re.search('재량|개교', n):
            continue
        g = [r.get(k + '_GRADE_EVENT_YN') for k in ('ONE', 'TW', 'THREE', 'FR', 'FIV', 'SIX')]; on = ''.join(str(i + 1) for i, v in enumerate(g) if v == 'Y')
        D.setdefault((n, '' if all(v in ('Y', '*') for v in g) else on), set()).add(r['AA_YMD'])
    day, out = lambda t: datetime.datetime.strptime(t, '%Y%m%d').date(), []
    for (n, g), S in D.items():
        L = sorted(S); s = e = L[0]
        for t in L[1:] + ['']:
            if t and (day(t) - day(e)).days <= (5 if '방학' in n else 3 if day(e).weekday() == 4 else 1):   # 주말과 공휴일에 끊긴 것은 이음
                e = t; continue
            out.append([s, e, n, g]); s = e = t
    return sorted(q for q in out if q[1] >= now)[:MOST]


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date(); a, b = (f'{d:%Y%m%d}' for d in (now, now + datetime.timedelta(AHEAD)))
    try:
        with open(OUT, encoding='utf-8') as f:
            was = json.load(f)
    except FileNotFoundError:
        was = {}
    old, oldS = was.get('m', {}), was.get('s', {})
    names = sys.argv[1:]   # 시험: 학교 이름을 적으면 그 학교만(인증키 없이도 됨)
    try:
        L = [r for n in names for r in every('schoolInfo', SCHUL_NM=n)] if names else every('schoolInfo', LCTN_SC_NM='경기도')
    except No as e:
        print('학교 목록을 못 받음', e); return MISS
    S = {r['SCHUL_NM']: r['SD_SCHUL_CODE'] for r in L if re.match(r'\s*경기도 양주시\s', r.get('ORG_RDNMA') or '')}; new, bad, gone = {}, [], []
    info = {r['SCHUL_NM']: [(r.get(k) or '').strip() for k in ('ORG_TELNO', 'HMPG_ADRES', 'FOND_YMD')] for r in L if r['SCHUL_NM'] in S}; pa, pb = (f'{now + datetime.timedelta(n):%Y%m%d}' for n in (-BACK, FAR)); sch = {}

    def one(n):
        try:
            sch[n] = plans(S[n], pa, pb, a)
        except No as e:   # 일정만 못 받으면 지난 일정을 그대로
            print(n, '일정', e); sch[n] = [q for q in oldS.get(n, []) if q[1] >= a]
        try:
            return n, meals(S[n], a, b)
        except No as e:
            return n, str(e)
    with concurrent.futures.ThreadPoolExecutor(4) as p:
        for n, v in p.map(one, sorted(S)):
            if isinstance(v, str):
                bad.append(f'{n} {v}'); gone.append(n); v = {d: x for d, x in old.get(n, {}).items() if d >= a}
            new[n] = v
    print(f'양주시 학교 {len(S)}곳, 급식이 올라온 곳 {sum(map(bool, new.values()))}곳, 실패(지난 값 유지) {len(bad)}곳', bad)
    print(f'일정이 있는 곳 {sum(map(bool, sch.values()))}곳, 전화 {sum(bool(v[0]) for v in info.values())}곳, 홈페이지 {sum(bool(v[1]) for v in info.values())}곳')
    if S and not names:
        report(gone)
    if not S or len(bad) * 2 > len(S):
        return MISS
    with open(OUT, 'w', encoding='utf-8') as f:   # 학교마다 한 줄
        f.write(json.dumps({'at': a, 'to': b}, ensure_ascii=False)[:-1] + ', "m": {\n' + ',\n'.join(json.dumps(n, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for n, v in new.items()) + '\n},\n' + ',\n'.join(f'"{k}": {{\n' + ',\n'.join(json.dumps(n, ensure_ascii=False) + ': ' + json.dumps(D[n], ensure_ascii=False, separators=(',', ':')) for n in sorted(D)) + '\n}' for k, D in (('s', sch), ('i', info))) + '}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
