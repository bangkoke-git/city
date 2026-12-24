#!/usr/bin/env python3
"""전세대출·예금 금리 받아 오기 (하루 두 번, GitHub Actions) → okjeong/rate.json
{at 확인한 날, bank 전세대출 금리(지금 빌려 쓰는 사람들의 평균, 잔액 기준), bankYm 그 값의 달, save 정기예금 금리(세금 떼기 전), saveYm, fund 버팀목 전세대출 금리(가운데쯤)}
- 한국은행 경제통계시스템(ECOS): 달마다 한 번 새 값이 나옴. ECOS_KEY가 없으면 누구나 쓰는 시험용 열쇠(sample, 한 번에 10줄까지)로 받음
- 값이 이상하거나(LIMIT 밖, 지난 값에서 JUMP 넘게 바뀜) 못 받으면 지난 값을 그대로 둠
- fund는 나라가 정해 알리는 값이라 자료로 나오지 않음 → 바뀌면 rate.json에서 손으로 고침
기록(로그)은 누구나 볼 수 있으니 주소·인증키를 절대 찍지 말 것.
"""
import datetime, json, os, sys, time, urllib.request

from steady import MISS

OUT = 'okjeong/rate.json'
KEY = os.environ.get('ECOS_KEY') or 'sample'
SERIES = {'bank': ('121Y015', 'BECBLB020210', '전세자금대출'), 'save': ('121Y002', 'BEABAA211', '정기예금')}   # 통계표, 항목, 이름(다른 항목이 잡히면 버림)
LIMIT = {'bank': (1.5, 12), 'save': (0.3, 10)}
JUMP = 1.5
NOW = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))


def latest(table, item, name):
    """가장 새 달의 (값, YYYYMM)"""
    y, m = divmod(NOW.year * 12 + NOW.month - 1 - 8, 12)
    url = f'https://ecos.bok.or.kr/api/StatisticSearch/{KEY}/json/kr/1/10/{table}/M/{y}{m + 1:02}/{NOW:%Y%m}/{item}'
    for rest in (5, 15, 0):   # 끊기면 점점 길게 쉬었다가 다시
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                d = json.load(r)
            break
        except Exception:
            if not rest:
                raise
            time.sleep(rest)
    if 'StatisticSearch' not in d:
        raise ValueError((d.get('RESULT') or {}).get('CODE', '모르는 답'))
    rows = [r for r in d['StatisticSearch']['row'] if name in r['ITEM_NAME1'].replace(' ', '') and r.get('DATA_VALUE')]
    if not rows:
        raise ValueError('맞는 줄이 없음')
    r = max(rows, key=lambda r: r['TIME'])
    return float(r['DATA_VALUE']), r['TIME']


def main():
    old = json.load(open(OUT, encoding='utf-8'))
    new, bad = dict(old), 0
    for k, s in SERIES.items():
        try:
            v, ym = latest(*s)
            if not LIMIT[k][0] <= v <= LIMIT[k][1] or abs(v - old[k]) > JUMP:
                raise ValueError(f'이상한 값 {v}')
        except Exception as e:   # 주소에 열쇠가 들어 있어 오류 글은 종류만 찍음
            print(k, '실패(지난 값 유지)', e if isinstance(e, ValueError) else type(e).__name__)
            bad += 1
            continue
        print(k, ym, v)
        if ym >= old[k + 'Ym']:
            new[k], new[k + 'Ym'] = v, ym
    if new != old:
        new['at'] = f'{NOW:%Y%m%d}'
        with open(OUT, 'w', encoding='utf-8') as f:
            json.dump(new, f, ensure_ascii=False)
            f.write('\n')
        print('저장', new)
    return MISS if bad else 0


if __name__ == '__main__':
    sys.exit(main())
