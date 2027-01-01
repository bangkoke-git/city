#!/usr/bin/env python3
"""생활 편의 시설 → okjeong/life.json (2027-01-01 사용자 "지도에 녹일 게 있을까?" + 정비소·검사소). 지도는 sims/life·sch·over/block.html.
행정안전부(apis.data.go.kr/1741000): 공중화장실 15155058, 무인민원발급기 15154774, 생활쓰레기 배출 15155080, 무료와이파이 15155062, 자전거보관소 15155044, 세차장 15155084. 국토교통부 표준데이터(api.data.go.kr): 정비업체 15028204, 검사소 15021107. 모두 DATA_GO_KR_KEY.
한 가지를 못 받거나 갑자기 절반 밑으로 줄면 그것만 지난 값 그대로. 지도 범위(kid.inside) 안만 적음. 자리가 없는 것(화장실·발급기)은 상가 자료의 같은 주소에서 찾고, 못 찾으면 no에 적어 30일 뒤 다시.
★ 이름은 시설과 업체 이름만. 대표자·담당자 이름은 적지 않음. 양주시 코드 5590000(이름으로 물으면 남양주가 섞임).
life.json {at, wc: [[이름, x, z, 주소, 여는 시간(''이면 늘 열림, '?'이면 안 적혀 있음), 1 누구나 쓰는 공중화장실 · 0 건물이 열어 둔 화장실, 장애인 칸, 아이 변기, 기저귀 가는 곳, 전화]], ki: [[이름, x, z, 주소, 놓인 곳, 평일, 토요일, 쉬는 날, 가족관계 1, 등기 1]], wf: [[이름, x, z, 갈래, 통신사]], bk: [[이름, x, z, 대수, 공기 넣는 기계 1, 지붕 1]],
  ws: [[이름, x, z, 갈래(세차장·셀프세차장·주유소), 주소, 전화]], fx: [[이름, x, z, 갈래(1 종합, 2 작은 차, 3 부분, 4 오토바이·엔진), 주소, 시간, 전화]], ck: [[이름, x, z, 주소, 시간, 전화]], tr: {동: [요일, 시작, 끝, 안 가져가는 날, 전화, 음식물 방법]}, no: {주소: 날}}"""
import datetime, json, os, re, sys
import good, kid
from kid import No, call, inside, place
from steady import MISS, PART

OUT = 'okjeong/life.json'; TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date(); AGAIN = 30
MOI, STD = 'https://apis.data.go.kr/1741000/', 'https://api.data.go.kr/openapi/'
s = lambda r, k: '' if str(r.get(k) or '').strip() in ('-', '') else re.sub(r'\s+', ' ', str(r[k])).strip()
yes = lambda r, k: int(s(r, k) in ('Y', '발급', '가능'))
num = lambda v: int(float(v)) if re.fullmatch(r'\d+(\.\d+)?', v) else 0


def body(b):
    try: B = json.loads(b); B = B.get('response', B)['body']
    except (ValueError, KeyError, TypeError, AttributeError): raise No('응답 모양이 다름: ' + re.sub(r'(?i)(key=)[^&"<\s]+', r'\1***', b.decode('utf-8', 'replace')[:160]).replace(os.environ.get('DATA_GO_KR_KEY') or '-', '***'))
    I = B.get('items') or []; I = I.get('item', []) if isinstance(I, dict) else I
    return int(B.get('totalCount') or 0), [I] if isinstance(I, dict) else I


def every(u, **q):
    n, R, p = 1, [], 1
    while len(R) < n and p < 30:
        n, L = call(u, 'DATA_GO_KR_KEY', 'serviceKey', body, tries=5, rest=5, wait=45, pageNo=p, numOfRows=100, **q); p += 1
        if not L: break
        R += L
    if not R or len(R) < n * .98: raise No(f'{n}줄 가운데 {len(R)}줄')
    return R


moi = lambda p: every(MOI + p, returnType='json', **{'cond[OPN_ATMY_GRP_CD::EQ]': '5590000'})
std = lambda p: every(STD + p, type='json', instt_nm='경기도 양주시')


