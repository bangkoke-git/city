#!/usr/bin/env python3
"""아파트 단지별 거주 인구 받아 오기 (매달 초 확인, GitHub Actions) → okjeong/pop.json
자료: 행정안전부 '법정동별(행정동 통반단위) 주민등록 인구 및 세대현황'(공공데이터포털). 인증키는 GitHub Secrets의 DATA_GO_KR_KEY 에만 있음.
- 나이대 = 같은 통의 '성/연령별 주민등록 인구수'(남녀 합, 10살 단위로만 공개됨). gg는 견줄 경기도 전체. 이것만 못 받으면 인구는 그대로 저장하고 나이대는 지난 값을 둔 채 다음 차례에 다시 받음
- pre = {단지: 바로 앞 달 인구}(preYm = 그 달): 단지 창 '이번 달' 칸의 '한 달 새 몇 명'에 씀(2026-12-25). 어림한('약') 단지와 통이 바뀐 단지는 견주지 않음
- 단지 인구 = 그 단지 통의 인구를 더한 값. 단지와 통 짝은 pop_map.json {"지도 이름표 글자": ["법정동 행정동", 통, …]}
- 통에 다른 집이 섞여 세대수가 단지보다 5% 넘게 많으면 세대수 비율로 나누고 '약'(1)을 붙임
- 새 아파트는 할 일 없음: fee_map.json에 이어 fee.json에 세대수가 생긴 단지 가운데 아직 통이 없는 단지는, 새로 생긴 통과 세대수가 맞고
  맞는 짝이 하나뿐이며 두 달 이어서 같으면 저절로 이음(pop_state.json의 auto). 잘못 이어졌으면 pop_map.json에 바른 줄을 적으면 그것이 먼저
- 옛 아파트도 할 일 없음: 양주시 경로당 목록('덕정2통', 주소 '융보아파트')에서 통을 찾고, 한 해 간격으로 네 해 앞까지의 세대수가 모두 단지와 맞을 때만 이음(old_homes).
  통에 옆집이 섞였으면 반까지 골라 '2-3'(2통 3반)처럼 적음. pop_map.json에도 이렇게 적을 수 있음
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import csv, datetime, http.cookiejar, io, json, math, os, re, sys, time, urllib.parse, urllib.request

from steady import MISS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, STATE = 'okjeong/pop.json', os.path.join(HERE, 'pop_state.json')
DONG = {'옥정동': '4163011400', '덕계동': '4163011600', '회정동': '4163011700', '고암동': '4163011500', '덕정동': '4163011000', '율정동': '4163011300', '회암동': '4163011200', '고읍동': '4163010900', '만송동': '4163010700', '광사동': '4163010600', '삼숭동': '4163010800', '산북동': '4163010500'}
CLUBS = {'15161828': '경로당명', '15160676': '쉼터명칭'}   # 공공데이터포털 '경기도 양주시_경로당 정보 현황', '경기도 양주시_무더위쉼터 정보'의 파일 번호와 이름 칸
HH, AGE = 'stdgPpltnHhStus/selectStdgPpltnHhStus', 'stdgSexdAgePpltn/selectStdgSexdAgePpltn'
norm = lambda t: ''.join(t.split())


def load(p, d):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def fetch(op, cd, ym, page, lv=4):
    key = os.environ.get('DATA_GO_KR_KEY', '').strip()
    if not key:
        raise SystemExit('인증키(DATA_GO_KR_KEY)가 없음')
    key = key if '%' in key else urllib.parse.quote(key, safe='')
    q = urllib.parse.urlencode(dict(stdgCd=cd, srchFrYm=ym, srchToYm=ym, lv=lv, regSeCd=1, type='JSON', numOfRows=100, pageNo=page))
    why = ''
    for n in range(4):
        if n:
            time.sleep(3 * n)
        try:
            with urllib.request.urlopen(f'https://apis.data.go.kr/1741000/{op}?serviceKey={key}&{q}', timeout=20) as r:
                j = json.loads(r.read().decode('utf-8', 'replace'))
            j = j.get('Response') or j.get('response') or j
            it = (j.get('items') or {}).get('item') or []
            return [it] if isinstance(it, dict) else it
        except Exception as e:   # 주소가 섞일 수 있어 종류만 적음
            why = type(e).__name__
    raise ConnectionError(why)


def rows(op, ym, dongs=None):
    """통이 정해진 줄(반마다 한 줄)을 ('법정동 행정동', 통, 줄)로"""
    for cd in [DONG[d] for d in dongs or DONG]:
        page = 1
        while True:
            it = fetch(op, cd, ym, page)
            for x in it:
                if str(x.get('tong') or '').isdigit():
                    yield f"{x['stdgNm']} {x['dongNm']}", int(x['tong']), x
            if len(it) < 100:
                break
            page += 1


def tongs(ym, dongs=None):
    """{'법정동 행정동': {통: [인구, 세대수]}}와, 같은 모양으로 반마다 센 {'법정동 행정동': {'통-반': [인구, 세대수]}}"""
    T, B = {}, {}
    for g, t, x in rows(HH, ym, dongs):
        for D, k in ((T, t), (B, f"{t}-{x.get('ban') or 0}")):
            a = D.setdefault(g, {}).setdefault(k, [0, 0])
            a[0] += int(x['totNmprCnt'] or 0); a[1] += int(x['hhCnt'] or 0)
    return T, B


def bands(x):
    """한 줄의 남녀를 더해 [0~9세, 10대, 20대, …, 60대, 70세 이상]"""
    a = [0] * 8
    for d in range(11):   # 0~9세 … 90대, 100세 이상
        a[min(d, 7)] += int(x[f'male{d * 10}AgeNmprCnt'] or 0) + int(x[f'feml{d * 10}AgeNmprCnt'] or 0)
    return a


def tong_ages(ym):
    """{'법정동 행정동': {통 또는 '통-반': [0~9세, 10대, 20대, …, 60대, 70세 이상]}}"""
    A = {}
    for g, t, x in rows(AGE, ym):
        for k in (t, f"{t}-{x.get('ban') or 0}"):
            a = A.setdefault(g, {}).setdefault(k, [0] * 8)
            a[:] = map(sum, zip(a, bands(x)))
    return A


def gyeonggi(ym):
    """견줄 경기도 전체의 나이대별 인구. lv=1은 시도마다 한 줄씩 옴"""
    for x in fetch(AGE, '4100000000', ym, 1, lv=1):
        if x['stdgCd'].startswith('41'):
            return bands(x)
    raise ConnectionError('경기도 줄이 없음')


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


def city_file(no):
    """공공데이터포털에 올라온 CSV 파일 하나를 줄 목록으로"""
    ua = {'User-Agent': 'Mozilla/5.0', 'Referer': f'https://www.data.go.kr/data/{no}/fileData.do'}
    o = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    get = lambda u: o.open(urllib.request.Request(u, headers=ua), timeout=60).read()
    pk = re.search(rf"fn_fileDataDown\('{no}', '(uddi:[^']+)'", get(ua['Referer']).decode()).group(1)
    q = urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=pk, atchFileId='', fileDetailSn=1))
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?' + q).decode()).group(1)
    b = get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1')
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949')
    return list(csv.DictReader(io.StringIO(t)))


def clubs():
    """양주시 경로당 → [(법정동, 통, 이름과 주소, 경도, 위도)]. 이름이 '덕정2통'처럼 통 번호가 아니면 통 0, 자리가 안 적힌 곳은 경위도 0"""
    out = []
    for no, name in CLUBS.items():
        for x in city_file(no):
            m = re.search(r'([가-힣]{2,3})(\d+)통', x[name])
            dong, t = (m[1] + '동', int(m[2])) if m else ('', 0)
            if not m or dong in DONG:
                out.append((dong, t, norm(x[name] + x['도로명주소']), float(x['경도'] or 0), float(x['위도'] or 0)))
    return out


def hints(n, at, C):
    """단지 n(자리 at)의 통일 것 같은 {(법정동, 통)}과 근거('이름', 자리가 안 적혀 이름만 본 '이름만', '자리'). 주소에 단지 이름이 적힌 경로당(600m 안)이 먼저, 없으면 가장 가까운 경로당(130m 안).
    통 번호 없는 자기 경로당이 따로 있으면 그 통은 알 수 없으니 빈 묶음"""
    w = n.split()
    words = [k for k in (''.join(w[i:]) for i in range(len(w))) if len(k) > 4 or len(k) == 4 and not k[0].isdigit()]
    far = lambda c: math.hypot((c[3] - at[0]) * 88200, (c[4] - at[1]) * 111000)
    named = [c for c in C if any(k in c[2] for k in words) and (not c[3] or far(c) < 600)]
    near = min((c for c in C if c[1]), key=far)
    return {c[:2] for c in named or [near] if c[1] and (named or far(c) < 130)}, '자리' if not named else '이름' if all(c[3] for c in named) else '이름만'


def old_homes(homes, C, pos, M, used):
    """옛 아파트의 통 찾기. homes {이름: 세대수}, C = clubs(), pos {이름: (경도, 위도)}, M = 여러 달의 {'법정동 행정동': {통 또는 '통-반': [인구, 세대수]}}
    hints()의 통 가운데 네 해 동안 세대수가 맞는 짝이 하나뿐일 때만 이음. used = 이미 다른 단지가 쓰는 {('법정동 행정동', 통)}"""
    found = {}
    for n, hh in homes.items():
        tips, why = hints(n, pos[n], C)
        fits = lambda g, ks, hi=1.03: all(0.9 * hh <= sum(T.get(g, {}).get(k, (0, 0))[1] for k in ks) <= hi * hh for T in M)
        hit = []
        for dong in {d for d, t in tips}:
            ts = sorted(t for d, t in tips if d == dong)
            for g in M[0]:
                if not g.startswith(dong + ' ') or any(t not in M[0][g] or (g, t) in used for t in ts):
                    continue
                free = {t: abs(a[1] - hh) for t, a in M[0][g].items() if isinstance(t, int) and (g, t) not in used}
                if fits(g, ts) and (why != '이름만' or free[ts[0]] == min(free.values())):   # 자리를 모르면 세대수가 가장 가까운 통일 때만
                    hit.append([g, *ts])
                elif why == '이름만' or any(t not in ts and fits(g, [t]) for t in free):   # 목록의 통 번호가 옛것인 동네(광사동)가 있어, 딱 맞는 다른 통이 있으면 잇지 않음
                    continue
                else:   # 통에 옆집이 섞였으면 번호가 이어지는 반 묶음으로, 그것도 없으면 통째로(인구는 '약')
                    own = []
                    for t in ts:
                        b = sorted(int(k.split('-')[1]) for k in M[0][g] if str(k).startswith(f'{t}-'))
                        runs = [[f'{t}-{k}' for k in b[i:j]] for i in range(len(b)) for j in range(i + 1, len(b) + 1)]
                        own += [ks for ks in runs if fits(g, ks)]
                    hit += [[g, *ks] for ks in own or ([ts] if why == '이름' and fits(g, ts, 1.6) else [])]
        if len(hit) == 1:
            found[n] = hit[0]
        if tips:
            print('옛 아파트', n, hh, '→', hit or f'{sorted(tips)}과 세대수가 안 맞음')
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


def age_of(A, r, v):
    """단지의 나이대별 인구. 통에 다른 집이 섞인 단지는 인구와 같은 비율로 줄임"""
    a = [sum(c) for c in zip(*(A[r[0]][t] for t in r[1:]))]
    return [round(c * v[0] / sum(a)) for c in a] if v[1] else a


def units(fee, info):
    """{붙여 쓴 이름: 세대수}. 관리비를 공개하지 않는 단지는 기본 정보의 세대수. note: 여러 단지를 합친 숫자라 뺌"""
    both = {norm(k) for k, v in fee.items() if v.get('note')}
    hh = {**{norm(k): v['n'] for k, v in info.items() if v.get('n')}, **{norm(k): v['hh'] for k, v in fee.items() if v.get('hh')}}
    return {k: v for k, v in hh.items() if k not in both}


def back(ym, n):
    """n달 앞"""
    m = int(ym[:4]) * 12 + int(ym[4:]) - 1 - n
    return f'{m // 12}{m % 12 + 1:02d}'


def find_old(todo, U, ym, used):
    """todo {이름: 세대수}의 통을 찾아 {이름: ['법정동 행정동', 통 또는 '통-반', …]}. 연결이 안 되면 None(다음 차례에 다시)"""
    try:
        import info
        pos, C = info.places(), clubs()
        todo = {n: h for n, h in todo.items() if n in pos}
        dongs = {d for n in todo for d, t in hints(n, pos[n], C)[0]}
        M = [U]
        for y in (back(ym, n) for n in (12, 24, 36, 48)) if dongs else ():
            if y < '202210':   # 정부 자료가 시작된 달
                break
            T, B = tongs(y, dongs)
            M.append({g: {**T[g], **B[g]} for g in T})
    except Exception as e:
        print('경로당 목록이나 지난 자료를 못 받음, 다음 차례에 다시:', type(e).__name__)
        return None
    return old_homes(todo, C, pos, M, used)


def build(T, U, ym, old, state, pmap, fee, hh, A=None):
    fixed = {norm(k) for k in pmap}
    auto = {k: v for k, v in state.get('auto', {}).items() if norm(k) not in fixed}
    used = {(r[0], t) for r in [*pmap.values(), *auto.values()] for t in r[1:]}
    seen = state.get('seen') or {g: sorted(ts) for g, ts in T.items()}   # 처음 돌 때 있던 통은 옛 동네 것으로 봄
    new = {g: [t for t in ts if t not in seen.get(g, []) and (g, t) not in used] for g, ts in T.items()}
    homes = {k: v['hh'] for k, v in fee.items() if v.get('hh') and norm(k) in hh and norm(k) not in fixed and k not in auto}
    cand = match(T, new, homes)
    for n, r in cand.items():
        if state.get('cand', {}).get(n) == r:
            auto[n] = r
            print('새로 이음:', n, r)
        else:
            print('다음 달에도 같으면 이음:', n, r)
    names, ages = {}, {}
    for n, r in {**auto, **pmap}.items():
        v, o = people(U, r, hh.get(norm(n)), n), old.get('names', {}).get(n)
        a = age_of(A, r, v) if v and A else old.get('ages', {}).get(n)
        if v and o and v[2] < o[2] * 0.85:   # 통이 나뉘어 한꺼번에 줄어든 것 → 지난 값 그대로, 사람이 확인
            print(f'한꺼번에 줄어 지난 값을 둠: {n} 세대수 {o[2]} → {v[2]}')
            v, a = o, old.get('ages', {}).get(n)
        if v or o:
            names[n] = v or o
            if a:
                ages[n] = a
    return {'ym': ym, 'names': names, 'ageYm': ym if A else old.get('ageYm', ''), 'ages': ages}, {'seen': seen, 'auto': auto, 'cand': {n: r for n, r in cand.items() if n not in auto}}


def before(pop, pairs, hh):
    """앞 달 인구를 이번 달과 똑같은 통으로 다시 더함. 못 받으면 ConnectionError"""
    ym = back(pop['ym'], 1)
    T, B = tongs(ym)
    U = {g: {**T[g], **B[g]} for g in T}
    out = {}
    for n, r in pairs.items():
        now, v = pop['names'].get(n), people(U, r, hh.get(norm(n)), n)
        if now and v and not now[1] and not v[1] and abs(v[2] - now[2]) <= now[2] * 0.15:
            out[n] = v[0]
    pop['preYm'], pop['pre'] = ym, out


def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('],"', '],\n"') + '\n')


def main():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    ym = (now.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y%m')
    old, state = load(OUT, {}), load(STATE, {})
    pmap, fee, info = load(os.path.join(HERE, 'pop_map.json'), {}), load('okjeong/fee.json', {}), load('okjeong/info.json', {}).get('names', {})
    hh, known = units(fee, info), {norm(k) for k in (*pmap, *state.get('auto', {}))}
    todo = {k: hh[norm(k)] for k in info if norm(k) in hh and norm(k) not in known}   # 아직 통을 모르는 단지
    asked = lambda d: [ym, *sorted(f'{k} {h}' for k, h in d.items())]
    ask = asked(todo) != state.get('asked')   # 이번 달에 찾아봤으면 새 단지가 생기거나 세대수가 바뀔 때까지 다시 찾지 않음
    if not ask and old.get('ym') == ym and old.get('preYm') != back(ym, 1):   # 앞 달만 아직 없음
        try:
            before(old, {**state.get('auto', {}), **pmap}, hh)
        except ConnectionError as e:
            print('앞 달 인구를 못 받음, 다음 차례에 다시:', e); return MISS
        save(OUT, old); print('앞 달 인구', old['preYm'], len(old['pre']), '단지'); print('PRE', json.dumps(old['pre'], ensure_ascii=False))
    if not ask and old.get('ym') == old.get('ageYm') == ym and all(n in old['names'] and n in old.get('ages', {}) for n in pmap):   # 새로 적은 단지의 나이대만 못 받았을 때도 다음 차례에 다시
        print('이미 받은 달'); return
    try:
        T, B = tongs(ym)
    except ConnectionError as e:
        print('정부 서버에 연결이 안 됨, 다음 차례에 다시:', e); return MISS
    if sum(len(v) for v in T.values()) < 80:
        print('아직 새 달 자료가 없음'); return
    U = {g: {**T[g], **B[g]} for g in T}
    used = {(r[0], int(str(t).split('-')[0])) for r in (*pmap.values(), *state.get('auto', {}).values()) for t in r[1:]}
    got = find_old(todo, U, ym, used) if ask and todo else None
    if got:
        state = {**state, 'auto': {**state.get('auto', {}), **got}}
    if got is not None:
        state['asked'] = asked({k: h for k, h in todo.items() if k not in got})
    gg, code = old.get('gg', []), 0
    try:
        A, gg = tong_ages(ym), gyeonggi(ym)
        if any(t not in A.get(g, {}) for g, ts in T.items() for t in ts):
            print('나이대 자료가 아직 다 안 올라옴, 다음 차례에 다시'); A = None
    except ConnectionError as e:
        print('나이대 자료를 못 받음, 다음 차례에 다시:', e); A, code = None, MISS
    pop, st = build(T, U, ym, old, state, pmap, fee, hh, A)
    st['asked'] = state.get('asked', [])
    pop['gg'] = gg
    if old.get('ym') == ym:   # 같은 달에 다시 받은 것은 '두 달 이어서'로 세지 않음
        st['auto'], st['cand'] = state.get('auto', {}), state.get('cand', {})
        for k in ('names', 'ages'):
            pop[k] = {n: v for n, v in pop[k].items() if n in pmap or n in st['auto']}
    try:
        before(pop, {**st['auto'], **pmap}, hh)
    except ConnectionError as e:   # 앞 달과 견주는 줄만 빠짐
        print('앞 달 인구를 못 받음, 다음 차례에 다시:', e); code = MISS
    save(OUT, pop); save(STATE, st)
    print(ym, len(pop['names']), '단지, 나이대', len(pop['ages']), '단지')
    return code


if __name__ == '__main__':
    sys.exit(main())
