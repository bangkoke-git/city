#!/usr/bin/env python3
"""양주시 초·중·고·특수학교의 해마다 학생 수(최근 7년) → okjeong/schhist.json. 지도의 학교 창 막대 그래프가 읽음.
자료 = 교육통계서비스(kess.kedi.re.kr) '학교/학과별 데이터셋'의 학교별(상반기, 그해 4월 1일 기준) 엑셀. 학교알리미 5월 공시와 세는 기준이 같음(2026년 40곳 모두 같은 값). 새 해 파일은 가을에 올라오고 가끔 고쳐서 다시 올라옴.
내려받기 창이 받는 사람과 쓰는 까닭을 물으므로 사실대로 '기타'와 '교육통계에 대한 일반적인 관심'을 보냄. 이름 같은 것은 안 보냄.
{f: {해: 정부 파일 이름(바뀌었는지 볼 때 씀)}, y: [해 …], s: {학교: [해마다 학생 수, 없던 해는 0]},
 now: {y 가장 새 해, s: {학교: [전교생, 일반 학급 수, 일반 학급 한 반 평균, [학년별 학생 수]]}, avg: {경기도|서울: {초등학교|중학교|고등학교: [학교 수, 학급 수, 학생 수]}}}}
now = 손으로 넣은 학교 창 숫자(sims/sch/data.json)보다 새 해가 나왔을 때 창의 숫자도 함께 새 해로 바꾸는 데 씀(그래프와 창이 서로 다른 해가 되지 않게). 못 받거나 이상하면 지난 값 그대로"""
import io, json, os, re, subprocess, sys, tempfile

from steady import MISS

OUT, SITE, YEARS = 'okjeong/schhist.json', 'https://kess.kedi.re.kr', 7
ALIAS = {'양주덕산초등학교': '덕산초등학교'}   # 지도에서 쓰는 이름
CACHE = os.environ.get('KESS_DIR')   # 시험할 때: k<해>.xlsx를 받아 둔 폴더


def curl(*a):
    for _ in range(4):
        r = subprocess.run(['curl', '-sSL', '-m', '150', '-b', JAR, '-c', JAR, *a], capture_output=True)
        if r.returncode == 0 and len(r.stdout) > 20:
            return r.stdout
    raise ConnectionError(f'{a[-1][:80]} {r.stderr.decode()[:120]}')


def files():
    """{해: (번호, 파일, 보이는 이름)}"""
    h = curl(SITE + '/contents/dataset?itemCode=04&menuId=m_02_04_03_02').decode('utf-8', 'replace')
    i, j = h.find('학교별(상반기)'), h.find('학교별(하반기)')
    L = {int(y): (a, p, n) for a, p, n, y in re.findall(r"downLoad\('(\d+)',\s*'([^']+)',\s*'([^']+)',\s*'01'\);?\"[^>]*>\s*(\d{4})\s*<", h[i:j])} if 0 <= i < j else {}
    if len(L) < YEARS:
        raise ConnectionError(f'목록 모양이 다름({len(L)}개)')
    return L


def book(y, a, p, n):
    if CACHE:
        return open(f'{CACHE}/k{y}.xlsx', 'rb').read()
    curl('-F', 'TYPE_A=14', '-F', 'TYPE_B=01', '-F', 'FILE_ID=' + a, '-F', 'GROUP_A=01', '-w', ' ' * 21, SITE + '/contents/dataset/poll')
    b = curl('-G', '--data-urlencode', 'fileNm=' + p, '--data-urlencode', 'userfileNm=' + n, SITE + '/contents/dataSet/downLoad.do')
    if b[:2] != b'PK':
        raise ConnectionError(f'{y}년 엑셀이 아님')
    return b


def read(y, b, newest):
    """양주 학교 {이름: 전교생}, 가장 새 해면 창의 숫자와 평균도"""
    import openpyxl
    H, I, S, now, avg = None, None, {}, {}, {}
    num = lambda v: int(float(v or 0)) if re.fullmatch(r'[\d.]*', str(v or 0)) else 0
    for r in openpyxl.load_workbook(io.BytesIO(b), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True):
        if H is None:
            h = [re.sub(r'\s', '', str(c or '')) for c in r]
            if '학교명' in h:
                H = h
                I = {k: H.index(k) for k in ('시도', '행정구', '학교급', '학교명', '본분교', '상태', '학생수_총계_계')}
            continue
        g = str(r[I['학교급']] or '')
        if '유치원' in g or '방송통신' in g or '폐' in str(r[I['상태']] or ''):
            continue
        at = lambda k: num(r[H.index(k)])
        n = num(r[I['학생수_총계_계']])
        t = {'경기': '경기도', '서울': '서울'}.get(str(r[I['시도']])[:2])
        if newest and t and g in ('초등학교', '중학교', '고등학교'):
            v = avg.setdefault(t, {}).setdefault(g, [0, 0, 0])
            v[0] += at('학교수'); v[1] += at('편성학급수_계'); v[2] += n
        if t != '경기도' or str(r[I['행정구']]).split()[-1:] != ['양주시'] or n <= 0:
            continue
        nm = re.sub(r'\s', '', str(r[I['학교명']])); nm = ALIAS.get(nm, nm)
        S[nm] = n
        if newest:
            sp = '특수' in g; c = at('편성학급수_계') if sp else at('일반학급_학급수'); m = n if sp else at('일반학급_학생수_계')
            if c:
                now[nm] = [n, c, int(m / c * 10 + .5) / 10, [] if sp else [at(f'{i}학년_학생수_계') for i in range(1, 7 if g == '초등학교' else 4)]]
    if H is None or len(S) < 40:
        raise ConnectionError(f'{y}년 엑셀 모양이 다름(양주 {len(S)}곳)')
    return S, now, avg


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'f': {}, 'y': [], 's': {}, 'now': {}}
    try:
        L = files()
        Y = sorted(L)[-YEARS:]
        todo = [y for y in Y if old['f'].get(str(y)) != L[y][1]]
        if not todo:
            print('이미 가장 새것:', Y[-1])
            return 0
        T = {y: {n: v[i] for n, v in old['s'].items() if v[i]} for i, y in enumerate(old['y'])}
        now = old['now']
        for y in todo:
            T[y], a, b = read(y, book(y, *L[y]), y == Y[-1])
            if y == Y[-1]:
                now = {'y': y, 's': dict(sorted(a.items())), 'avg': b}
            print(y, '양주 학교', len(T[y]))
    except (ConnectionError, ValueError, KeyError, OSError) as e:
        print('못 받음(지난 값 그대로):', type(e).__name__, e)
        return MISS
    if len(T[Y[-1]]) < len(T[Y[-2]]) * .8:
        print('갑자기 줄어 적지 않음', len(T[Y[-2]]), '→', len(T[Y[-1]]))
        return MISS
    s = {n: [T[y].get(n, 0) for y in Y] for n in sorted(T[Y[-1]])}
    with open(OUT, 'w', encoding='utf-8') as o:
        json.dump({'f': {str(y): L[y][1] for y in Y}, 'y': Y, 's': s, 'now': now}, o, ensure_ascii=False, separators=(',', ':'))
    print(Y, len(s), '곳', os.path.getsize(OUT), 'B', now['avg'])
    return 0


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        JAR = d + '/c'
        sys.exit(main())