def at(r, a='WGS84_LAT', o='WGS84_LOT'):
    try: q = place(float(r[a]), float(r[o]))
    except (KeyError, TypeError, ValueError): return None
    return q if inside(*q) else None


def hm(a, b):
    """'0900', '18:00' → '09:00~18:00'. 하루 종일이면 '24시간', 모르면 ''"""
    a, b = (re.sub(r'^(\d\d):?(\d\d).*$', r'\1:\2', v) for v in (a, b))
    if not a or not b or a == b == '00:00' and False: return ''
    return '24시간' if (a, b) in (('00:00', '24:00'), ('00:00', '23:59'), ('00:00', '00:00')) else '' if a == b else f'{a}~{b}'


addr = lambda t: re.sub(r'\[.*?\]|^경기도\s*양주시\s*', '', t).strip()


# 이름으로 자리를 아는 곳: 지도에 이미 있는 건물과 공원의 자리(sims/find/find.json, civ/block.html). 공원 화장실은 공원 가운데. 정부 자료에 좌표가 없고, 상가가 없는 건물이라 주소로도 못 찾는 곳들
#   119안전센터는 넣지 않음: 정부 자료가 센터끼리 주소를 바꿔 적어 두었음(2027-01-01: 회천119 → 고읍동 주소, 고읍119 → 회정동 주소)
AT = [(r'옥정1동\s?행정', -238, -1406), (r'양주1동\s?행정', -4404, 5307), (r'양주2동\s?행정', -1138, 3060), (r'회천1동\s?행정', -2344, -2184), (r'회천2동\s?행정|^덕계도서관', -4081, 273), (r'회천3동\s?행정', -2107, -1493),
      (r'옥정호수\s?스포츠', 149, 146), (r'옥정호수도서관', 167, 203), (r'^옥정지구대', 116, -305), (r'옥정중앙공원 김삿갓', 455, 190), (r'옥정중앙공원', 262, 60), (r'옥정체육공원', -1887, -330), (r'생태숲공원', -1060, -640), (r'능호이인상', -34, -545), (r'^선돌공원', -960, 392), (r'^독바위공원', -1511, -66),
      (r'제7수변공원', -3468, 819), (r'^고암근린공원', -1364, -1070), (r'^봉우근린공원', -2262, -1330), (r'범양제1공원', -3795, 349), (r'^금광어린이', -3852, 664), (r'덕정제3어린이', -2045, -2024), (r'^덕계근린공원', -4109, 341), (r'^양주우체국', -906, 765), (r'^양주청소년문화의집', -785, 3658), (r'^고읍도서관', -801, 3631),
      (r'^나리공원 파크골프', -1140, 4370), (r'나리근린공원', -1285, 4325), (r'고읍 제2어린이공원', -1285, 2632), (r'양주희망도서관|^희망도서관', 1211, 3198), (r'^양주국민체육센터', -865, 3989), (r'^양주시청(?!소년)|^양주시의회$', -4222, 4338), (r'^덕계역', -3219, 625), (r'^덕정역', -2743, -2131), (r'^양주역', -4330, 5539), (r'^이마트 양주점', -3432, -1972)]
spot = lambda n: next(([x, z] for e, x, z in AT if re.search(e, n)), None)


def odd(t):
    """08:00~10:00처럼 세 시간도 안 되는 것은 잘못 적은 것으로 봄(회암사지박물관)"""
    m = re.search(r'(\d\d):(\d\d)\s*[~-]\s*(\d\d):(\d\d)', t); return bool(m) and 0 <= (int(m[3]) * 60 + int(m[4])) - (int(m[1]) * 60 + int(m[2])) < 180


def merge(L):
    """같은 건물의 여러 줄(층마다, 수영장마다)은 하나로: 자리와 시간이 같고 이름 앞 다섯 글자부터 같은 것"""
    out = []
    for q in sorted(L, key=lambda q: q[0]):
        for o in out:
            n = os.path.commonprefix([o[0], q[0]])
            if o[1:3] == q[1:3] and o[4] == q[4] and len(n) >= 5:
                o[0] = re.sub(r'[\s(]+$|\s\d$', '', n); o[5:8] = [max(a, b) for a, b in zip(o[5:8], q[5:8])]; o[8] = '·'.join(sorted({*o[8].split('·'), *q[8].split('·')} - {''})); break
        else: out.append(q)
    return out


