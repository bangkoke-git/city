#!/usr/bin/env python3
"""공정률 읽어 오기 (하루 네 번, GitHub Actions) → okjeong/progress.json
- dt : 옥정중앙역 디에트르 (DB 디에트르 공정률 페이지의 '진행공정률 NN%')
- a22: 양주옥정 A22블록(LH, PRJ-41630-0098) (더주택 사업 찾기 페이지의 사업 상세 '공사 NN.N %', 'YYYY년 M월 D일 기준')
- gw : 지웰엘리움양주덕계역 (신영지웰 공정 페이지의 '전체 공정률 NN.NN%', 달 = 공정 실적이 올라온 가장 최근 달)
- mo : GTX회천 대광로제비앙 모아엘가 (대광건영 공정 현황 페이지의 '전체 공정율 NN%', 페이지에 기준 날짜는 없음)
- pg : 회천중앙역 파라곤 (파라곤 공사 현황 페이지 속 자료 glPG_Master의 가장 최근 달 tot_rate, 화면에는 자바스크립트가 채움)
- ept: 양주덕정역 에피트 (HL디앤아이한라 에피트 공정 현황 페이지의 큰 숫자 'NN%', 월별 글에 'YY년 M월 말 기준 NN.NN% 공정'이 있으면 그 소수점 숫자와 달)
- a26: 양주회천 A26블록 (LH 청약플러스 공사진행현황에서 '회천'을 찾은 표의 A26 줄 '공정율', 표에 기준 날짜는 없음)
- hsf: 덕계역 한신더휴 포레스트 (한신더휴 공사진척 페이지의 막대그래프. 전체 공정률은 없고 공사별 숫자만 있어서, 진행 중인 공사를 parts에 함께 적음)
- yskj: 양주역 중흥S-클래스 (중흥건설 공사중인 현장 목록에서 '양주역세권 공동2BL' 칸의 '현장 YYYY년 MM월'과 '공정률 NN.NN%')
- gtx: 수도권 광역급행철도 C노선 (국가철도공단 건설사업 목록에서 이름에 'C노선'이 든 칸의 '공정률('YY.M월 기준)'과 '사업기간'. 목록 차례가 바뀔 수 있어 이름으로 찾음)
(7호선 옥정~포천 1공구 공정현황 게시판은 자동 접속 차단(자바스크립트 확인 화면)이 있어 읽지 않음 — 지도 버튼은 링크만)
읽기에 실패하면 그 항목은 지난 값을 그대로 둠. 값이 없으면 지도 버튼은 숫자 없이 보임.
"""
import json, re, html, datetime, sys, time, urllib.request

from steady import MISS, PART, report

OUT = 'okjeong/progress.json'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
DT_URL = 'https://www.db-detre.co.kr/web/constcomp/retrieve.do?compSeq=175'
A22_URL = 'https://the-housing.vercel.app/citizen/projects?id=PRJ-41630-0098&sido=metro'
GW_URL = 'https://www.g-well.co.kr/sales/constructionDetails.aspx?cpx_seq=42'
MO_URL = 'https://clickdk.com/bbs/board.php?bo_table=work&wr_id=54'
PG_URL = 'https://www.paragon.co.kr/pages/aptinfo/const_view.php?project_id=LI_yangju_a10-1'
EPT_URL = 'https://brand.hldni.com/sub/views/work/work_view?aidx=1efcf22b3c2563a883f2fa8610a4020'
A26_URL = 'https://apply.lh.or.kr/lhapply/land/cwsttList.do?bzdtNm=%ED%9A%8C%EC%B2%9C'   # bzdtNm = 회천
HSF_URL = 'https://www.hs-thehue.com:446/ver01/constinfo/constinfo001_view.asp?sCODE=2033500&DO=PROGRESS'
HSF_BARS = ('가설', '토공사', '골조', '마감', '준공')   # 막대 차례(이름은 배경 그림 안에 있음)
NAMES = {'dt': '옥정중앙역 디에트르', 'a22': '양주옥정 A22블록', 'gw': '지웰엘리움양주덕계역', 'mo': '모아엘가', 'pg': '회천중앙역 파라곤', 'ept': '양주덕정역 에피트', 'a26': '양주회천 A26블록', 'hsf': '덕계역 한신더휴', 'yskj': '양주역 중흥S-클래스', 'gtx': 'GTX-C'}   # 알림 메일에 적을 이름
LAST = ['']   # 마지막으로 받은 화면(숫자를 못 찾았을 때 무엇이 왔는지 기록에 보이게)
YSKJ_URL = 'https://www.s-class.co.kr/html/sub2/sub1.html'
GTX_URL = 'https://www.kr.or.kr/sub/info.do?m=05010402'
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)


