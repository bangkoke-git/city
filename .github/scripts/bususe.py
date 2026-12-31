#!/usr/bin/env python3
"""버스 정류장 하루 평균 이용객(국토교통부 시군구별 정류장 평균 이용량, data.go.kr 15162142, 해마다 7~8월, 이용허락범위 제한 없음, 열쇠 필요 없음) → okjeong/bususe.json. 지도의 정류장 창과 버스 한눈에 보기가 읽음.
{y: 자료의 해, file: 정부 파일 번호(새것인지 볼 때 씀), s: {정류장 번호: 하루에 타고 내린 사람}, no: [값이 없는 정류장 번호]}
한 주에 한 번 새 파일이 있는지, 지도에 새 정류장이 생겼는지 보고(bususe.yml) 있으면 통째로 다시 셈. 못 받거나 이상하면 지난 값 그대로.
맞추는 법: 지도의 정류장 번호 → 전국 정류장 위치표(15067528)의 다섯 자리 표지 번호 → 이용량 자료의 모바일ID. 표지 번호가 다른 곳에 새로 붙은 때가 있어 이름이 통하는 것만 씀.
한 표지가 여러 줄이면 더하지 않음: 해 중간에 이름이나 정류장ID가 바뀐 같은 곳을 따로 평균 낸 줄이라 값이 거의 같음(더하면 두 배. 양주역은 더하면 갈아탄 사람만 역에서 내린 사람보다 많아짐). 지금 이름과 똑같은 줄이 먼저, 그래도 여럿이면 가운데 값(평균)"""
import csv, io, json, os, re, sys, urllib.parse

from park import get
from steady import MISS

USE, POS, OUT = '15162142', '15067528', 'okjeong/bususe.json'


def newest(no):
    """그 자료의 가장 새 파일 번호"""
    pg = f'/data/{no}/fileData.do'
    u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, get(pg, pg).decode('utf-8', 'replace'))
    if not u:
        raise ConnectionError('내려받기 단추를 못 찾음')
    d = json.loads(get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u[1], atchFileId='', fileDetailSn=1)), pg))
    if not d.get('atchFileId'):
        raise ConnectionError('파일 번호를 못 찾음')
    return d['atchFileId']


def table(no, f, need):
    b = get(f'/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1', f'/data/{no}/fileData.do')
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949', 'replace')
    R = list(csv.DictReader(io.StringIO(t)))
    if len(R) < 50000 or not need <= set(R[0]):
        raise ConnectionError(f'{no} 파일 모양이 다름({len(R)}줄, {list(R[0])[:12] if R else ""})')
    return R


flat = lambda t: re.sub(r'[\s.·,()]', '', t)
COMMON = re.compile(r'아파트|사거리|삼거리|초등학교|중학교|고등학교|초교|입구|정문|후문|마을회관|건너|앞$|\d*단지')


def same(a, b):
    """두 이름이 통하는지: 흔한 말을 빼고 세 글자가 이어서 같거나, 점으로 나눈 한 토막이 똑같음"""
    if {flat(t) for t in a.split('.')} & {flat(t) for t in b.split('.')}:
        return True
    x, y = (flat(COMMON.sub('|', t)) for t in (a, b))
    return any('|' not in x[i:i + 3] and x[i:i + 3] in y for i in range(len(x) - 2))


def stops():
    S = {}
    for n in ('bus', 'cbus'):
        for s in json.load(open(f'okjeong/{n}.json', encoding='utf-8'))['S']:
            if len(s) > 1:
                S[s[0]] = s[1]
    return S


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'y': 0, 'file': '', 's': {}, 'no': []}
    S = stops()
    try:
        f = newest(USE)
        if f == old['file'] and set(S) == set(old['s']) | set(old['no']):
            print('이미 가장 새것:', old['y'])
            return 0
        U = table(USE, f, {'년도', '시도명', '시군구명', '정류장명', '모바일ID', '평균승차이용량', '평균하차이용량'})
        P = table(POS, newest(POS), {'정류장번호', '모바일단축번호'})
        U = [r for r in U if r['시도명'].startswith('경기') and r['모바일ID'].strip()]
        y = max(int(r['년도']) for r in U)
        no5 = {r['정류장번호'][3:]: r['모바일단축번호'].strip().zfill(5) for r in P if r['정류장번호'].startswith('GGB') and r['정류장번호'][3:] in S and r['모바일단축번호'].strip().strip('0')}
        G = {}
        for r in U:
            if int(r['년도']) == y and r['시군구명'].strip() == '양주시':
                G.setdefault(r['모바일ID'].strip().zfill(5), []).append((r['정류장명'].strip(), int(r['평균승차이용량'] or 0) + int(r['평균하차이용량'] or 0)))
    except (ConnectionError, ValueError, KeyError) as e:
        print('못 받음(지난 값 그대로):', type(e).__name__, e)
        return MISS
    if y < old['y']:
        print(f'더 옛 자료라 안 씀: {y}')
        return 0
    s, no = {}, []
    for k, n in sorted(S.items()):
        L = G.get(no5.get(k), [])
        M = [v for m, v in L if flat(m) == flat(n)] or [v for m, v in L if same(m, n)]
        if M:
            s[k] = round(sum(M) / len(M))
        else:
            no.append(k)
            print('  값 없음', k, n, no5.get(k, '표지 번호 없음'), L)
        if len(M) > 1:
            print('  여러 줄의 평균', n, M, '→', s[k])
    print(f'{y}년: 지도 정류장 {len(S)}곳 가운데 {len(s)}곳, 표지 번호를 안 곳 {len(no5)}')
    if len(s) < max(50, len(old['s']) * .7):
        print(f"갑자기 줄어 적지 않음({len(old['s'])} → {len(s)}곳)")
        return MISS
    with open(OUT, 'w', encoding='utf-8') as o:
        json.dump({'y': y, 'file': f, 's': s, 'no': no}, o, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