def toilet(P):
    out = []
    for r in moi('public_restroom_info_v2/info_v2'):
        ad = s(r, 'LCTN_ROAD_NM_ADDR') or s(r, 'LCTN_LOTNO_ADDR'); n = s(r, 'RSTRM_NM'); q = spot(n) or at(r) or P(n, ad)
        if not q or '119안전' in n: continue
        kind, hr = s(r, 'OPN_HR'), s(r, 'OPN_HR_DTL'); t = '' if kind in ('상시', '연중무휴') and not hr or re.search(r'24시간|^00:00 ?[~-] ?24:00$', hr) else '?' if odd(hr) else hr or kind or '?'
        n = re.sub(r'\s*(공중|개방|장애인 ?전용 ?)?화장실(\)?)$', r'\2', n).strip() or n; n = re.sub(r'(?<=동)(행정복지센터)', r' \1', n)
        if n.startswith('회천1동 행정'): ad = '덕정길 67 (덕정동)'   # 자료에는 옮기기 전 주소
        out.append([n, *q, re.sub(r',[^()]*', '', addr(ad)), t, int(s(r, 'SE_NM') == '공중화장실'), int(any(num(s(r, k)) for k in ('MALE_FRDBL_TOILT_CNT', 'FEMALE_FRDBL_TOILT_CNT'))), int(any(num(s(r, k)) for k in ('MALE_CHLD_TOILT_CNT', 'FEMALE_CHLD_TOILT_CNT', 'MALE_CHLD_URNL_CNT'))), s(r, 'DIAP_EXCHCON_PLC').replace('화장실', '').replace('+', '·') if yes(r, 'DIAP_EXCHCON_EN') else '', s(r, 'TELNO')])
    return merge(out)


def kiosk(P):
    out = []
    for r in moi('kiosk_info/installation_info'):
        if s(r, 'USE_YN_NM') != '사용': continue
        ad = s(r, 'INSTL_PLC_ADDR'); n = s(r, 'ISSUMCHN_NM'); q = spot(n) or at(r) or P(n, ad)
        if q: out.append([re.sub(r'(행정복지센터)', r' \1', re.sub(r'\s*(외부|옥외부스)?\d?$', '', n)).replace('  ', ' '), *q, addr(ad), s(r, 'INSTL_PLC_DTL_PSTN'), *(hm(s(r, k + '_OPER_BGNG_TM'), s(r, k + '_OPER_END_TM')) for k in ('WKDY', 'SAT', 'LHLDY')), yes(r, 'FAM_REL_DEL_ISSU_SE'), yes(r, 'RG_MTTR_PRDOC_ISSU_SE')])
    return out


def wifi(P):
    return [[re.sub(r'\s*\([\d-]+\)$', '', s(r, 'INSTL_PLC_NM')), *q, '' if '서민' in s(r, 'INSTL_FCLT_SE_NM') else s(r, 'INSTL_FCLT_SE_NM'), s(r, 'INSTL_PLC_DTL') if not re.search(r'\d', s(r, 'INSTL_PLC_DTL')) else ''] for r in moi('free_wifi_info/info') if (q := at(r))]


def bike(P):
    return [[s(r, 'BCCL_STRGE_NM'), *q, num(s(r, 'KPNGBX_CNT')), yes(r, 'AIRPMP_FRNSH_YN'), yes(r, 'SNSHD_INSTL_YN')] for r in moi('bicycle_parking_info/info') if (q := at(r))]


def wash(P):
    out = []
    for r in moi('car_wash_info/info'):
        k = s(r, 'BPLC_TPBIZ_NM'); n = s(r, 'BPLC_NM')
        if re.search(r'운수|^정비업소$', k) or re.search(r'교통|운수|전력|렌터카|레미콘', n): continue
        q = at(r)
        if q: out.append([re.sub(r'\(주\)|㈜|주식회사', '', n).strip(), *q, '셀프세차장' if '셀프' in k + n else '주유소' if re.search('주유|충전', k) else '세차장', addr(s(r, 'LCTN_ROAD_NM_ADDR') or s(r, 'LCTN_LOTNO_ADDR')), s(r, 'BPLC_TELNO')])
    return out


