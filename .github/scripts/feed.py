#!/usr/bin/env python3
"""새 소식 모으기 → okjeong/feed.txt (2026-12-31 사용자: "일, 주, 월, 년 배치 도는 모든 것이 다 종합해서")
save.sh가 저장하기 바로 전에 부름. 지금 저장하려는 자료(git에 올려 둔 것)를 지난번 자료(HEAD)와 견주어 '새로 생긴 것·늘어난 것'만 한 줄씩 적음. 지도의 새 소식 카드와 '오늘의 양주' 창이 읽음(지도 zip의 sims/today/block.html).
- 한 줄 = {"t": 찾은 때(초), "k": 갈래, "n": [이름…], …}. 새것이 위. 30일이 지난 줄은 지움. 여러 자동 갱신이 같은 때 적어도 안 부딪치게 줄마다 따로 둠(.gitattributes의 merge=union)
- ★ 넣지 않는 것(사용자): 가게 폐업, 인구가 줄어듦, 값이 내림처럼 양주가 안 좋아 보이는 것. 급식·버스처럼 날마다 늘 바뀌는 것
- 받는 법을 고쳐서 한꺼번에 많이 늘어난 것은 세상이 바뀐 것이 아니므로 안 적음(MANY)
- 새 자동 갱신을 더하면 K에 한 줄: 파일 → 견주는 함수(지난번, 이번) → 소식들. 화면의 글은 today/block.html의 NEWS에 한 줄
- 여기서 틀려도 자료 저장은 멈추지 않음(save.sh의 || true)
시험: feed.py --seed <일수> = 지난 기록(git log)을 처음부터 훑어 다시 만듦
"""
import json, os, re, subprocess, sys, time

