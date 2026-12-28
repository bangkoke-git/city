#!/usr/bin/env python3
"""1호선 실시간 열차 중계 서버(.github/rail/worker.js)를 Cloudflare에 올리고 켬 → https://yangju-rail.<공개 주소 이름>.workers.dev. GitHub Actions(rail_up.yml)에서만 돌림.
비밀값(SEOUL_SUBWAY_KEY, CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID)은 찍지 않음. 끝에 지도와 같은 자리(Origin)로 한 번 물어 답을 확인하고, 다른 자리에서는 막히는지도 봄."""
import json, os, secrets, sys, time, urllib.error, urllib.request
E = lambda k: os.environ.get(k, '').strip()
S, T, A = E('SEOUL_SUBWAY_KEY'), E('CLOUDFLARE_API_TOKEN'), E('CLOUDFLARE_ACCOUNT_ID')
NAME, HERE = 'yangju-rail', os.path.dirname(os.path.abspath(__file__))


def hide(s):
    for k in (S, T, A):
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


def main():
    if not (S and T and A):
        sys.exit('비밀값이 없음')
    c, d = cf('GET', f'/accounts/{A}/workers/subdomain')
    sub = (d.get('result') or {}).get('subdomain')
    if not sub:
        sys.exit(f'공개 주소 이름을 못 읽음 {c} {err(d)}')
    c, d = cf('GET', f'/accounts/{A}/workers/scripts')
    old = next((x for x in d.get('result') or [] if x.get('id') == NAME), None)
    meta = {'main_module': 'worker.js', 'compatibility_date': '2026-12-01', 'bindings': [{'type': 'secret_text', 'name': 'K', 'text': S}, {'type': 'durable_object_namespace', 'name': 'RAIL', 'class_name': 'Rail'}]}
    if not (old and old.get('migration_tag')):
        meta['migrations'] = {'new_tag': 'v1', 'new_sqlite_classes': ['Rail']}   # 처음 올릴 때만
    js, b = open(os.path.join(HERE, '../rail/worker.js'), encoding='utf-8').read(), 'b' + secrets.token_hex(12)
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
        c, o, t = ask(url, 'https://bangkoke-git.github.io')
        print('지도에서 물은 답', c, o, hide(t)[:1500])
        if c == 200:
            good += 1
            if good == 3:
                break
    c, o, _ = ask(url, 'https://example.com')
    print('다른 자리에서 물으면', c, o)
    if not good or c != 403:
        sys.exit(1)


main()
