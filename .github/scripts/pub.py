#!/usr/bin/env python3
"""공공시설 여는 시간(도서관 다섯 곳, 체육센터 두 곳, 양주우체국, 회암사지박물관)을 공식 누리집에서 다시 읽음 → okjeong/pub.json. 지도의 공공시설 창(sims/civ/block.html)이 읽음(없거나 못 읽은 곳은 지도에 든 값).
2026-12-31 사용자 "옥정호수 스포츠센터와 도서관 눌렀을때 아무것도 안뜨는게 정상인가?" + 상시 규칙 '새 자료는 저절로 갱신'. 열쇠 없음, 한 주에 한 번(pub.yml).
{at: 받은 날, p: {이름: {h: [월…일, 공휴일 'HHMM-HHMM' 또는 ''], hr: [[글, 시간, [오늘인지 보는 번호]]…], sun?: [몇째 일요일, 시간], se?: [[달…], 시간], ck: 확인한 날}}}
글의 모양이 달라져 하나라도 이상하면 그 시설은 지난 값 그대로 두고 빠진 곳으로 알림(report). 시험: pub.py --dir <받아 둔 쪽들이 있는 곳>"""
import datetime, html, json, os, re, sys, time, urllib.request

from steady import MISS, PART, report

OUT = 'okjeong/pub.json'
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
CK = f'{TODAY.year}년 {TODAY.month}월 {TODAY.day}일'
LIB = {'옥정호수도서관': 'ojlake/menu/10041/contents/40009', '덕정도서관': 'djlib/menu/10177/contents/40034', '덕계도서관': 'dklib/menu/10489/contents/40038', '고읍도서관': 'gulib/menu/10411/contents/40037', '양주희망도서관': 'hmlib/menu/10567/contents/40039'}
DAY = '월화수목금토일'


class No(Exception):
    pass


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<(script|style)\b.*?</\1>|<[^>]+>', ' ', s, flags=re.S))).strip()


def hm(a, b):
    a, b = [re.sub(r'\D', '', t).zfill(4) for t in (a, b)]
    if not '0500' <= a < b <= '2400' or a[2:] > '59' or b[2:] > '59':
        raise No(f'시간이 이상함 {a} {b}')
    return f'{a}-{b}'


def rng(t):
    m = re.search(r'(\d{1,2}:\d\d)\s*[~\-–]\s*(\d{1,2}:\d\d)', t)
    if not m:
        raise No(f'시간이 없음: {t[:40]}')
    return hm(m[1], m[2])


def say(v):   # '0900-2200' → 오전 9시 ~ 오후 10시
    f = lambda t: f"{'오전' if t < '1200' else '오후'} {(int(t[:2]) + 11) % 12 + 1}시" + (f' {int(t[2:])}분' if t[2:] != '00' else '')
    return f'{f(v[:4])} ~ {f(v[5:])}'


def grid(t):   # 합쳐진 칸(colspan·rowspan)을 풀어 네모로
    G = {}
    for y, r in enumerate(re.findall(r'<tr.*?</tr>', t, re.S)):
        x = 0
        for _, a, c in re.findall(r'<(t[hd])([^>]*)>(.*?)</\1>', r, re.S):
            while (y, x) in G: x += 1
            w, h = [int((re.search(rf'{k}="(\d+)"', a) or [0, 1])[1]) for k in ('colspan', 'rowspan')]
            for i in range(h):
                for j in range(w): G[y + i, x + j] = text(c)
            x += w
    n = max(y for y, _ in G) + 1
    return [[G.get((y, x), '') for x in range(4)] for y in range(n)]


def library(s):
    i = s.find('<table class="tbl'); R = grid(s[i:s.find('</table>', i)]) if i > 0 else [['']]
    w = re.search(r'\(([월화수목금])\s*~\s*([월화수목금])\)', R[0][1] if len(R[0]) > 1 else '')
    if not w or '주말' not in R[0][2] or len(R) < 3:
        raise No('표 모양이 다름')
    for r in R[1:]: r[3] = r[3] or R[1][3]   # 옥정호수도서관은 합친 칸 수가 한 줄 모자람
    days = list(range(DAY.index(w[1]), DAY.index(w[2]) + 1)); off = {DAY.index(d) for r in R[1:] for d in re.findall(r'매주\s*([월화수목금])요일', r[3])}
    if len(off) != 1 or off & set(days) or len(days) != 4 or not all('공휴일' in r[3] for r in R[1:]):
        raise No('쉬는 날이 이상함')
    H, hr = [''] * 8, []
    for n, a, b, _ in R[1:]:
        if not a and not b: continue   # 시간이 빈 방(예술극장)은 안 적음
        a, b = rng(a), rng(b)
        for d, v in [*((d, a) for d in days), (5, b), (6, b)]:
            H[d] = f'{min(H[d][:4], v[:4])}-{max(H[d][5:], v[5:])}' if H[d] else v
        hr.append([n, f'매일 {say(a)}' if a == b else f'{w[1]}~{w[2]} {say(a)}\n토·일 {say(b)}'])
    d = off.pop()
    return {'h': H, 'hr': [*hr, ['쉬는 날', f'{DAY[d]}요일, 공휴일', [d, 7]]]}