def get(url, ref=None):
    LAST[0] = ''
    rq = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko-KR,ko;q=0.9', **({'Referer': ref} if ref else {})})
    for rest in (5, 15, 0):   # 끊기면 점점 길게 쉬었다가 다시
        try:
            with urllib.request.urlopen(rq, timeout=40) as r:
                raw, ct = r.read(), r.headers.get('Content-Type', '')
            break
        except Exception:
            if not rest:
                raise
            time.sleep(rest)
    m = re.search(r'charset=([\w-]+)', ct) or re.search(rb'charset=["\']?([\w-]+)', raw[:3000])
    enc = (m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1)) if m else 'utf-8'
    for e in (enc, 'utf-8', 'cp949'):
        try:
            LAST[0] = raw.decode(e)
            return LAST[0]
        except Exception:
            pass
    return raw.decode('utf-8', 'replace')


def text(page):
    page = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', page)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', page)))


def pct_after(t, keys, span=120):
    """keys 뒤 span 글자 안의 첫 'NN.N%' (실적·누계가 있으면 그쪽 우선)"""
    best = None
    for k in keys:
        for m in re.finditer(k, t):
            seg = t[m.end():m.end() + span]
            for pref in (r'실적[^0-9%]{0,20}', r'누계[^0-9%]{0,20}', r'전체[^0-9%]{0,20}', r''):
                n = re.search(pref + r'(\d{1,3}(?:\.\d{1,2})?)\s*%', seg)
                if n and 0 <= float(n.group(1)) <= 100:
                    return float(n.group(1))
    return best


def months(t):
    out = []
    for y, m in re.findall(r'(20\d\d)[-./년]\s*(\d{1,2})(?![\d])', t):
        if 1 <= int(m) <= 12 and (int(y), int(m)) <= (NOW.year, NOW.month):
            out.append((int(y), int(m)))
    return out


def read_dt():
    t = text(get(DT_URL))
    p = pct_after(t, [r'진행\s*공정률', r'공정률'], 60)
    if p is None:
        raise ValueError('디에트르: 공정률 숫자를 못 찾음')
    head = t[:t.find('공정률')] if '공정률' in t else t
    ms = months(head) or months(t)
    asof = '%d-%02d' % max(ms) if ms else None
    return p, asof


def read_a22():
    t = text(get(A22_URL))
    i = t.rfind('양주옥정(22블록)')   # 마지막 = 오른쪽 사업 상세(앞쪽은 목록 줄)
    if i < 0:
        raise ValueError('A22: 사업 이름을 못 찾음')
    m = re.search(r'공사\s*(\d{1,3}(?:\.\d{1,2})?)\s*%', t[i:i + 600])
    if not m or not 0 <= float(m.group(1)) <= 100:
        raise ValueError('A22: 공정률 숫자를 못 찾음')
    d = re.search(r'(20\d\d)년\s*(\d{1,2})월\s*(\d{1,2})일\s*기준', t)
    asof = '%s-%02d-%02d' % (d.group(1), int(d.group(2)), int(d.group(3))) if d else None
    return float(m.group(1)), asof


def read_gw():
    page = get(GW_URL)
    t = text(page)
    if not re.search(r'지웰\s*엘리움\s*양주\s*덕계역', t):
        raise ValueError('지웰엘리움: 단지 이름을 못 찾음')
    m = re.search(r'전체\s*공정률\s*:?\s*(\d{1,3}(?:\.\d{1,2})?)\s*%', t)
    if not m or not 0 <= float(m.group(1)) <= 100:
        raise ValueError('지웰엘리움: 공정률 숫자를 못 찾음')
    d = re.search(r"ajax_search\(\s*'(20\d\d)'\s*,\s*'(\d{1,2})'\s*\)", page)   # 페이지가 처음 펼치는 달 = 공정 실적이 올라온 가장 최근 달
    return float(m.group(1)), '%s-%02d' % (d.group(1), int(d.group(2))) if d else None


