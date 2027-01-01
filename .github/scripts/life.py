#!/usr/bin/env python3
"""생활 편의 시설 → okjeong/life.json (2027-01-01 사용자 "지도에 녹일 게 있을까?" + 정비소·검사소). 지도는 sims/life·sch·over/block.html.
행정안전부(apis.data.go.kr/1741000): 공중화장실 15155058, 무인민원발급기 15154774, 생활쓰레기 배출 15155080, 무료와이파이 15155062, 자전거보관소 15155044, 세차장 15155084. 국토교통부 표준데이터(api.data.go.kr): 정비업체 15028204, 검사소 15021107. 모두 DATA_GO_KR_KEY.
한 가지를 못 받거나 갑자기 절반 밑으로 줄면 그것만 지난 값 그대로. 지도 범위(kid.inside) 안만 적음. 자리가 없는 것(화장실·발급기)은 상가 자료의 같은 주소에서 찾고, 못 찾으면 no에 적어 30일 뒤 다시.
★ 이름은 시설과 업체 이름만. 대표자·담당자 이름은 적지 않음. 양주시 코드 5590000(이름으로 물으면 남양주가 섞임).
life.json {at, wc: [[이름, x, z, 주소, 여는 시간(''이면 늘 열림), 1 누구나 쓰는 공중화장실 · 0 건물이 열어 둔 화장실, 장애인 칸, 아이 변기, 기저귀 가는 곳, 전화]], ki: [[이름, x, z, 주소, 놓인 곳, 평일, 토요일, 쉬는 날, 가족관계 1, 등기 1]], wf: [[이름, x, z, 갈래, 통신사]], bk: [[이름, x, z, 대수, 공기 넣는 기계 1, 지붕 1]],
  ws: [[이름, x, z, 갈래(세차장·셀프세차장·주유소), 주소, 전화]], fx: [[이름, x, z, 갈래(1 종합, 2 작은 차, 3 부분, 4 오토바이·엔진), 주소, 시간, 전화]], ck: [[이름, x, z, 주소, 시간, 전화]], tr: {동: [요일, 시작, 끝, 안 가져가는 날, 전화, 음식물 방법]}, no: {주소: 날}}"""
import datetime, json, os, re, sys
import good, kid
from kid import No, call, inside, place
from steady import MISS, PART
from work import body

OUT = 'okjeong/life.json'; TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date(); AGAIN = 30
MOI, STD = 'https://apis.data.go.kr/1741000/', 'https://api.data.go.kr/openapi/'
s = lambda r, k: '' if str(r.get(k) or '').strip() in ('-', '') else re.sub(r'\s+', ' ', str(r[k])).strip()
yes = lambda r, k: int(s(r, k) in ('Y', '발급', '가능'))
num = lambda v: int(float(v)) if re.fullmatch(r'\d+(\.\d+)?', v) else 0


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


def toilet(P):
    out = []
    for r in moi('public_restroom_info_v2/info_v2'):
        ad = s(r, 'LCTN_ROAD_NM_ADDR') or s(r, 'LCTN_LOTNO_ADDR'); q = at(r) or P(s(r, 'RSTRM_NM'), ad)
        if not q: continue
        kind, hr = s(r, 'OPN_HR'), s(r, 'OPN_HR_DTL'); t = '' if kind in ('상시', '연중무휴') and not hr or re.search(r'24시간|^00:00 ?[~-] ?24:00$', hr) else hr or kind
        out.append([s(r, 'RSTRM_NM'), *q, addr(ad), t, int(s(r, 'SE_NM') == '공중화장실'), int(any(num(s(r, k)) for k in ('MALE_FRDBL_TOILT_CNT', 'FEMALE_FRDBL_TOILT_CNT'))), int(any(num(s(r, k)) for k in ('MALE_CHLD_TOILT_CNT', 'FEMALE_CHLD_TOILT_CNT', 'MALE_CHLD_URNL_CNT'))), s(r, 'DIAP_EXCHCON_PLC').replace('화장실', '').replace('+', '·') if yes(r, 'DIAP_EXCHCON_EN') else '', s(r, 'TELNO')])
    return out


def kiosk(P):
    out = []
    for r in moi('kiosk_info/installation_info'):
        if s(r, 'USE_YN_NM') != '사용': continue
        ad = s(r, 'INSTL_PLC_ADDR'); q = at(r) or P(s(r, 'ISSUMCHN_NM'), ad)
        if q: out.append([s(r, 'ISSUMCHN_NM'), *q, addr(ad), s(r, 'INSTL_PLC_DTL_PSTN'), *(hm(s(r, k + '_OPER_BGNG_TM'), s(r, k + '_OPER_END_TM')) for k in ('WKDY', 'SAT', 'LHLDY')), yes(r, 'FAM_REL_DEL_ISSU_SE'), yes(r, 'RG_MTTR_PRDOC_ISSU_SE')])
    return out


def wifi(P):
    return [[re.sub(r'\s*\([\d-]+\)$', '', s(r, 'INSTL_PLC_NM')), *q, s(r, 'INSTL_FCLT_SE_NM'), s(r, 'INSTL_PLC_DTL') if not re.search(r'\d', s(r, 'INSTL_PLC_DTL')) else ''] for r in moi('free_wifi_info/info') if (q := at(r))]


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
