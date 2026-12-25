#!/usr/bin/env python3
"""자동 갱신을 튼튼하게 돌리는 틀: steady.py <이름> <며칠> <몇 분> <명령 …>   (이름 = 그 일을 돌리는 .github/workflows/<이름>.yml)
정부 서버는 GitHub 컴퓨터의 주소에 따라 아예 연결이 안 되는 때가 있음(2026-12-22~24에 71번 가운데 10번). 같은 컴퓨터에서 다시 물어도 소용없으므로:
- 못 받으면(끝 번호 75, 오류, <몇 분> 넘김) 지난 값을 둔 채 정상으로 끝내고, 3분·10분 쉬었다가 새 컴퓨터에서 두 번까지 더 받음(try)
- 세 번 다 못 받으면 .github/miss/<이름>에 처음 못 받은 날을 적고, 한 번이라도 받으면 지움
- 그 뒤 <며칠>이 지나도록 못 받으면 alert=1을 내보내 마지막 단계가 실패로 끝남 → 메일이 감(같은 일로는 7일에 한 번). 새로 시작한 차례(try 1)에서만(다시 맡긴 차례는 GitHub 로봇이 시작한 것이라 메일이 안 감)
main이 아닌 브랜치의 시험은 기록을 남기지 않고 실패로도 끝나지 않음
"""
import datetime, json, os, subprocess, sys, time, urllib.request

MISS = 75   # 자료를 못 받았다는 끝 번호. 스크립트마다 sys.exit(main())으로 알려 줌
WAIT = {2: 180, 3: 600}
AGAIN = 7


def run(cmd, minutes):
    try:
        return subprocess.run(cmd, timeout=minutes * 60, env={k: v for k, v in os.environ.items() if k != 'GH_TOKEN'}).returncode
    except subprocess.TimeoutExpired:
        print(f'{minutes}분이 지나 멈춤')
        return MISS


def next_try(name, n):
    """같은 일을 새 컴퓨터에서 한 번 더"""
    e = os.environ
    rq = urllib.request.Request(f"{e['GITHUB_API_URL']}/repos/{e['GITHUB_REPOSITORY']}/actions/workflows/{name}.yml/dispatches", method='POST',
                                data=json.dumps({'ref': e['GITHUB_REF_NAME'], 'inputs': {'try': str(n), **({'past': e['PAST']} if e.get('PAST') else {})}}).encode(),
                                headers={'Authorization': 'Bearer ' + e['GH_TOKEN'], 'Accept': 'application/vnd.github+json'})
    try:
        urllib.request.urlopen(rq, timeout=30).close()
        print(f'새 컴퓨터에서 다시 받음({n}번째)')
    except Exception as x:
        print('다시 받기를 못 맡김, 다음 정기 차례에:', type(x).__name__)


def main(name, days, minutes, cmd):
    n, on_main, note = int(os.environ.get('TRY') or 1), os.environ.get('GITHUB_REF') == 'refs/heads/main', f'.github/miss/{name}'
    time.sleep(WAIT.get(n, 0))
    code = run(cmd, minutes)
    if code == 0:
        if on_main and os.path.exists(note):
            os.remove(note)
            print('다시 받아짐')
        return
    print('자료를 다 받지 못함(못 받은 것은 지난 값 유지)' if code == MISS else f'★ 스크립트 오류(끝 번호 {code}, 지난 값 유지)')
    if n < 3:
        next_try(name, n + 1)
    if not on_main:
        return
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    try:
        with open(note, encoding='utf-8') as f:
            since, *told = [datetime.date.fromisoformat(x) for x in f.read().split()]   # 처음 못 받은 날, 마지막으로 알린 날
    except FileNotFoundError:
        since, told = None, []
    if since is None and n < 3:
        return
    since = since or today
    if n == 1 and (today - since).days >= days and not (told and (today - told[0]).days < AGAIN):
        told = [today]
        print(f'★ {since}부터 계속 못 받음')
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write('alert=1\n')
    with open(note, 'w', encoding='utf-8') as f:
        f.write('\n'.join(map(str, [since, *told])) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
