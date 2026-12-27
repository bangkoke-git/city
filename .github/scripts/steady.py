#!/usr/bin/env python3
"""자동 갱신을 튼튼하게 돌리는 틀: steady.py <이름> <며칠> <몇 분> <명령 …>   (이름 = 그 일을 돌리는 .github/workflows/<이름>.yml)
정부 서버는 GitHub 컴퓨터의 주소에 따라 아예 연결이 안 되는 때가 있음(2026-12-22~24에 71번 가운데 10번). 같은 컴퓨터에서 다시 물어도 소용없으므로
못 받으면(끝 번호 75·76, 연결 오류, <몇 분> 넘김) 지난 값을 둔 채 정상으로 끝내고, 3분·10분 쉬었다가 새 컴퓨터에서 두 번까지 더 받음(try)
메일이 가는 때(alert에 알릴 글을 내보내 마지막 단계가 실패로 끝남. 같은 일로는 7일에 한 번):
- 자료 전체를 <며칠> 동안 한 번도 못 받음. 세 번 다 못 받으면 .github/miss/<이름>에 처음 못 받은 날을 적고, 한 번이라도 받으면 지움
- 같은 단지(학교·공사장)만 LONG일 동안 계속 빠짐. 스크립트가 report()로 알려 준 이름을 .github/miss/<이름>.json에 {이름: [처음 빠진 날, 알린 날]}로 적고, 받으면 지움
- 스크립트 고장: 기다려도 낫지 않으므로 바로. 1분 뒤 한 번 더 돌려도 고장일 때만. 알린 날은 .github/miss/<이름>.bug, 고쳐지면 지움
메일은 새로 시작한 차례(try 1)에서만(다시 맡긴 차례는 GitHub 로봇이 시작한 것이라 메일이 안 감)
main이 아닌 브랜치의 시험은 기록을 남기지 않고 실패로도 끝나지 않음
"""
import datetime, json, os, re, subprocess, sys, tempfile, time, urllib.request

MISS, PART = 75, 76   # 자료를 못 받았다는 끝 번호(전체, 일부). 스크립트마다 sys.exit(main())으로 알려 줌
WAIT = {2: 180, 3: 600}
AGAIN, LONG = 7, 7
NET = re.compile(r'(?:[\w.]+\.)?(ApiError|No|URLError|HTTPError|Timeout\w*|timeout|Connection\w*Error|RemoteDisconnected|IncompleteRead|BadStatusLine|SSL\w*Error|gaierror)(:|$)')   # 잡지 못한 연결 오류는 고장이 아니라 '못 받음'


def report(miss, skip=()):
    """이번에 빠진 단지 이름들. skip = 이번에는 물어보지 않은 곳(적어 둔 날짜를 그대로 둠)"""
    if os.environ.get('MISS_LIST'):
        with open(os.environ['MISS_LIST'], 'w', encoding='utf-8') as f:
            json.dump([sorted(set(miss)), sorted(set(skip))], f, ensure_ascii=False)


def run(cmd, minutes, lst):
    """(끝 번호, 빠진 곳 [이름들, 안 물어본 곳들] 또는 None)"""
    if os.path.exists(lst):
        os.remove(lst)
    env = {**{k: v for k, v in os.environ.items() if k != 'GH_TOKEN'}, 'MISS_LIST': lst}
    try:
        r = subprocess.run(cmd, timeout=minutes * 60, env=env, stderr=subprocess.PIPE, text=True, errors='replace')
    except subprocess.TimeoutExpired:
        print(f'{minutes}분이 지나 멈춤')
        return MISS, None
    print(r.stderr, end='', file=sys.stderr, flush=True)
    code = r.returncode
    if code not in (0, MISS, PART) and NET.match((r.stderr.strip().splitlines() or [''])[-1]):
        code = MISS
    try:
        with open(lst, encoding='utf-8') as f:
            return code, json.load(f)
    except FileNotFoundError:
        return code, None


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


def read(p):
    try:
        with open(p, encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return ''


def write(p, t):
    """빈 글이면 파일을 지움"""
    if t:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(t)
    elif os.path.exists(p):
        os.remove(p)


def age(day, today):
    return (today - datetime.date.fromisoformat(day)).days


def places(old, got, add, mail, today):
    """({이름: [처음 빠진 날, 알린 날]}, 알릴 이름들). add = 새로 빠진 곳도 적을 차례인지(다시 받을 차례가 남았으면 아직)"""
    miss, skip = got
    new = {k: v for k, v in old.items() if k in miss or k in skip}
    if add:
        new.update({k: [str(today)] for k in miss if k not in new})
    late = [k for k in new if k in miss and age(new[k][0], today) >= LONG]
    if not mail or all(new[k][1:] and age(new[k][1], today) < AGAIN for k in late):
        return new, []
    new.update({k: [new[k][0], str(today)] for k in late})
    return new, late


def main(name, days, minutes, cmd):
    n, on_main, note = int(os.environ.get('TRY') or 1), os.environ.get('GITHUB_REF') == 'refs/heads/main', f'.github/miss/{name}'
    what = os.environ.get('GITHUB_WORKFLOW', name).replace(' 받아 오기', '')
    lst = os.path.join(tempfile.gettempdir(), f'miss_{name}.json')
    time.sleep(WAIT.get(n, 0))
    start = time.time()
    code, got = run(cmd, minutes, lst)
    if code not in (0, MISS, PART) and n == 1:
        print(f'★ 스크립트 오류(끝 번호 {code}), 1분 뒤 한 번 더', flush=True)
        time.sleep(60)
        code, got = run(cmd, max(1, minutes - (time.time() - start) / 60), lst)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    bug, say = code not in (0, MISS, PART), []
    if bug:
        print(f'★ 스크립트 오류(끝 번호 {code}, 지난 값 유지)')
        told = read(note + '.bug').strip()
        if on_main and n == 1 and not (told and age(told, today) < AGAIN):
            say.append(f'{what}: 받는 프로그램이 고장 났습니다(끝 번호 {code}).')
            write(note + '.bug', f'{today}\n')
    else:
        if code:
            print('자료를 다 받지 못함(못 받은 것은 지난 값 유지)')
            if n < 3:
                next_try(name, n + 1)
        if not on_main:
            return
        write(note + '.bug', '')
        if got:
            old = json.loads(read(note + '.json') or '{}')
            new, late = places(old, got, code == 0 or n == 3, n == 1, today)
            write(note + '.json', '{\n' + ',\n'.join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v)}' for k, v in sorted(new.items())) + '\n}\n' if new else '')
            if late:
                say.append(f'{what}: {len(late)}곳을 {LONG}일 넘게 받지 못했습니다({", ".join(late[:10])}{" 등" if len(late) > 10 else ""}).')
        since, *told = read(note).split() or ['']   # 처음 못 받은 날, 마지막으로 알린 날
        if code != MISS:
            if since:
                print('다시 받아짐')
            write(note, '')
        elif since or n == 3:
            since = since or str(today)
            if n == 1 and age(since, today) >= days and not (told and age(told[0], today) < AGAIN):
                told = [str(today)]
                say.append(f'{what}: {since}부터 한 번도 다 받지 못했습니다.')
            write(note, '\n'.join([since, *told]) + '\n')
    if say:
        t = ' '.join(say) + ' 지도에는 지난 값이 그대로 나옵니다. 클로드에게 이 메일을 보여 주세요.'
        print('★', t)
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
            f.write(f'alert={t}\n')


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
