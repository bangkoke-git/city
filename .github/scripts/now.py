#!/usr/bin/env python3
"""'지금 양주' 창의 숫자 받아 오기 (매달 초, GitHub Actions) → okjeong/now.json
자료: 공공데이터포털에 행정안전부가 달마다 올리는 두 파일(인증키가 필요 없음)
- 15099155 '지역별(행정동) 성별 출생등록자수' = 그 달에 출생신고를 한 아기 수
- 15097972 '지역별(행정동) 성별 연령별 주민등록 인구수' = 그 달 말일의 인구
now.json = {ym: 기준 월, pop: {읍면동: 인구}, born: {읍면동: 그 해 1월부터 기준 월까지의 합}, base: {읍면동: 2020년 같은 달 인구}, months: {달: {읍면동: 아기 수}}}
- 두 파일이 같은 달까지 다 올라왔고, 그 해 1월부터 빠진 달이 하나도 없을 때만 바꿈. 하나라도 이상하면 지난 값을 그대로 둠
- kids = {읍면동: [만 0~11세 아이 수]} 기준 월, six = {'202512': {읍면동: 만 6세}} 지난 두 해의 12월. '미래의 1학년'이 씀(지도의 now/block.html). 못 받으면 지난 값이나 빈 값이고, 그때는 그 칸만 안 보임
- base는 now_base.json(2020년 1~12월, 바뀌지 않는 지난 자료. jumin.mois.go.kr에서 한 번 받음, 두 누리집의 값은 같음). 그 뒤 나뉜 동은 AREA에서 합쳐 견줌
"""
import csv, datetime, http.client, http.cookiejar, io, json, os, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

from steady import MISS

HERE = os.path.dirname(os.path.abspath(__file__))
OUT, BASE = 'okjeong/now.json', os.path.join(HERE, 'now_base.json')
BORN, POP = '15099155', '15097972'
SITE = 'https://www.data.go.kr'
NEW = {'옥정1동': '회천4동', '옥정2동': '회천4동'}   # 2020년 뒤에 나뉜 동: 지금 이름 → 그때 이름


class Portal:
    """공공데이터포털 파일 하나(달마다 새 판이 올라오고 지난 판도 남아 있음)"""
    def __init__(self, no):
        self.no, self.page = no, f'{SITE}/data/{no}/fileData.do'
        self.web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        t = self.get(self.page).decode('utf-8', 'replace')
        now = re.search(rf"fn_fileDataDown\('{no}', '(uddi:[^']+)'", t)[1]
        self.files = {re.search(r'<title>[^<]*_(20\d{4})\d\d', t)[1]: now}
        old = self.get(f'{SITE}/tcs/dss/selectHistAndCsvData.do', dict(publicDataPk=no, publicDataDetailPk=now)).decode('utf-8', 'replace')
        for pk, name in re.findall(r'data-public-pk="(uddi:[^"]+)"(.*?)</a>', old, re.S):
            m = re.search(r'_(20\d{4})\d\d', name)
            if m:
                self.files.setdefault(m[1], pk)

    def get(self, url, post=None):
        for n in range(5):
            if n:
                time.sleep(3 * n)
            try:
                rq = urllib.request.Request(url, urllib.parse.urlencode(post).encode() if post else None, {'User-Agent': 'Mozilla/5.0', 'Referer': self.page})
                with self.web.open(rq, timeout=60) as r:
                    return r.read()
            except (OSError, http.client.HTTPException) as e:
                why = type(e).__name__
        raise ConnectionError(why)

    def yangju(self, ym):
        """{읍면동: 계} — 양주시만. 파일 안의 달이 이름과 다르면 오류"""
        q = urllib.parse.urlencode(dict(publicDataPk=self.no, publicDataDetailPk=self.files[ym], atchFileId='', fileDetailSn=1))
        f = re.search(r'"atchFileId"\s*:\s*"([^"]+)"', self.get(f'{SITE}/tcs/dss/selectFileDataDownload.do?{q}').decode())
        if not f:
            raise ConnectionError('파일 번호가 없음')
        b = self.get(f'{SITE}/cmm/cmm/fileDownload.do?atchFileId={f[1]}&fileDetailSn=1')
        try:
            t = b.decode('utf-8-sig')
        except UnicodeDecodeError:
            t = b.decode('cp949')
        out = {}; self.ages = {}
        for x in csv.DictReader(io.StringIO(t)):
            if x['시군구명'] == '양주시' and x['읍면동명'].strip():
                day = x.get('통계년월') or x['기준연월']
                if re.sub(r'\D', '', day)[:6] != ym:
                    raise ValueError(f'{self.no} {ym} 파일 안의 달이 {day}')
                out[x['읍면동명'].strip()] = int(x['계'])
                if self.no == POP:   # 나이 칸 이름이 판마다 다름: '만0세남자' 또는 '0세남자'
                    try:
                        self.ages[x['읍면동명'].strip()] = [sum(int(x[f'만{a}세{s}' if f'만{a}세{s}' in x else f'{a}세{s}']) for s in ('남자', '여자')) for a in range(12)]
                    except (KeyError, ValueError) as e:   # 인구와 아기 수는 그대로 쓰고 나이만 비움
                        print(ym, '나이 칸을 못 읽음:', e)
        if len(out) < 11:
            raise ValueError(f'{self.no} {ym} 양주시 읍면동이 {len(out)}곳뿐')
        return out


