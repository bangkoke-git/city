# Cloudflare 중계 서버 시험(시험용, main에 합치지 않음). 시험 서버를 올려 보고 끝나면 지움. 키, 계정, 주소는 찍지 않음
import json, os, time, urllib.request, urllib.error, secrets
E = lambda k: os.environ.get(k, '').strip()
S, T, A = E('SEOUL_SUBWAY_KEY'), E('CLOUDFLARE_API_TOKEN'), E('CLOUDFLARE_ACCOUNT_ID')
print('있음:', bool(S), bool(T), bool(A), '/ 계정 ID 모양', len(A) == 32 and all(c in '0123456789abcdef' for c in A))
def hide(s):
    for k in (S, T, A): s = s.replace(k, '***') if k else s
    return s
def cf(m, p, body=None, ctype='application/json'):
    r = urllib.request.Request('https://api.cloudflare.com/client/v4' + p, method=m, data=body, headers={'Authorization': 'Bearer ' + T, **({'Content-Type': ctype} if body else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as f: return f.status, json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        try: return e.code, json.loads(e.read())
        except Exception: return e.code, {}
    except Exception as e: return type(e).__name__, {}
def err(d): return [(e.get('code'), hide(str(e.get('message')))[:200]) for e in d.get('errors') or []]
for p in ('/user/tokens/verify', f'/accounts/{A}/tokens/verify'):
    c, d = cf('GET', p); print('토큰 확인', 'user' if 'user' in p else 'account', c, (d.get('result') or {}).get('status'), err(d))
c, d = cf('GET', f'/accounts/{A}/workers/scripts'); print('서버 목록', c, '개수', len(d.get('result') or []), err(d))
c, d = cf('GET', f'/accounts/{A}/workers/subdomain'); sub = (d.get('result') or {}).get('subdomain'); print('공개 주소 이름 있음', c, bool(sub), 'yangju3d임', sub == 'yangju3d', err(d))
if not sub: raise SystemExit('여기서 멈춤')
N = 'rail-test-' + secrets.token_hex(3); G = secrets.token_hex(16)
JS = '''import { DurableObject } from "cloudflare:workers";
async function ask(env) {
  const t = Date.now();
  try {
    const r = await fetch("http://swopenapi.seoul.go.kr/api/subway/" + env.K + "/json/realtimePosition/0/200/" + encodeURIComponent("1호선"));
    const x = await r.text(); let d = {}; try { d = JSON.parse(x) } catch (e) {}
    const L = d.realtimePositionList || [];
    return { http: r.status, bytes: x.length, code: (d.errorMessage || d).code, trains: L.length, north: L.filter(a => ["양주", "덕계", "덕정", "지행"].includes(a.statnNm)).map(a => [a.statnNm, a.trainSttus, a.statnTnm, a.recptnDt]), ms: Date.now() - t };
  } catch (e) { return { fail: e.name, ms: Date.now() - t } }
}
export class Hub extends DurableObject { async go() { return ask(this.env) } }
export default { async fetch(q, env) {
  if (new URL(q.url).searchParams.get("g") !== env.G) return new Response("no", { status: 403 });
  const h = env.HUB.get(env.HUB.idFromName("a"), { locationHint: "apac" });
  let hub; try { hub = await h.go() } catch (e) { hub = { fail: "DO " + e.name } }
  return Response.json({ colo: q.cf && q.cf.colo, direct: await ask(env), hub });
} };'''
meta = {'main_module': 'w.js', 'compatibility_date': '2026-12-01', 'migrations': {'new_tag': 'v1', 'new_sqlite_classes': ['Hub']},
        'bindings': [{'type': 'secret_text', 'name': 'K', 'text': S}, {'type': 'secret_text', 'name': 'G', 'text': G}, {'type': 'durable_object_namespace', 'name': 'HUB', 'class_name': 'Hub'}]}
b = 'b' + secrets.token_hex(12)
body = (f'--{b}\r\nContent-Disposition: form-data; name="metadata"; filename="metadata.json"\r\nContent-Type: application/json\r\n\r\n{json.dumps(meta)}\r\n'
        f'--{b}\r\nContent-Disposition: form-data; name="w.js"; filename="w.js"\r\nContent-Type: application/javascript+module\r\n\r\n{JS}\r\n--{b}--\r\n').encode()
try:
    c, d = cf('PUT', f'/accounts/{A}/workers/scripts/{N}', body, f'multipart/form-data; boundary={b}'); print('올리기', c, err(d))
    if d.get('success'):
        c, d = cf('POST', f'/accounts/{A}/workers/scripts/{N}/subdomain', b'{"enabled":true}'); print('주소 켜기', c, err(d))
        ok = 0
        for i in range(12):
            time.sleep(8)
            try:
                with urllib.request.urlopen(urllib.request.Request(f'https://{N}.{sub}.workers.dev/?g={G}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=40) as f: print('답', hide(f.read().decode())[:1500]); ok += 1
            except urllib.error.HTTPError as e: print('답 HTTP', e.code)
            except Exception as e: print('답', type(e).__name__)
            if ok == 2: break
finally:
    c, d = cf('DELETE', f'/accounts/{A}/workers/scripts/{N}?force=true'); print('시험 서버 지우기', c, err(d))
    c, d = cf('GET', f'/accounts/{A}/workers/scripts'); print('남은 시험 서버', sum(x.get('id') == N for x in d.get('result') or []))
