#!/usr/bin/env python3
"""많이 본 아파트 순위 받아 오기 (하루 네 번, GitHub Actions) → okjeong/view.json
{at 받은 날, names [[아파트 이름, 순위], …]}  순위는 양주시 전체 기준, 본 사람 수가 같으면 같은 순위
- 방문 통계(GoatCounter)에 쌓인 '아파트 / 이름' 줄의 최근 7일 숫자를 읽음. 한 사람이 여러 번 열어도 8시간 안에는 한 번(서버가 인터넷 주소와 브라우저로 묶음, sims/clk/block.html)
- LEAST명이 안 되는 단지는 뺌
- ★ 이 저장소와 실행 기록은 누구나 볼 수 있음 → 본 사람 수와 열쇠를 저장하거나 찍지 말 것(사용자 약속: 순위만 보여 줌)
- 열쇠 = GitHub 비밀값 GOATCOUNTER_KEY(통계 읽기 권한만). 없으면 아무것도 안 하고 끝남
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

from steady import MISS

OUT, APT = 'okjeong/view.json', re.compile(r'아파트 / ([^/]+)')   # '아파트 / 이름 / 시세'처럼 칸까지 적힌 줄은 안 셈
URL = os.environ.get('GOATCOUNTER_URL') or 'https://sidoheba.goatcounter.com'
KEY = os.environ.get('GOATCOUNTER_KEY', '').strip()
DAYS, LEAST = 7, 5


def get(what, **q):
    rq = urllib.request.Request(f'{URL}/api/v0/{what}?{urllib.parse.urlencode(q)}', headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json'})
    for rest in (5, 20, 60, 0):
        try:
            with urllib.request.urlopen(rq, timeout=60) as r:
                d = json.load(r)
            time.sleep(0.4)   # 1초에 4번까지만 받음
            return d
        except urllib.error.HTTPError as e:
            if e.code in (401, 403) or not rest:
                raise
        except Exception:
            if not rest:
                raise
        time.sleep(rest)


def paths():
    """통계에 있는 아파트 줄 {번호: 이름}"""
    out, after = {}, 0
    while True:
        d = get('paths', limit=200, after=after)
        L = d['paths'] or []
        for p in L:
            m = APT.fullmatch(p['path'])
            if p['event'] and m:
                out[p['id']] = m[1].strip()
        if not d['more'] or not L:
            return out
        after = L[-1]['id']


def main():
    if not KEY:
        print('열쇠(GOATCOUNTER_KEY)가 아직 없어서 건너뜀')
        return 0
    end = datetime.datetime.now(datetime.timezone.utc).replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1)
    start = end - datetime.timedelta(days=DAYS)
    try:
        P, N = paths(), {}
        ids = list(P)
        for i in range(0, len(ids), 50):
            d = get('stats/hits', start=f'{start:%Y-%m-%dT%H:%M:%SZ}', end=f'{end:%Y-%m-%dT%H:%M:%SZ}', limit=100, include_paths=','.join(map(str, ids[i:i + 50])))
            for h in d['hits'] or []:
                name = P[h['path_id']]
                N[name] = N.get(name, 0) + h['count']
    except Exception as e:
        code = getattr(e, 'code', '')
        print('못 받음(지난 순위 유지)', type(e).__name__, code, '→ 열쇠가 틀렸거나 통계 읽기 권한이 없음' if code in (401, 403) else '')
        return MISS
    L = sorted((k for k in N if N[k] >= LEAST), key=lambda k: (-N[k], k))
    new = [[k, 1 + sum(N[q] > N[k] for q in L)] for k in L]
    print('아파트 줄', len(P), '· 순위에 든 곳', len(new))
    try:
        old = json.load(open(OUT, encoding='utf-8'))['names']
    except FileNotFoundError:
        old = None
    if new != old:
        now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump({'at': f'{now:%Y%m%d}', 'names': new}, f, ensure_ascii=False)
            f.write('\n')
        print('저장')
    return 0


if __name__ == '__main__':
    sys.exit(main())
