#!/usr/bin/env python3
"""아파트 단지별 거주 인구 받아 오기 (매달 초 확인, GitHub Actions) → okjeong/pop.json
자료: 행정안전부 '법정동별(행정동 통반단위) 주민등록 인구 및 세대현황'(공공데이터포털). 인증키는 GitHub Secrets의 DATA_GO_KR_KEY 에만 있음.
- 단지 인구 = 그 단지 통의 인구를 더한 값. 단지와 통 짝은 pop_map.json {"지도 이름표 글자": ["법정동 행정동", 통, …]}
- 통에 다른 집이 섞여 세대수가 단지보다 5% 넘게 많으면 세대수 비율로 나누고 '약'(1)을 붙임
- 새 아파트는 할 일 없음: fee_map.json에 이어 fee.json에 세대수가 생긴 단지 가운데 아직 통이 없는 단지는, 새로 생긴 통과 세대수가 맞고
  맞는 짝이 하나뿐이며 두 달 이어서 같으면 저절로 이음(pop_state.json의 auto). 잘못 이어졌으면 pop_map.json에 바른 줄을 적으면 그것이 먼저
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import datetime, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, STATE = 'okjeong/pop.json', os.path.join(HERE, 'pop_state.json')
DONG = {'옥정동': '4163011400', '덕계동': '4163011600', '회정동': '4163011700', '고암동': '4163011500', '덕정동': '4163011000', '율정동': '4163011300', '회암동': '4163011200'}
norm = lambda t: ''.join(t.split())


def load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def fetch(cd, ym, page):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key:
        raise SystemExit('인증키(DATA_GO_KR_KEY)가 없음')
    key = key if '%' in key else urllib.parse.quote(key, safe='')
    q = urllib.parse.urlencode(dict(stdgCd=cd, srchFrYm=ym, srchToYm=ym, lv=4, regSeCd=1, type='JSON', numOfRows=100, pageNo=page))
    why = ''
    for n in range(4):
        if n:
            time.sleep(3 * n)
        try:
            with urllib.request.urlopen(f'https://apis.data.go.kr/1741000/stdgPpltnHhStus/selectStdgPpltnHhStus?serviceKey={key}&{q}', timeout=20) as r:
                j = json.loads(r.read().decode('utf-8', 'replace'))
            j = j.get('Response') or j.get('response') or j
            it = (j.get('items') or {}).get('item') or []
            return [it] if isinstance(it, dict) else it
        except Exception as e:   # 주소가 섞일 수 있어 종류만 적음
            why = type(e).__name__
    raise ConnectionError(why)


def tongs(ym):
    """{'법정동 행정동': {통: [인구, 세대수]}} — 통이 아직 안 정해진 줄은 뺌"""
    T = {}
    for name, cd in DONG.items():
        page = 1
        while True:
            it = fetch(cd, ym, page)
            for x in it:
                if str(x.get('tong') or '').isdigit():
                    a = T.setdefault(f"{x['stdgNm']} {x['dongNm']}", {}).setdefault(int(x['tong']), [0, 0])
                    a[0] += int(x['totNmprCnt'] or 0); a[1] += int(x['hhCnt'] or 0)
            if len(it) < 100:
                break
            page += 1
    return T


def runs(new, longest=6):
    """새 통 가운데 번호가 이어지는 묶음 전부. 끝까지 이어진 가장 긴 묶음에는 True"""
    for g, ts in new.items():
        ts = sorted(ts)
        for i in range(len(ts)):
            for j in range(i, min(len(ts), i + longest)):
                if ts[j] - ts[i] != j - i:
                    break
                yield (g, *ts[i:j + 1]), (ts[i] - 1 not in ts and ts[j] + 1 not in ts)


def match(T, new, homes):
    """새 통 묶음과 세대수가 맞는 새 단지. 서로 하나뿐일 때만. 임대 단지는 전입신고한 집이 적을 수 있어 둘째 판은 넓게 보되 새 통 전체일 때만"""
    found = {}
    for lo, whole in ((0.9, False), (0.55, True)):
        C = []
        for r, full in runs(new):
            if any(set(r[1:]) & set(f[1:]) and f[0] == r[0] for f in found.values()) or (whole and not full):
                continue
            h = sum(T[r[0]][t][1] for t in r[1:])
            C += [(n, r) for n, hh in homes.items() if n not in found and lo <= h / hh <= 1.03]
        for n, r in C:
            clash = [1 for m, q in C if (m, q) != (n, r) and (m == n or (q[0] == r[0] and set(q[1:]) & set(r[1:])))]
            if not clash:
                found[n] = list(r)
    return found


def people(T, r, hh, name):
    try:
        v = [T[r[0]][t] for t in r[1:]]
    except KeyError:
        return None
    p, h = sum(a[0] for a in v), sum(a[1] for a in v)
    if not p or not h or (hh and not 0.4 <= h / hh <= 1.6):   # 통이 다시 나뉘었을 때 등
        print(f'짝이 안 맞음: {name} 통 세대수 {h}, 단지 세대수 {hh}')
        return None
    return [round(p * hh / h), 1, h] if hh and h > hh * 1.05 else [p, 0, h]


def build(T, ym, old, state, pmap, fee):
    hh = {norm(k): v['hh'] for k, v in fee.items() if v.get('hh') and not v.get('note')}   # note: 여러 단지를 합친 숫자
    fixed = {norm(k) for k in pmap}
    auto = {k: v for k, v in state.get('auto', {}).items() if norm(k) not in fixed}
    used = {(r[0], t) for r in [*pmap.values(), *auto.values()] for t in r[1:]}
    seen = state.get('seen') or {g: sorted(ts) for g, ts in T.items()}   # 처음 돌 때 있던 통은 옛 동네 것으로 봄
    new = {g: [t for t in ts if t not in seen.get(g, []) and (g, t) not in used] for g, ts in T.items()}
    homes = {k: v['hh'] for k, v in fee.items() if norm(k) in hh and norm(k) not in fixed and k not in auto}
    cand = match(T, new, homes)
    for n, r in cand.items():
        if state.get('cand', {}).get(n) == r:
            auto[n] = r
            print('새로 이음:', n, r)
        else:
            print('다음 달에도 같으면 이음:', n, r)
    names = {}
    for n, r in {**auto, **pmap}.items():
        v, o = people(T, r, hh.get(norm(n)), n), old.get('names', {}).get(n)
        if v and o and v[2] < o[2] * 0.85:   # 통이 나뉘어 한꺼번에 줄어든 것 → 지난 값 그대로, 사람이 확인
            print(f'한꺼번에 줄어 지난 값을 둠: {n} 세대수 {o[2]} → {v[2]}')
            v = o
        if v or o:
            names[n] = v or o
    return {'ym': ym, 'names': names}, {'seen': seen, 'auto': auto, 'cand': {n: r for n, r in cand.items() if n not in auto}}


def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('],"', '],\n"') + '\n')


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    ym = (now.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y%m')
    if os.environ.get('GITHUB_REF_NAME', '').startswith('claude/'):   # 옛 아파트 통 번호 확인용(작업 가지에서만, 합치기 전에 뺌)
        for k in ('덕계동', '회정동'):
            DONG_ = {k: DONG[k]}; keep = dict(DONG); DONG.clear(); DONG.update(DONG_); T = tongs(ym); DONG.clear(); DONG.update(keep)
            for g, v in T.items(): print(g, ' '.join(f'{t}통:{a[1]}세대' for t, a in sorted(v.items())))
        return
    old, state = load(OUT, {}), load(STATE, {})
    pmap, fee = load(os.path.join(HERE, 'pop_map.json'), {}), load('okjeong/fee.json', {})
    if old.get('ym') == ym and all(n in old['names'] for n in pmap):
        print('이미 받은 달'); return
    try:
        T = tongs(ym)
    except ConnectionError as e:
        print('정부 서버에 연결이 안 됨, 다음 차례에 다시:', e); return
    if sum(len(v) for v in T.values()) < 80:
        print('아직 새 달 자료가 없음'); return
    pop, st = build(T, ym, old, state, pmap, fee)
    if old.get('ym') == ym:   # 같은 달에 다시 받은 것은 '두 달 이어서'로 세지 않음
        st['auto'], st['cand'] = state.get('auto', {}), state.get('cand', {})
        pop['names'] = {n: v for n, v in pop['names'].items() if n in pmap or n in st['auto']}
    save(OUT, pop); save(STATE, st)
    print(ym, len(pop['names']), '단지')


if __name__ == '__main__':
    main()