OUT, DAYS, TOP = 'okjeong/feed.txt', 30, 60   # TOP = 한 소식에 적는 이름 수. 지도가 누르면 목록으로 보여 주므로 넉넉히(2027-01-01)
MANY = lambda new, old: len(new) > max(15, len(old) // 10)


def git(*a):
    r = subprocess.run(['git', *a], capture_output=True)
    return r.stdout.decode('utf-8', 'replace') if r.returncode == 0 else None


def added(old, new):   # 새로 나타난 이름(순서 그대로, 겹침 빼고)
    o = set(old); L = [n for n in dict.fromkeys(new) if n not in o and '***' not in n]
    return [] if not L or not o or MANY(L, o) else L


def names(k, f):   # 이름 목록이 늘어난 것
    def go(a, b):
        L = added(f(a), f(b))
        return [{'k': k, 'c': len(L), 'n': L[:TOP]}] if L else []
    return go


def month(k, f=lambda d: d['ym'], more=lambda a, b: {}):   # 달(해)이 새것으로 바뀐 것
    return lambda a, b: [{'k': k, 'ym': str(f(b)), **more(a, b)}] if f(b) and str(f(b)) > str(f(a) or '') else []


def deal(a, b):
    one = lambda x: json.dumps([*x[:4], x[4][:4 + (x[3] == 2)]]); was = {one(x) for x in a['d']}; N = [x for x in b['d'] if one(x) not in was]; R = []
    if N and len(N) < 400:
        c = {}
        for x in N: c[x[0]] = c.get(x[0], 0) + 1
        R.append({'k': 'deal', 'c': len(N), 'n': sorted(c, key=lambda n: -c[n])[:60]})
    o = {(n, q[0], q[1], q[2]) for n, L in a['hi'].items() for q in L}
    H = sorted([(n, q) for n, L in b['hi'].items() for q in L if (n, q[0], q[1], q[2]) not in o], key=lambda e: -e[1][2])
    if H and len(H) < 40: R.append({'k': 'hi', 'c': len(H), 'n': list(dict.fromkeys(n for n, _ in H)), 'v': [[n, round(q[6] / 3.3058) if q[6] else 0, q[1]] for n, q in H[:5]]})
    return R


def fee(a, b):
    L = [n for n, q in b.items() if n in a and str(q.get('ym') or '') > str(a[n].get('ym') or '')]
    return [{'k': 'fee', 'ym': max(b[n]['ym'] for n in L), 'c': len(L), 'n': L[:TOP]}] if L else []


PROG = {'dt': '옥정중앙역 디에트르', 'a22': '양주옥정 A22블록', 'gw': '지웰엘리움양주덕계역', 'mo': 'GTX회천 대광로제비앙 모아엘가', 'pg': '회천중앙역 파라곤', 'ept': '양주덕정역 에피트', 'a26': '양주회천 A26', 'hsf': '덕계역 한신더휴 포레스트', 'yskj': '양주역 중흥S-클래스', 'gtx': 'GTX-C'}   # 지도에서 찾는 이름. progress.py에 공사장을 더하면 여기에도


def progress(a, b):
    L = [(PROG[k], a[k]['pct'], q['pct']) for k, q in b.items() if k in a and k in PROG and isinstance(q.get('pct'), (int, float)) and isinstance(a[k].get('pct'), (int, float)) and q['pct'] > a[k]['pct']]
    return [{'k': 'prog', 'c': len(L), 'n': [q[0] for q in L], 'v': [list(q) for q in L]}] if L else []


def permit(a, b):
    o = {(r[0], r[5]) for r in a['new']}; L = [r for r in b['new'] if (r[0], r[5]) not in o]
    return [{'k': 'permit', 'c': len(L), 'n': [r[0] for r in L][:TOP], 'v': [[r[0], r[1]] for r in L[:5]]}] if L and len(L) < 40 else []


def jobs(a, b):
    R = month('jobs')(a, b); L = added([r[0] for r in a['new']], [r[0] for r in b['new']])
    return R + ([{'k': 'fresh', 'c': len(L), 'n': L[:TOP]}] if L else [])


def view(a, b):
    f = lambda d: [q[0] for q in d['names'] if q[1] == 1]; x, y = f(a), f(b)
    return [{'k': 'view', 'n': y}] if len(y) == 1 and y != x else []


def score(a, b):   # 거주 점수가 오른 단지(지금 점수만)
    o = {(n, json.dumps(r)) for n, L in a['log'].items() for r in L}; L = {}
    for n, S in b['log'].items():
        for r in S:
            if r[1] == 0 and (n, json.dumps(r)) not in o: L[n] = L.get(n, 0) + r[2]
    L = sorted([(n, round(v, 1)) for n, v in L.items() if v > 0], key=lambda e: -e[1])
    return [{'k': 'score', 'c': len(L), 'n': [n for n, _ in L][:TOP], 'v': [list(q) for q in L[:TOP]]}] if L else []


def rate(a, b):
    if str(b.get('bankYm') or '') <= str(a.get('bankYm') or ''): return []
    return [{'k': 'rate', 'ym': b['bankYm'], 'v': [a['bank'], b['bank']]}]


def same(k, f):   # 내용이 달라졌으면 한 줄(시간표처럼 셀 수 없는 것)
    return lambda a, b: [{'k': k}] if f(a) and f(b) and f(a) != f(b) else []


def pubs(a, b):   # 여는 시간이나 요금표가 바뀐 공공시설
    L = [n for n, q in b['p'].items() if n in a['p'] and [a['p'][n].get(k) for k in ('h', 'sun', 'se')] != [q.get(k) for k in ('h', 'sun', 'se')]]
    return [{'k': 'pub', 'c': len(L), 'n': L}] if L and len(L) < 5 else []


def work(a, b):   # 새로 올라온 나라 공사, 새로 허가받았거나 공사를 시작한 건물
    R = []; L = added([q[0] for q in a['w']], [q[0] for q in b['w']])
    if L: R.append({'k': 'work', 'c': len(L), 'n': L[:TOP]})
    nm = lambda q: q[0] or re.sub(r' 외 \d+필지$', '', q[8]) + ' 새 ' + re.sub(r'\(.*$', '', q[1]); o = {(q[8], q[6]) for q in a['b']}   # 이름은 지도의 wk/block.html make()와 같게
    B = [q for q in b['b'] if (q[8], q[6]) not in o]
    if B and o and not MANY(B, o): R.append({'k': 'bld', 'c': len(B), 'n': [nm(q) for q in B][:TOP], 'v': [[nm(q), q[6]] for q in B[:TOP]]})
    return R


def food(a, b):   # 새로 지정된 식품안심업소, 새 회수 제품
    R = names('safe', lambda d: [q[0] for q in d['ok']])(a, b); o = {q[7] for q in a['rc']}; L = [q for q in b['rc'] if q[7] not in o]
    return R + ([{'k': 'recall', 'c': len(L), 'n': [q[0] for q in L][:5]}] if L and o and len(L) < 30 else [])


K = {
    'work.json': work, 'food.json': food,
    'new.json': deal, 'fee.json': fee, 'progress.json': progress, 'permit.json': permit, 'jobs.json': jobs, 'view.json': view, 'score.json': score, 'rate.json': rate,
    'pop.json': month('pop'), 'now.json': month('now'), 'ride.json': month('ride'), 'bususe.json': month('bususe', lambda d: d['y']), 'schhist.json': month('sch', lambda d: d['now']['y']), 'kinder.json': month('kinder', lambda d: d['at']),
    'aca.json': names('aca', lambda d: [r[0] for r in d['a']]), 'clinic.json': names('clinic', lambda d: [r[0] for r in d['c']]), 'daycare.json': names('daycare', lambda d: [r[0] for r in d['c']]),
    'pub.json': pubs,
    'good.json': names('good', lambda d: [r[0] for r in d['s']]), 'ev.json': names('ev', lambda d: [r[0] for r in d['s']]), 'parking.json': names('park', lambda d: [r[0] for r in d['s']]), 'hira.json': names('npay', lambda d: list(d.get('np', {}))),
    'rail.json': same('rail', lambda d: d['s']), 'drt.json': same('drt', lambda d: [d['t'], d['s']]), 'stfac.json': same('stfac', lambda d: d['s']), 'info.json': same('mid', lambda d: d.get('mid')),
}


def look(old, new, files, t):
    R = []
    for p in files:
        f = K.get(p.rsplit('/', 1)[-1]) if p.startswith('okjeong/') and p.count('/') == 1 else None
        if not f: continue
        a, b = git('show', f'{old}:{p}'), git('show', f'{new}:{p}')
        if not a or not b: continue   # 처음 생긴 자료는 소식이 아님(업데이트 기록에 나옴)
        try: R += [{'t': t, **x} for x in f(json.loads(a), json.loads(b))]
        except Exception as e: print('새 소식: 못 견줌', p, repr(e))
    return R


def write(R, now, had=()):
    L = []
    for x in sorted([*R, *had], key=lambda x: -x['t']):
        s = json.dumps(x, ensure_ascii=False, separators=(',', ':'))
        if now - x['t'] < DAYS * 86400 and s not in L: L.append(s)
    T = '\n'.join(L) + '\n' if L else ''; open(OUT, 'w', encoding='utf-8').write(T)
    open(OUT[:-3] + 'js', 'w', encoding='utf-8').write('window.__fdT=' + json.dumps(T, ensure_ascii=False).replace('</', '<\\/') + '\n')   # 같은 글을 코드로: 지도가 '오늘의 양주'를 파란 화면보다 먼저 띄울 때 씀(지도 본체보다 먼저 읽혀야 해서, 2027-01-01)
    return L


def have():
    L = []
    for s in open(OUT, encoding='utf-8') if os.path.exists(OUT) else []:
        try: L.append(json.loads(s))
        except ValueError: pass
    return L


if __name__ == '__main__':
    if sys.argv[1:2] == ['--seed']:
        R = []
        for line in git('log', '--first-parent', '--no-merges', '--author=github-actions', f'--since={sys.argv[2]} days ago', '--format=%H %ct').split('\n'):
            if line: h, t = line.split(); R += look(h + '~1', h, git('diff', '--name-only', h + '~1', h).split(), int(t))
        if not any(x['k'] == 'deal' for x in R):   # 새로 신고된 거래를 견주기 시작한 첫날(2026-12-31)의 것
            d = json.loads(git('show', 'HEAD:okjeong/new.json')); D = [x for x in d['d'] if x[5] == d['at']]; t = int(git('log', '-1', '--format=%ct', '--', 'okjeong/new.json'))
            R += [{'t': t, **x} for x in deal({'d': [], 'hi': d['hi']}, {'d': D, 'hi': d['hi']})]
        print(len(write(R, time.time())), '줄')
    else:
        R = look('HEAD', '', git('diff', '--cached', '--name-only').split(), int(time.time()))
        if R:
            write(R, time.time(), have()); subprocess.run(['git', 'add', OUT, OUT[:-3] + 'js'], check=True)
            for x in R: print('새 소식:', json.dumps(x, ensure_ascii=False)[:300])
