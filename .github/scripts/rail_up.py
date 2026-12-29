#!/usr/bin/env python3
"""1호선 실시간 열차 중계 서버(.github/rail/worker.js)를 Cloudflare에 올리고 켬 → https://yangju-rail.<공개 주소 이름>.workers.dev. GitHub Actions(rail_up.yml)에서만 돌림. 광역버스 서버(bus_up.py)도 여기의 up()을 씀.
비밀값(SEOUL_SUBWAY_KEY, CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID)은 찍지 않음. 끝에 지도와 같은 자리(Origin)로 한 번 물어 답을 확인하고, 다른 자리에서는 막히는지도 봄."""
import hashlib, json, os, secrets, sys, time, urllib.error, urllib.request
E = lambda k: os.environ.get(k, '').strip()
S, G, T, A = E('SEOUL_SUBWAY_KEY'), E('DATA_GO_KR_KEY'), E('CLOUDFLARE_API_TOKEN'), E('CLOUDFLARE_ACCOUNT_ID')
HERE = os.path.dirname(os.path.abspath(__file__))
CK = hashlib.sha256((T + 'cap').encode()).hexdigest()   # 하루 횟수를 묻는 열쇠(cap.py와 같은 셈)


def hide(s):
    for k in (S, G, T, A, CK):
        s = s.replace(k, '***') if k else s
    return s


def cf(m, p, body=None, ctype='application/json'):
    r = urllib.request.Request('https://api.cloudflare.com/client/v4' + p, method=m, data=body, headers={'Authorization': 'Bearer ' + T, **({'Content-Type': ctype} if body else {})})
    try:
        with urllib.request.urlopen(r, timeout=40) as f:
            return f.status, json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}


err = lambda d: [(e.get('code'), hide(str(e.get('message')))[:200]) for e in d.get('errors') or []]


def ask(url, origin):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Origin': origin}), timeout=30) as f:
            return f.status, f.headers.get('Access-Control-Allow-Origin'), f.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, None, ''
    except OSError as e:
        return type(e).__name__, None, ''


def up(NAME, js, key, bind, cls, paths):
    """NAME 서버를 올림. key = 자료 열쇠, bind·cls = Durable Object 이름, paths = 끝에 물어볼 주소들"""
    if not (key and T and A):
        sys.exit('비밀값이 없음')
    c, d = cf('GET', f'/accounts/{A}/workers/subdomain')
    sub = (d.get('result') or {}).get('subdomain')
    if not sub:
        sys.exit(f'공개 주소 이름을 못 읽음 {c} {err(d)}')
    c, d = cf('GET', f'/accounts/{A}/workers/scripts')
    old = next((x for x in d.get('result') or [] if x.get('id') == NAME), None)
    meta = {'main_module': 'worker.js', 'compatibility_date': '2026-12-01', 'bindings': [{'type': 'secret_text', 'name': 'K', 'text': key}, {'type': 'secret_text', 'name': 'C', 'text': CK}, {'type': 'durable_object_namespace', 'name': bind, 'class_name': cls}]}
    if not (old and old.get('migration_tag')):
        meta['migrations'] = {'new_tag': 'v1', 'new_sqlite_classes': [cls]}   # 처음 올릴 때만
    b = 'b' + secrets.token_hex(12)
    body = (f'--{b}\r\nContent-Disposition: form-data; name="metadata"; filename="metadata.json"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="worker.js"; filename="worker.js"\r\nContent-Type: application/javascript+module\r\n\r\n{js}\r\n--{b}--\r\n').encode()
    c, d = cf('PUT', f'/accounts/{A}/workers/scripts/{NAME}', body, f'multipart/form-data; boundary={b}')
    print('올리기', '고침' if old else '처음', c, err(d))
    if not d.get('success'):
        sys.exit(1)
    c, d = cf('POST', f'/accounts/{A}/workers/scripts/{NAME}/subdomain', b'{"enabled":true,"previews_enabled":false}')
    print('주소 켜기', c, err(d))
    url, good = f'https://{NAME}.{sub}.workers.dev/', 0
    for _ in range(12):   # 올린 바로 뒤 20초쯤은 404·500이 나옴
        time.sleep(8)
        c, o, t = ask(url + paths[0], 'https://bangkoke-git.github.io')
        print('지도에서 물은 답', c, o, hide(t)[:1500])
        if c == 200:
            good += 1
            if good == 3:
                break
    for p in paths:
        for _ in range(4):   # 새 코드가 퍼지는 동안에는 가끔 404가 섞임
            c, o, t = ask(url + p, 'https://bangkoke-git.github.io')
            if c == 200:
                break
            time.sleep(8)
        print('/' + p, c, hide(t)[:1200])
        good = good if c == 200 else 0
    c, o, _ = ask(url + paths[0], 'https://example.com')
    print('다른 자리에서 물으면', c, o)
    if not good or c != 403:
        sys.exit(1)


if __name__ == '__main__':
    up('yangju-rail', open(os.path.join(HERE, '../rail/worker.js'), encoding='utf-8').read(), S, 'RAIL', 'Rail', ['?s=1'])
