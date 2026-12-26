#!/usr/bin/env python3
"""많이 본 아파트 순위 받아 오기 (하루 네 번, GitHub Actions) → okjeong/view.json
{at 순위가 바뀐 날, t 받은 시각, names [[아파트 이름, 순위], …], was {t, names} 하루 전 순위}  순위는 양주시 전체 기준, 본 사람 수가 같으면 같은 순위
- 하루 전 순위와 견준 오르내림은 화면(sims/rank/block.html TAB.view)이 셈. was를 고르려고 최근 이틀의 순위를 .github/view_log.json에 [[시각, names], …]로 모아 둠(지도는 안 읽음)
- 방문 통계(GoatCounter)에 쌓인 '아파트 / 이름' 줄의 최근 7일 숫자를 읽음. 한 사람이 여러 번 열어도 8시간 안에는 한 번(서버가 인터넷 주소와 브라우저로 묶음, sims/clk/block.html)
- LEAST명이 안 되는 단지는 뺌
- ★ 이 저장소와 실행 기록은 누구나 볼 수 있음 → 본 사람 수와 열쇠를 저장하거나 찍지 말 것(사용자 약속: 순위만 보여 줌)
- 열쇠 = GitHub 비밀값 GOATCOUNTER_KEY(통계 읽기 권한만). 없으면 아무것도 안 하고 끝남
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

from steady import MISS

OUT, LOG, APT = 'okjeong/view.json', '.github/view_log.json', re.compile(r'아파트 / ([^/]+)')   # '아파트 / 이름 / 시세'처럼 칸까지 적힌 줄은 안 셈
URL = os.environ.get('GOATCOUNTER_URL') or 'https://sidoheba.goatcounter.com'
KEY = os.environ.get('GOATCOUNTER_KEY', '').strip()
DAYS, LEAST = 7, 5
OLD = {'양주회천 A26 공사장': '양주회천 A26'}   # 바꾼 이름: 옛 이름으로 쌓인 줄도 새 이름에 더함(2026-12-24)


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


def people(start, end):
    """그동안 본 사람 수 {이름: 수}. 숫자가 큰 줄부터 100개씩, 이미 받은 줄을 빼고 이어서 받음
    (통계 사이트의 줄 목록(paths)은 200개가 넘으면 이어 받을 때 몇 줄이 빠지는 버그가 있어 안 씀: 이름순으로 주면서 번호로 이어 줌)"""
    out, seen = {}, []
    while True:
        d = get('stats/hits', start=start, end=end, limit=100, exclude_paths=','.join(map(str, seen)))
        L = d['hits'] or []
        for h in L:
            m = APT.fullmatch(h['path'])
            if h['event'] and m:
                k = OLD.get(m[1].strip(), m[1].strip())
                out[k] = out.get(k, 0) + h['count']
        seen += [h['path_id'] for h in L]
        if not d['more'] or not L:
            return out, len(seen)


def read(f, empty):
    try:
        with open(f, encoding='utf-8') as h:
            return json.load(h)
    except FileNotFoundError:
        return empty


def save(new, now):
    """new = 지금 순위, now = 한국 시간. 하루 전 순위 = 18~36시간 전에 받은 것 가운데 24시간 전에 가장 가까운 것. 없으면 was를 안 적음"""
    t, old = f'{now:%Y%m%d%H%M}', read(OUT, {})
    ago = lambda s: (now.replace(tzinfo=None) - datetime.datetime.strptime(s, '%Y%m%d%H%M')).total_seconds() / 3600
    log = [[s, [[OLD.get(k, k), no] for k, no in L]] for s, L in read(LOG, []) if 0 < ago(s) < 48]
    was = min((q for q in log if 18 <= ago(q[0]) <= 36), key=lambda q: abs(ago(q[0]) - 24), default=None)
    out = {'at': t[:8] if new != old.get('names') else old['at'], 't': t, 'names': new}
    if was:
        out['was'] = {'t': was[0], 'names': was[1]}
    for f, d in ((OUT, out), (LOG, log + [[t, new]])):
        with open(f, 'w', encoding='utf-8') as h:
            json.dump(d, h, ensure_ascii=False)
            h.write('\n')


def main():
    if not KEY:
        print('열쇠(GOATCOUNTER_KEY)가 아직 없어서 건너뜀')
        return 0
    end = datetime.datetime.now(datetime.timezone.utc).replace(minute=0, second=0, microsecond=0) + datetime.timedelta(hours=1)
    start = end - datetime.timedelta(days=DAYS)
    try:
        N, lines = people(f'{start:%Y-%m-%dT%H:%M:%SZ}', f'{end:%Y-%m-%dT%H:%M:%SZ}')
    except Exception as e:
        code = getattr(e, 'code', '')
        print('못 받음(지난 순위 유지)', type(e).__name__, code, '→ 열쇠가 틀렸거나 통계 읽기 권한이 없음' if code in (401, 403) else '')
        return MISS
    L = sorted((k for k in N if N[k] >= LEAST), key=lambda k: (-N[k], k))
    new = [[k, 1 + sum(N[q] > N[k] for q in L)] for k in L]
    print('통계 줄', lines, '· 아파트', len(N), '· 순위에 든 곳', len(new))
    save(new, datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))))
    print('저장')
    return 0


if __name__ == '__main__':
    sys.exit(main())