def sports(s):
    t = text(s); m = re.search(r'평일 이용시간\s*:\s*([\d:~ ]+?)\s*휴일 이용시간\s*:\s*주말\(토요일,\s*(\d)째주 일요일\)\s*및 공휴일\s*([\d:~ ]+)', t)
    if not m or '휴관' not in t[m.end():m.end() + 20]:
        raise No('이용 시간 글이 다름')
    a, n, b = rng(m[1]), int(m[2]), rng(m[3]); N = ['첫째', '둘째', '셋째', '넷째', '다섯째'][n - 1]
    return {'h': [a] * 5 + [b, '', b], 'sun': [n, b], 'hr': [['월요일 ~ 금요일', say(a), [0, 1, 2, 3, 4]], ['토요일', say(b), [5]], [f'{N} 일요일', say(b), [8]], ['공휴일', say(b), [7]], ['쉬는 날', f'{N}가 아닌 일요일, 1월 1일, 설 연휴, 추석 연휴, 5월 1일', [6, 9]]]}


def post(s):
    t = text(s); m = re.search(r'토, 일, 공휴일 휴무 금융 (\d\d:\d\d - \d\d:\d\d) 우편 (\d\d:\d\d - \d\d:\d\d)', t)
    if not m:
        raise No('업무 시간 글이 다름')
    a, b = rng(m[1]), rng(m[2]); d = [0, 1, 2, 3, 4]
    return {'h': [b] * 5 + ['', '', ''], 'hr': [['편지·소포', f'평일 {say(b)}', d], ['예금·보험', f'평일 {say(a)}', d], ['쉬는 날', '토요일, 일요일, 공휴일', [5, 6, 7]]]}


def museum(s):
    t = text(s); i = t.find('연중 휴관일'); R = re.findall(r'(\d\d:\d\d ~ \d\d:\d\d) \(입장은 (\d\d):00까지\)', t[i:i + 700])
    m = re.search(r'(\d+)월 1일 ?~ ?(?:다음 ?해 ?|익년 ?)?(\d+)월', t[i:i + 700])
    if i < 0 or len(R) != 2 or '매주 월요일' not in t[i:i + 200]:
        raise No('관람 시간 글이 다름')
    a, b = [rng(r[0]) for r in R]
    if (a, b) != ('0900-1700', '0900-1800'):
        raise No(f'철마다 시간이 바뀜 {a} {b}')
    e = lambda r: f'{say(rng(r[0]))}\n(입장은 오후 {int(r[1]) - 12}시까지)'
    return {'h': ['', a, a, a, a, a, a, a], 'se': [[3, 4, 5, 6, 7, 8, 9, 10], b], 'hr': [['11월 ~ 2월', e(R[0])], ['3월 ~ 10월', e(R[1])], ['쉬는 날', '월요일, 1월 1일, 설날, 추석']]}


JOB = {**{n: (f'https://www.libyj.go.kr/{u}/contents.do', library) for n, u in LIB.items()},
       '옥정호수 스포츠센터': ('https://www.yjuc.or.kr/sub/content.asp?cIdx=20', sports), '양주국민체육센터': ('https://www.yjuc.or.kr/sub/content.asp?cIdx=18', sports),
       '양주우체국': ('https://www.koreapost.go.kr/488/index.do', post), '회암사지박물관': ('https://www.yangju.go.kr/museum/contents.do?key=1612', museum)}
FILE = {**{n: f"h_{u.split('/')[0]}" for n, u in LIB.items()}, '옥정호수 스포츠센터': 'c20', '양주국민체육센터': 'c18', '양주우체국': 'p1', '회암사지박물관': 'mu'}


def page(n):
    if len(sys.argv) > 2:
        return open(f'{sys.argv[2]}/{FILE[n]}.html', encoding='utf-8', errors='replace').read()
    for k in range(6):   # 이 누리집들은 자주 끊김
        try:
            with urllib.request.urlopen(urllib.request.Request(JOB[n][0], headers={'User-Agent': 'Mozilla/5.0'}), timeout=25) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as x:
            err = x; time.sleep(2 + 3 * k)
    raise No(f'연결 안 됨({type(err).__name__})')


def main():
    try:
        with open(OUT, encoding='utf-8') as f: D = json.load(f)
    except FileNotFoundError:
        D = {'p': {}}
    miss = []
    for n in JOB:
        try:
            D['p'][n] = {**JOB[n][1](page(n)), 'ck': CK}
        except (No, IndexError, ValueError) as x:
            miss.append(n); print(f'{n}: 지난 값 유지. {x}')
    report(miss)
    if len(miss) < len(JOB):
        D['at'] = str(TODAY)
        with open(OUT, 'w', encoding='utf-8') as f: json.dump(D, f, ensure_ascii=False, separators=(',', ':'))
    print(f'{len(JOB) - len(miss)}곳 받음, {len(miss)}곳 지난 값')
    return MISS if len(miss) == len(JOB) else PART if miss else 0


if __name__ == '__main__':
    sys.exit(main())
