#!/usr/bin/env python3
"""똑버스 회천노선형(노원역 방면)이 떠나는 때와 서는 정류장(달마다, GitHub Actions drt.yml) → okjeong/drt.json. 지도의 정류장 창에 한 줄로 나옴.
양주시 파일 = 시간표(data.go.kr 15160381), 정류장(15160379). 한 해에 한 번 바뀜. 열쇠가 필요 없음
{at: 받은 날, to: 가는 곳, from: 떠나는 곳(기점), day: '평일', t: ['06:30', …] 기점에서 떠나는 때, s: [정류장 번호(bus.json·cbus.json의 것), …] 가는 차례. 맨 앞이 기점}
정류장 번호가 두 자료에서 달라 자리(30m 안)로 맞춤. 노원역에서 오는 쪽은 떠나는 때가 자료에 없어 넣지 않음"""
import csv, datetime, io, json, math, os, re, sys, urllib.parse

from park import get

LINE, OUT = '회천노선형', 'okjeong/drt.json'
A, B, C, D = 1.13349948e-05, 1.5142815e-07, 1.07527562e-07, -9.03342545e-06


def place(lat, lon):
    p, q, d = lon - 127.093049132, lat - 37.824569705, A * D - B * C
    return (p * D - B * q) / d, (A * q - C * p) / d


def rows(no):
    pg = f'/data/{no}/fileData.do'
    u = re.search(r"fn_fileDataDown\('%s', '(uddi:[^']+)'" % no, get(pg, pg).decode('utf-8', 'replace'))[1]
    f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', get('/tcs/dss/selectFileDataDownload.do?' + urllib.parse.urlencode(dict(publicDataPk=no, publicDataDetailPk=u, atchFileId='', fileDetailSn=1)), pg).decode())[1]
    b = get(f'/cmm/cmm/fileDownload.do?atchFileId={f}&fileDetailSn=1', pg)
    try:
        t = b.decode('utf-8-sig')
    except UnicodeDecodeError:
        t = b.decode('cp949')
    return [r for r in csv.DictReader(io.StringIO(t)) if r['노선명'].strip() == LINE]


def main():
    T, S = rows(15160381), rows(15160379)
    r = next(r for r in T if r['운행구분'].strip() == '기점 출발')
    t = re.findall(r'\d{1,2}:\d{2}', r['출발시간'])
    P = {s[0]: s for f in ('bus', 'cbus') for s in json.load(open(f'okjeong/{f}.json', encoding='utf-8'))['S'] if len(s) > 3}
    L = []
    for q in S:
        if q['방향'].strip() != '상행' or q['운행구분'].strip() == '회차':
            continue
        x, z = place(float(q['위도']), float(q['경도']))
        d, k = min((math.hypot(s[2] - x, s[3] - z), k) for k, s in P.items())
        print(q['정류장명'], '→', P[k][1], round(d), 'm')
        if d < 30:
            L.append(k)
        elif not L:
            raise ValueError('기점을 못 찾음')
    if not t or len(L) < 4:
        raise ValueError(f'자료가 이상함: 떠나는 때 {len(t)}, 정류장 {len(L)}')
    out = {'to': r['종점'].strip(), 'from': r['기점'].strip(), 'day': r['운행요일'].strip(), 't': t, 's': L}
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    if {k: v for k, v in old.items() if k != 'at'} == out:
        print('바뀐 것 없음')
        return
    json.dump({'at': str(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()), **out}, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(out)


if __name__ == '__main__':
    main()