def read_mo():
    t = text(get(MO_URL))
    if '모아엘가' not in t:
        raise ValueError('모아엘가: 단지 이름을 못 찾음')
    m = re.search(r'전체\s*공정\s*[율률]\s*:?\s*(\d{1,3}(?:\.\d{1,2})?)\s*%', t)
    if not m or not 0 <= float(m.group(1)) <= 100:
        raise ValueError('모아엘가: 공정률 숫자를 못 찾음')
    return float(m.group(1)), None


def read_pg():
    page = get(PG_URL)
    if not re.search(r'회천중앙역\s*파라곤', text(page)):
        raise ValueError('파라곤: 단지 이름을 못 찾음')
    m = re.search(r'glPG_Master\s*=\s*(\[.*?\])\s*;', page, re.S)
    best = None
    for r in json.loads(m.group(1)) if m else []:
        ym, v = str(r.get('yearmonth') or ''), str(r.get('tot_rate') or '').strip().rstrip('%')
        if r.get('project_id') == 'LI_yangju_a10-1' and re.fullmatch(r'20\d\d(0[1-9]|1[0-2])', ym) and re.fullmatch(r'\d{1,3}(\.\d+)?', v) and float(v) <= 100:
            best = max(best or ('', 0), (ym, float(v)))
    if not best:
        raise ValueError('파라곤: 공정률 숫자를 못 찾음')
    return best[1], best[0][:4] + '-' + best[0][4:]


def read_ept():
    page = get(EPT_URL)
    t = text(page)
    if not re.search(r'양주\s*덕정역\s*에피트', t):
        raise ValueError('에피트: 단지 이름을 못 찾음')
    m = re.search(r'work_view_info_percent[^>]*>\s*(\d{1,3}(?:\.\d{1,2})?)\s*%', page)
    if not m or not 0 <= float(m.group(1)) <= 100:
        raise ValueError('에피트: 공정률 숫자를 못 찾음')
    p = float(m.group(1))
    d = re.search(r'(20\d\d)년\s*(\d{1,2})월\s*공사\s*진[행척]\s*현황', t)
    asof = '%s-%02d' % (d.group(1), int(d.group(2))) if d else None
    n = re.search(r'(?:20)?(\d\d)년\s*(\d{1,2})월\s*말?\s*기준\s*(\d{1,3}\.\d{1,2})\s*%\s*공정', t)   # 큰 숫자와 1 안쪽으로 맞을 때만(글이 지난달 것일 수 있음)
    if n and abs(float(n.group(3)) - p) < 1 and 1 <= int(n.group(2)) <= 12:
        p, asof = float(n.group(3)), '20%s-%02d' % (n.group(1), int(n.group(2)))
    return p, asof


def read_a26():
    for a, body in re.findall(r'(?s)<tr class="detailView"([^>]*)>(.*?)</tr>', get(A26_URL)):
        if '양주회천' in a and 'data-bnm="A26"' in a:
            m = re.search(r'(\d{1,3}(?:\.\d{1,2})?)\s*%', text(body))
            if m and float(m.group(1)) <= 100:
                return float(m.group(1)), None
    raise ValueError('A26: 공정률 숫자를 못 찾음')


