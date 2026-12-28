# 시험용(합치기 전에 지움): 중계 서버의 답을 45분 동안 10초마다 받아 바뀐 줄만 찍음. 비밀값은 쓰지 않음
import json, time, urllib.request
U, seen, t0 = 'https://yangju-rail.yangju3d.workers.dev/', {}, time.time()
while time.time() - t0 < 45 * 60:
    try:
        d = json.loads(urllib.request.urlopen(urllib.request.Request(U, headers={'User-Agent': 'Mozilla/5.0', 'Origin': 'https://bangkoke-git.github.io'}), timeout=20).read())
        for a in d['t']:
            if seen.get(a[0]) != a[1:6]:
                seen[a[0]] = a[1:6]
                print('EV', d['now'], d['at'], json.dumps(a, ensure_ascii=False), flush=True)
        if not d['ok']:
            print('NO', d['now'], d['why'], flush=True)
    except Exception as e:
        print('ERR', type(e).__name__, flush=True)
    time.sleep(10)
