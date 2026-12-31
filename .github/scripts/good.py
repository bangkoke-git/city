#!/usr/bin/env python3
"""착한가격업소(행정안전부가 석 달마다 올리는 전국 목록, data.go.kr 3045247, 이용허락범위 제한 없음, 열쇠 필요 없음) → okjeong/good.json. 지도의 '우리 동네 가게' 첫 갈래(sims/shop/block.html)가 읽음.
한 주에 두 번 새 파일이 있는지 보고(good.yml), 있으면 가게·메뉴·가격·기준 달을 통째로 바꿈 → 목록에서 빠진 가게는 저절로 없어짐. 못 받거나 이상하면 지난 값 그대로.
{at: '2026-09-30'(목록의 기준일), file: 정부 파일 번호(새것인지 볼 때 씀), s: [[이름, 업종, x, z, 주소, [[메뉴, 원], …]], …] 지도 안의 가게, out: 지도 밖 가게 수, no: {자리를 못 찾은 주소: 마지막으로 찾아본 날}}
자리 = 주소를 소상공인 상가 자료(kid.stores)의 같은 주소에 맞춤(DATA_GO_KR_KEY). 한 번 찾은 자리는 다시 안 찾음(PLACE = 지난 파일의 주소별 자리)"""
import csv, datetime, io, json, os, re, sys, urllib.parse

import kid
from park import get
from steady import MISS

NO, OUT = '3045247', 'okjeong/good.json'
AGAIN = 30   # 자리를 못 찾은 주소는 며칠 뒤 다시 찾아봄
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()


def newest():
    """(파일 번호, 기준일)"""
    pg = f'/data/{NO}/fileData.do'
    u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % NO, get(pg, pg).decode('utf-8', 'replace'))
    if not u:
        raise ConnectionError('내려받기 단추를 못 찾음')
    d = json.loads(get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=NO, publicDataDetailPk=u[1], atchFileId='', fileDetailSn=1)), pg))
    m = re.search(r'_(20\d\d)(\d\d)(\d\d)', (d.get('dataSetFileDetailInfo') or {}).get('dataNm') or '')
    if not m or not d.get('atchFileId'):
        raise ConnectionError('파일 번호나 기준일을 못 찾음')
    return d['atchFileId'], str(datetime.date(*map(int, m.groups())))


def won(t):
    n = re.sub(r'[,\s원]', '', t or '')
    return int(n) if n.isdigit() and 100 <= int(n) < 10_000_000 else 0


def tidy(t):
    return re.sub(r'\s+', ' ', t or '').strip()


def rows(f):
    """양주시 가게 [이름, 업종, 주소, [[메뉴, 원]]]"""
    b = get(f'/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1', f'/data/{NO}/fileData.do')
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949')
    R = list(csv.DictReader(io.StringIO(t)))
    if len(R) < 5000 or not {'시군', '업종', '업소명', '주소', '메뉴1', '가격1'} <= set(R[0]):
        raise ConnectionError(f'파일 모양이 다름({len(R)}줄)')
    out = []
    for r in R:
        if tidy(r['시도'])[:2] != '경기' or tidy(r['시군']) != '양주시' or not tidy(r['업소명']):
            continue
        M = [[tidy(r.get(f'메뉴{i}')), won(r.get(f'가격{i}'))] for i in range(1, 9)]
        M = [m for m in M if m[0] and m[1]]
        if M:
            out.append([tidy(r['업소명']), tidy(r['업종']), tidy(r['주소']), M])
    return out


def road(t):
    """'경기도 양주시 율정로 199번길 4 1층' → '율정로199번길4'"""
    m = re.search(r'([가-힣0-9]+(?:로|길))\s*(\d+번?[가-힣]?길)?\s*(\d+(?:-\d+)?)', re.sub(r'^.*?양주시\s*(?:[가-힣]+[읍면]\s+)?', '', t))
    return re.sub(r'\s', '', ''.join(p or '' for p in m.groups())) if m else ''


def find(todo):
    """{주소: (x, z)}. 같은 주소의 가게가 없으면 같은 번지의 딸린 번호로"""
    A, T = kid.stores(), {}
    for i in kid.LIFE:
        T.setdefault(road(i.get('rdnmAdr') or ''), []).append(kid.place(float(i['lat']), float(i['lon'])))
    print('상가 자료 주소', len(A), len(T))
    mid = lambda L: [sorted(p[j] for p in L)[len(L) // 2] for j in (0, 1)]
    got = {}
    for n, ad in todo:
        k = road(ad); base = k.split('-')[0]
        L = T.get(k) or [p for q, v in T.items() if '-' in k + q and q.split('-')[0] == base for p in v] if k else None
        if L:
            got[ad] = mid(L)
        print(' ', n, '|', ad, '|', k, '→', got.get(ad))
    return got


def main():
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {'at': '', 'file': '', 's': [], 'out': 0, 'no': {}}
    try:
        f, at = newest()
        late = [a for a, d in old['no'].items() if (TODAY - datetime.date.fromisoformat(d)).days >= AGAIN]
        if f == old['file'] and not late:
            print('이미 가장 새것:', old['at'])
            return 0
        if at < old['at']:
            print(f'더 옛 파일이라 안 씀: {at}')
            return 0
        R = rows(f)
        was = len(old['s']) + old['out'] + len(old['no'])
        if len(R) < max(5, was * .5):
            print(f'갑자기 줄어 적지 않음({was} → {len(R)}곳)')
            return MISS
        P = {q[4]: (q[2], q[3]) for q in old['s']} | {a: None for a in old.get('far', [])}
        todo = [(r[0], r[2]) for r in R if r[2] not in P and (r[2] not in old['no'] or r[2] in late)]
        P.update(find(todo) if todo else {})
    except (ConnectionError, ValueError, KeyError, kid.No) as e:
        print('못 받음(지난 값 그대로):', type(e).__name__, e)
        return MISS
    S, far, no = [], [], {}
    for n, k, ad, M in R:
        if ad not in P:
            no[ad] = old['no'].get(ad) if ad in old['no'] and ad not in late else str(TODAY)
        elif P[ad] and kid.inside(*P[ad]):
            S.append([n, k, *P[ad], ad, M])
        else:
            far.append(ad)
    new = {'at': at, 'file': f, 's': sorted(S), 'out': len(far), 'far': sorted(far), 'no': no}
    print(f'{at} 기준 양주 {len(R)}곳: 지도 안 {len(S)}, 밖 {len(far)}, 자리 못 찾음 {len(no)}', list(no))
    a, b = {q[0] for q in old['s']}, {q[0] for q in S}
    print('더해짐', sorted(b - a), '빠짐', sorted(a - b))
    if os.environ.get('GITHUB_REF_NAME', 'main') != 'main':   # 시험 가지에서는 저장하지 않으므로 기록에 찍음(공개 자료)
        print('GOOD', json.dumps(new, ensure_ascii=False, separators=(',', ':')))
    with open(OUT, 'w', encoding='utf-8') as o:
        json.dump(new, o, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
