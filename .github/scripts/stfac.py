#!/usr/bin/env python3
"""양주역·덕계역·덕정역의 엘리베이터와 장애인 화장실 자리 → okjeong/stfac.json. 역 창(sims/rail/block.html)이 읽음. 한 달에 한 번(stfac.yml), 열쇠 필요 없음.
엘리베이터 = 국가철도공단 수도권1호선 엘리베이터(data.go.kr 15041389), 화장실 = 수도권1호선 장애인화장실(15041217). 못 받거나 세 역이 하나도 없으면 지난 값 그대로.
{at: [파일 기준일, 파일 기준일], s: {덕정역: {e: [['1번 출입구', '1층 … → 2층 …'], …], t: ['1번 출입구, 맞이방 표 내는 곳 옆 …', …]}, …}}"""
import csv, io, json, re, sys, urllib.parse

from park import get
from steady import MISS

OUT, ST = 'okjeong/stfac.json', ('양주', '덕계', '덕정')


def file(no):
    """(기준일, 줄들)"""
    pg = f'/data/{no}/fileData.do'
    u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, get(pg, pg).decode('utf-8', 'replace'))
    if not u:
        raise ConnectionError('내려받기 단추를 못 찾음')
    d = json.loads(get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u[1], atchFileId='', fileDetailSn=1)), pg))
    m = re.search(r'_(20\d{6})', (d.get('dataSetFileDetailInfo') or {}).get('dataNm') or '')
    b = get(f"/cmm/cmm/fileDownload.do?atchFileId={d['atchFileId']}&fileDetailSn=1", pg)
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949')
    R = [r for r in csv.DictReader(io.StringIO(t)) if '1호선' in (r.get('선명') or '') and re.sub('역$', '', r.get('역명') or '') in ST]
    if not R or not {'역명', '상세위치'} <= set(R[0]):
        raise ConnectionError(f'{no} 파일 모양이 다르거나 세 역이 없음')
    return m[1] if m else '', R


def way(t):
    """정부가 붙여 쓴 글을 읽기 좋게: '(1F)표내는곳(2F)상행승강장' → '1층 표 내는 곳 → 2층 상행 승강장'"""
    t = re.sub(r'\((\d)층?F?\)|(\d)F', lambda m: f' → {m[1] or m[2]}층 ', t)
    for a, b in (('표내는곳', '표 내는 곳'), ('개집표구', '표 찍는 곳'), ('를지나', '을 지나 '), ('를 지나', '을 지나'), ('승강장', ' 승강장 '), ('출입문앞', ' 출입문 앞'), ('번출입구', '번 출입구'), ('번출구', '번 출구'), ('방면', ' 방면'), ('역방향', '역 방향')):
        t = t.replace(a, b)
    t = re.sub(r'\((\d번 출입구) ?방향\)', r'\1 쪽', t)
    t = re.sub(r'\(([^()]*)\)', r'\1', t)
    return re.sub(r'\s+', ' ', re.sub(r'출입문', '문', t)).strip(' →')


def door(t):
    n = re.findall(r'\d+', t or '')
    return f"{'·'.join(n)}번 출입구" if n else ''


def main():
    try:
        (a, E), (b, T) = file('15041389'), file('15041217')
    except (ConnectionError, KeyError, ValueError) as e:
        print('못 받음, 지난 값 유지:', e)
        return MISS
    S = {}
    for s in ST:
        L = [[d, re.sub(rf'^1층 {d} 쪽 → ', '', w) if d else w] for d, w in ((door(r.get('출입구번호')), way(r['상세위치'])) for r in E if r['역명'].startswith(s))]
        W = {}
        for r in T:
            if r['역명'].startswith(s):
                W.setdefault((door(r.get('출구번호')), way(r['상세위치']), (r.get('게이트내외') or '').strip()), set()).add(r.get('화장실구분') or '')
        out = []
        for (d, w, g), k in W.items():
            w = re.sub(r'^\d층 ', '', w).replace('좌측', '왼쪽').replace('우측', '오른쪽')
            t = w if re.search(r'\d번 ?출', w) else f'{d} 쪽 {w}'
            out.append(' · '.join(x for x in (re.sub(r'(\d번) ?출입?구 (진입후|방향)', lambda m: f"{m[1]} 출입구{'로 들어와' if m[2] == '진입후' else ' 쪽'}", t), {'외': '표를 찍기 전', '내': '표를 찍고 들어간 뒤'}.get(g, ''), '남녀 모두' if len(k) > 1 else f'{next(iter(k))} 화장실' if next(iter(k)) else '') if x))
        if L or out:
            S[s + '역'] = {'e': L, 't': out}
    d = {'at': [a, b], 's': S}
    print(json.dumps(d, ensure_ascii=False, indent=1))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')


if __name__ == '__main__':
    sys.exit(main())