def read_hsf():
    page = get(HSF_URL)
    if not re.search(r'덕계역\s*한신더휴\s*포레스트', text(page)):
        raise ValueError('한신더휴: 단지 이름을 못 찾음')
    v = [float(n) for n in re.findall(r'class="graph0 graph0[1-5]"[^>]*>\s*<div>\s*(\d{1,3}(?:\.\d{1,2})?)\s*%', page)]
    if len(v) != 5 or max(v) > 100:
        raise ValueError('한신더휴: 막대그래프 숫자 5개를 못 찾음')
    bars = list(zip(HSF_BARS, v))
    parts = [[k, p] for k, p in bars[2:] if 0 < p < 100] or [list([b for b in bars if b[1] >= 100][-1:] or bars[:1])[0]]
    d = re.search(r'<option[^>]*>\s*(20\d\d)년\s*(\d{1,2})월', page, re.I)   # 날짜 고르기의 맨 위 = 지금 보이는 가장 최근 달
    return parts[0][1], '%s-%02d' % (d.group(1), int(d.group(2))) if d else None, {'parts': [list(q) for q in parts]}


def read_yskj():
    page = get(YSKJ_URL)
    for name, body in re.findall(r'(?s)<h4>(.*?)</h4>(.*?)</dl>', page):
        if not re.search(r'양주역세권', name):
            continue
        t = text(body)
        m = re.search(r'공정률\s*(\d{1,3}(?:\.\d{1,3})?)\s*%', t)
        if not m or not 0 <= float(m.group(1)) <= 100:
            raise ValueError('양주역 중흥: 공정률 숫자를 못 찾음')
        d = re.search(r'현장\s*(20\d\d)년\s*(\d{1,2})월', t)
        return float(m.group(1)), '%s-%02d' % (d.group(1), int(d.group(2))) if d else None
    raise ValueError('양주역 중흥: 단지 이름을 못 찾음')


def read_gtx():
    for li in re.split(r'<li class="news"', get(GTX_URL))[1:]:
        if not re.search(r'광역급행철도\s*C\s*노선', text((re.search(r'(?s)<span class="title">(.*?)</span>', li) or [li, ''])[1])):
            continue
        rows = [(text(a), text(b).strip()) for a, b in re.findall(r'(?s)<dt[^>]*>(.*?)</dt>\s*<dd[^>]*>(.*?)</dd>', li)]
        k, val = next(((a, b) for a, b in rows if '공정률' in a), ('', ''))
        m = re.match(r'(\d{1,3}(?:\.\d{1,2})?)\s*%', val)
        if not m or float(m.group(1)) > 100:
            raise ValueError('GTX-C: 공정률 숫자를 못 찾음')
        d = re.search(r'(?:20)?(\d\d)\s*[.년]\s*(\d{1,2})\s*월?', k)
        if not d or not 1 <= int(d.group(2)) <= 12:
            raise ValueError('GTX-C: 기준 달을 못 찾음')
        term = next((b for a, b in rows if '사업기간' in a.replace(' ', '')), '')
        return float(m.group(1)), '20%s-%02d' % (d.group(1), int(d.group(2))), {'term': term} if term else {}
    raise ValueError('GTX-C: 사업 이름을 못 찾음')


def main():
    try:
        cur = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        cur = {}
    new, bad = dict(cur), []
    for key, fn in (('dt', read_dt), ('a22', read_a22), ('gw', read_gw), ('mo', read_mo), ('pg', read_pg), ('ept', read_ept), ('a26', read_a26), ('hsf', read_hsf), ('yskj', read_yskj), ('gtx', read_gtx)):
        try:
            p, asof, *more = fn()
            more = more[0] if more else {}
            old = cur.get(key) or {}
            new[key] = {'pct': p, 'asof': asof, **more, 'checked': NOW.strftime('%Y-%m-%d %H:%M')}
            if old.get('pct') == p and old.get('asof') == asof and all(old.get(k) == q for k, q in more.items()):
                new[key]['checked'] = old.get('checked', new[key]['checked'])   # 같은 값이면 파일을 안 바꿈(쓸데없는 커밋 방지)
            print(key, 'OK', p, asof, more or '')
        except Exception as e:
            print(key, '실패(지난 값 유지):', e, '| 받은 화면:' if LAST[0] else '', text(LAST[0])[:150])
            bad.append(NAMES[key])
    if new != cur:
        json.dump(new, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(OUT, 'a').write('\n')
        print('바뀜')
    else:
        print('그대로')
    report(bad)
    return 0 if not bad else PART if len(bad) < len(NAMES) else MISS


if __name__ == '__main__':
    sys.exit(main())