def load(p):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def base_of(ym, dongs):
    """2020년 같은 달 인구. 나뉜 동은 그때 이름으로. 한 곳이라도 짝이 안 맞으면 빈 묶음(창에서 비교를 뺌)"""
    b = load(BASE).get(ym[4:], {})
    return b if b and {NEW.get(d, d) for d in dongs} == set(b) else {}


def decs(ym):
    """만 6세 수를 둘 두 12월: 기준 월까지의 가장 새 12월과 그 앞 해 12월(새 학년 학생 수는 5월에야 나와서 그때까지 앞의 것이 필요함)"""
    y = int(ym[:4]) - (ym[4:] != '12')
    return [f'{y}12', f'{y - 1}12']


def sixes(pop, ym, old):
    """{12월: {읍면동: 만 6세}}. 이미 있으면 안 받음, 못 받은 해는 빼고 다음 차례에"""
    out = {}
    for k in decs(ym):
        if k in old:
            out[k] = old[k]; continue
        try:
            if k in pop.files:
                pop.yangju(k); out[k] = {d: a[6] for d, a in pop.ages.items()}
        except (ConnectionError, ValueError, LookupError) as e:
            print(k, '만 6세를 못 받음:', e)
    return {k: v for k, v in out.items() if v}


def main():
    old = load(OUT)
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    last = (today.replace(day=1) - datetime.timedelta(days=1)).strftime('%Y%m')
    if old.get('ym') == last and old.get('base') == base_of(last, old['pop']) and old.get('kids') and all(k in old.get('six', {}) for k in decs(last)):
        print('이미 받은 달'); return
    try:
        born, pop = Portal(BORN), Portal(POP)
        ym = max(set(born.files) & set(pop.files))
        if ym < old.get('ym', ''):
            print('지난번보다 앞선 달만 보임, 그대로 둠'); return MISS
        need = [f'{ym[:4]}{m:02d}' for m in range(1, int(ym[4:]) + 1)]
        gone = [m for m in need if m not in born.files]
        if gone:
            print('아기 수가 빠진 달:', gone); return MISS
        have = old.get('months', {})
        with ThreadPoolExecutor(4) as p:
            people = p.submit(pop.yangju, ym)
            months = dict(zip(need, p.map(lambda m: have.get(m) if m != ym and have.get(m) else born.yangju(m), need)))
            people = people.result()
        kids = pop.ages; six = sixes(pop, ym, old.get('six', {}))
    except ConnectionError as e:
        print('공공데이터포털에 연결이 안 됨, 다음 차례에 다시:', e); return MISS
    if set(months[ym]) != set(people):
        raise ValueError('두 파일의 읍면동이 다름')
    total = {}
    for m in months.values():
        for d, n in m.items():
            total[d] = total.get(d, 0) + n
    if set(total) != set(people):   # 해 중간에 동이 나뉘면 동네별 합이 틀리므로 사람이 볼 것
        raise ValueError(f'올해 읍면동이 바뀜: {set(total) ^ set(people)}')
    new = {'ym': ym, 'pop': people, 'born': total, 'base': base_of(ym, people), 'months': months, 'kids': kids, 'six': six}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(json.dumps(new, ensure_ascii=False, separators=(',', ':')).replace('},"', '},\n"') + '\n')
    print(ym, '인구', sum(people.values()), '올해 아기', sum(total.values()), '2020년 비교', '있음' if new['base'] else '없음')


if __name__ == '__main__':
    sys.exit(main())
