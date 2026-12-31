#!/usr/bin/env python3
"""실시간 지하철·광역버스·전기차 충전기·응급실의 하루 조회 횟수를 다 썼는지 중계 서버에 물어, 다 썼으면 하루에 한 번만 실패로 끝냄 → GitHub가 사용자에게 메일을 보냄(2026-12-28 사용자 "api 다 쓰면 메일").
메일 제목은 '일의 이름'(cap_*.yml의 name)이라 제목만 봐도 무엇인지 알 수 있음. python3 cap.py rail | bus | ev | er. 메일이 잘 오는지 볼 때는 TEST=1"""
import hashlib, json, os, sys, urllib.request
W = {'rail': ('지하철', [('https://yangju-rail.yangju3d.workers.dev/c?', '열차 위치')]), 'bus': ('버스', [('https://yangju-bus.yangju3d.workers.dev/c?i=' + k + '&', t) for k, t in (('l', '광역버스 위치'), ('a', '광역버스 정류장 도착'), ('cl', '시내버스 위치'), ('ca', '시내버스 정류장 도착'), ('nl', '버스 위치'), ('na', '버스 정류장 도착'))]),
     'ev': ('전기차 충전기', [('https://yangju-live.yangju3d.workers.dev/c?i=e&', '충전기 빈자리')]), 'er': ('응급실', [('https://yangju-live.yangju3d.workers.dev/c?i=h&', '응급실 빈 병상')])}
nm, L = W[sys.argv[1]]
if os.environ.get('TEST'):
    print(f'::error::[시험] 이 메일은 시험이에요. {nm} 하루 조회 횟수를 다 쓴 날에는 이런 메일이 한 번 와요.')
    sys.exit(1)
key, near, new = hashlib.sha256((os.environ.get('CLOUDFLARE_API_TOKEN', '').strip() + 'cap').encode()).hexdigest(), [], []
for u, what in L:
    try:
        with urllib.request.urlopen(urllib.request.Request(u + 'tell=1', headers={'User-Agent': 'Mozilla/5.0', 'Origin': 'https://bangkoke-git.github.io', 'X-Key': key}), timeout=30) as f:
            d = json.load(f)
    except (OSError, ValueError) as e:   # 서버가 잠깐 답이 없으면 다음 차례에
        print(what, '못 물어봄', type(e).__name__, getattr(e, 'code', ''))
        continue
    print(what, d)
    if d.get('full') and not d.get('told'):
        (near if '?i=n' in u else new).append(f"{what} {d['n']:,}번")
if near and not new:   # 버스: 하루 9,500번을 넘김(worker.js의 RICH). 지도는 그대로 되고 덜 자주 새로 고침
    print(f"::error::{nm} 하루 조회 횟수가 500번 남았어요({', '.join(near)}). 지도에는 계속 나오고, 내일 0시까지 새로 고치는 간격만 조금 길어져요.")
    sys.exit(1)
if new:
    print(f"""::error::{nm} 실시간 정보의 하루 조회 횟수를 다 썼어요({', '.join(new)}). {"지도에서는 내일 0시까지 숫자만 숨기고 자리와 전화번호는 그대로 보여요." if sys.argv[1] in ('ev', 'er') else f"지도에서는 내일 0시까지 '{nm} 실시간 정보를 다 썼다'고 나와요."}""")
    sys.exit(1)
