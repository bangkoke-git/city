#!/usr/bin/env python3
"""1호선 덕정·덕계·양주역의 평일 하루 이용객: 서울 열린데이터광장 OA-12914(교통카드로 타고 내린 횟수, 인증키 없음, 이용허락범위 제한 없음) → okjeong/ride.json
달마다 새 파일 하나가 올라옴(보통 다음 달 초). 가장 새 달만 받아 평일(월~금, 공휴일 뺌)의 하루 평균 '승차 + 하차'를 적음. 역 창(rail/block.html)이 읽음.
{ ym: '202611', s: { 덕정역: 15693, … } }"""
import csv, datetime, http.client, io, json, re, sys, time, urllib.parse, urllib.request

MISS = 75   # 못 받음(steady.py)
OUT = 'okjeong/ride.json'
PAGE = 'https://data.seoul.go.kr/dataList/OA-12914/S/1/datasetView.do'
FILE = 'https://datafile.seoul.go.kr/bigfile/iot/inf/nio_download.do?&useCache=false'
STATIONS = ('덕정', '덕계', '양주')
HOL = 'okjeong/hosp.json'   # 공휴일 목록 hol(kid.py가 해마다 받음). 여기에 없는 달이거나 빠진 날은 아래에서 숫자로 가려냄


def get(url, post=None):
    why = ''
    for n in range(4):
        time.sleep(4 * n)
        try:
            rq = urllib.request.Request(url, urllib.parse.urlencode(post).encode() if post else None, {'User-Agent': 'Mozilla/5.0', 'Referer': PAGE})
            with urllib.request.urlopen(rq, timeout=60) as r:
                return r.read()
        except (OSError, http.client.HTTPException) as e:
            why = type(e).__name__
    raise ConnectionError(why)


def text(b):
    try:
        return b.decode('utf-8-sig')
    except UnicodeDecodeError:
        return b.decode('cp949')


def average(rows, ym, off):
    """{역: 평일 하루 평균}. 세 역의 합이 평일 가운데 값의 80%가 안 되는 날은 쉬는 날(설·추석·대체공휴일 등)로 보고 뺌"""
    days = {}
    for r in rows:
        name = r['역명'].split('(')[0]
        if name in STATIONS and r['노선명'] == '경원선':
            days.setdefault(r['사용일자'], {})[name] = int(r['승차총승객수']) + int(r['하차총승객수'])
    if any(d[:6] != ym for d in days):
        raise ValueError(f'{ym} 파일에 다른 달이 있음')
    full = {d: v for d, v in days.items() if len(v) == len(STATIONS)}
    work = {d: v for d, v in full.items() if datetime.datetime.strptime(d, '%Y%m%d').weekday() < 5 and d not in off}
    if len(full) < 27 or len(work) < 12:
        raise ValueError(f'{ym} 날짜가 모자람(모두 {len(full)}일, 평일 {len(work)}일)')
    mid = sorted(sum(v.values()) for v in work.values())[len(work) // 2]
    use = {d: v for d, v in work.items() if sum(v.values()) >= mid * 0.8}
    print(ym, '평일', len(use), '일, 뺀 날', sorted(set(work) - set(use)))
    return {s + '역': round(sum(v[s] for v in use.values()) / len(use)) for s in STATIONS}


def main():
    try:
        with open(OUT, encoding='utf-8') as f:
            old = json.load(f)
    except FileNotFoundError:
        old = {'ym': '', 's': {}}
    with open(HOL, encoding='utf-8') as f:
        off = set(json.load(f)['hol'])
    try:
        files = {ym: seq for ym, seq in re.findall(r"CARD_SUBWAY_MONTH_(20\d{4})\.csv\"[^>]*?downloadFile\('(\d+)'\)", get(PAGE).decode('utf-8', 'replace'))}
        if not files:
            print('파일 목록을 못 찾음')
            return MISS
        ym = max(files)
        if ym <= old['ym']:
            print('이미 가장 새것:', old['ym'])
            return 0
        new = average(csv.DictReader(io.StringIO(text(get(FILE, {'infId': 'OA-12914', 'seqNo': '', 'seq': files[ym], 'infSeq': '3'})))), ym, off)
    except (ConnectionError, ValueError, KeyError) as e:
        print('못 받음(지난 값 그대로):', e)
        return MISS
    print(old, '→', new)
    if any(not 1000 < v < 100000 or old['s'].get(k) and not 0.5 < v / old['s'][k] < 2 for k, v in new.items()):
        print('숫자가 이상해 지난 값을 그대로 둠')
        return MISS
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'ym': ym, 's': new}, f, ensure_ascii=False, separators=(',', ':'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
