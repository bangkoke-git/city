"""학원 수강료의 빠진 곳 채우기(2026-12-27 사용자): 경기도교육청이 분기마다 공공데이터포털에 올리는 '경기도 학원 정보'(3044325, 이용허락범위 제한 없음, 인증키 필요 없음)의 양주 시트 → aca_fee.json
나이스 개방 자료(aca.py)는 날마다 새것이지만 금액이 빈 학원이 많음 → 나이스에 금액이 있으면 그것을, 없을 때만 이 파일을 씀. 교습소는 이 파일에 없음
aca_fee.json = {at: 파일의 기준 날짜, id: 파일 번호, n: {학원 이름(띄어쓰기 뺌): [[과정, 원]]}}. kid.py가 날마다 부르고, 새 파일이 올라온 날만 내려받음(40MB). 못 받으면 있던 것을 그대로 둠(kid.py가 '못 받음'으로 세어 10일 넘으면 메일)
과정 이름 뒤에 덧붙이는 글: 한 달이 아닌 과정은 ' · 기간 5일', 교습비 말고 따로 내는 돈이 있으면 ' · 재료비 등 35,000원 따로'. 설립자 이름은 읽지도 저장하지도 않음"""
import io, json, os, re, urllib.parse
from now import Portal

NO, F = '3044325', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aca_fee.json')
key = lambda t: re.sub(r'\s+', '', str(t or ''))
num = lambda v: int(float(v)) if re.fullmatch(r'\d+(\.\d+)?', str(v or '').strip()) else 0


def rows(R):   # 양주 시트의 줄들 → {이름: [[과정, 원]]}
    i = next(i for i, r in enumerate(R) if '학원명' in r and '교습비' in r)
    H = {h: n for n, h in enumerate(R[i])}; out = {}
    for r in R[i + 1:]:
        g = lambda h: r[H[h]]
        w = num(g('교습비'))
        if not g('학원명') or w < 1000 or re.search('재료비|교재비|교구비|준비물', str(g('교습과목(반)') or '')):
            continue
        n = re.sub(r'\s+', ' ', str(g('교습과목(반)') or g('교습과정') or '교습비')).strip()
        m = re.fullmatch(r'(\d+)개월(\d+)일', str(g('교습기간') or '')); a, b = (int(m[1]), int(m[2])) if m else (1, 0)
        if (a, b) not in ((1, 0), (0, 0)) and not (a == 0 and 28 <= b <= 31):
            n += ' · 기간 ' + ' '.join(t for t in (f'{a}개월' if a else '', f'{b}일' if b else '') if t)
        x = sum(num(g(h)) for h in ('모의고사비', '재료비', '급식비', '기숙사비', '차량비', '피복비'))
        if x:
            n += f' · 재료비 등 {x:,}원 따로'
        L = out.setdefault(key(g('학원명')), [])
        if [n, w] not in L:
            L.append([n, w])
    if len(out) < 200:
        raise ValueError(f'양주 학원이 {len(out)}곳뿐')
    return out


def load():
    try:
        return json.load(open(F, encoding='utf-8'))
    except FileNotFoundError:
        return {}


def find(X, name):
    return X.get('n', {}).get(key(name), [])


def update():
    old = load()
    p = Portal(NO); t = p.get(p.page).decode('utf-8', 'replace')
    at = re.search(r'경기도 학원 정보_(20\d{6})', t)[1]; pk = p.files[at[:6]]
    if old.get('id') == pk:
        return
    import openpyxl
    q = urllib.parse.urlencode(dict(publicDataPk=NO, publicDataDetailPk=pk, atchFileId='', fileDetailSn=1))
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', p.get(f'https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?{q}').decode())[1]
    b = p.get(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1')
    N = rows(list(openpyxl.load_workbook(io.BytesIO(b), read_only=True)['양주'].iter_rows(values_only=True)))
    json.dump({'at': at, 'id': pk, 'n': N}, open(F, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print('수강료 파일', at, len(N), '곳')


if __name__ == '__main__':
    update()