def fix(P):
    return [[re.sub(r'\(주\)|㈜|주식회사', '', s(r, 'inspofcNm')).strip(), *q, num(s(r, 'inspofcType')), addr(s(r, 'rdnmadr') or s(r, 'lnmadr')), hm(s(r, 'operOpenHm'), s(r, 'operCloseHm')), s(r, 'phoneNumber')] for r in std('tn_pubr_public_auto_maintenance_company_api') if s(r, 'bsnSttus') in ('1', '') and (q := at(r, 'latitude', 'longitude'))]


def check(P):
    R = std('tn_pubr_public_car_inspofc_api'); print({k: R[0][k] for k in R[0]})
    return [[re.sub(r'\(주\)|㈜|주식회사', '', s(r, 'inspofcNm')).strip(), *q, addr(s(r, 'rdnmadr') or s(r, 'lnmadr')), s(r, 'operTime') or hm(s(r, 'operOpenHm'), s(r, 'operCloseHm')), s(r, 'inspofcPhoneNumber')] for r in R if (q := at(r, 'latitude', 'longitude'))]


def trash(P):
    T = {}
    for r in moi('household_waste_info/info'):
        d = s(r, 'MNG_ZONE_TRGT_RGN_NM')
        if '공동주택' in d: continue
        v = [s(r, 'LF_WST_EMSN_DOW').replace('+', ''), s(r, 'LF_WST_EMSN_BGNG_TM'), s(r, 'LF_WST_EMSN_END_TM'), s(r, 'UNCLLT_DAY'), s(r, 'MNG_DEPT_TELNO'), s(r, 'FOD_WST_EMSN_MTHD')]
        for n in re.findall(r'[가-힣]+\d?[읍면동]', d): T[n] = v
    return T


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}; no, new, bad = dict(old.get('no', {})), {'at': str(TODAY)}, 0
    K = {q[3]: q[1:3] for k in ('wc', 'ki') for q in old.get(k, [])}; ask = []
    def P(n, ad):   # 주소 → 자리. 처음 보는 주소는 모아 두었다가 한 번에 찾음
        a = addr(ad)
        if a in K: return K[a]
        if a not in no or (TODAY - datetime.date.fromisoformat(no[a])).days >= AGAIN: ask.append((n, ad))
        return None
    for k, f in dict(wc=toilet, ki=kiosk, wf=wifi, bk=bike, ws=wash, fx=fix, ck=check, tr=trash).items():
        try:
            L = f(P)
            if ask:
                try:
                    G = good.find(ask)
                    for _, ad in ask:
                        if ad in G and G[ad]: K[addr(ad)] = list(G[ad])
                        else: no[addr(ad)] = str(TODAY)
                except (No, ConnectionError) as e: print('자리 자료를 못 받음', e); bad += 1
                del ask[:]; L = f(P); del ask[:]
            if k != 'tr': L = sorted((q for q in L if inside(*q[1:3])), key=lambda q: (q[0], q[1]))
            if len(L) < len(old.get(k, [])) * .5: raise No(f"갑자기 줄어 안 씀({len(old[k])} → {len(L)})")
            new[k] = L; print(k, len(L), flush=True)
        except No as e: print(k, '못 받음(지난 값 그대로):', e, flush=True); bad += 1; new[k] = old.get(k, {} if k == 'tr' else [])
    new['no'] = dict(sorted(no.items()))
    if os.environ.get('GITHUB_REF_NAME', 'main') != 'main': print('LIFE', json.dumps(new, ensure_ascii=False, separators=(',', ':')))
    if any(new[k] for k in new if k not in ('at', 'no')) and bad < 8: json.dump(new, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return MISS if bad >= 8 else PART if bad else 0


if __name__ == '__main__':
    sys.exit(main())
