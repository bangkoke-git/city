#!/usr/bin/env python3
"""공정률 읽어 오기 (하루 한 번, GitHub Actions) → okjeong/progress.json
- dt : 옥정중앙역 디에트르 (DB 디에트르 공정률 페이지의 '진행공정률 NN%')
(7호선 옥정~포천 1공구 공정현황 게시판은 자동 접속 차단(자바스크립트 확인 화면)이 있어 읽지 않음 — 지도 버튼은 링크만)
읽기에 실패하면 그 항목은 지난 값을 그대로 둠. 값이 없으면 지도 버튼은 숫자 없이 보임.
"""
import json, re, html, datetime, urllib.request

OUT = 'okjeong/progress.json'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'
DT_URL = 'https://www.db-detre.co.kr/web/constcomp/retrieve.do?compSeq=175'
KST = datetime.timezone(datetime.timedelta(hours=9))
NOW = datetime.datetime.now(KST)


def get(url, ref=None):
    rq = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Language': 'ko-KR,ko;q=0.9', **({'Referer': ref} if ref else {})})
    with urllib.request.urlopen(rq, timeout=40) as r:
        raw, ct = r.read(), r.headers.get('Content-Type', '')
    m = re.search(r'charset=([\w-]+)', ct) or re.search(rb'charset=["\']?([\w-]+)', raw[:3000])
    enc = (m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1)) if m else 'utf-8'
    for e in (enc, 'utf-8', 'cp949'):
        try:
            return raw.decode(e)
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


def main():
    try:
        cur = json.load(open(OUT, encoding='utf-8'))
    except Exception:
        cur = {}
    new = dict(cur)
    for key, fn in (('dt', read_dt),):
        try:
            p, asof = fn()
            old = cur.get(key) or {}
            new[key] = {'pct': p, 'asof': asof, 'checked': NOW.strftime('%Y-%m-%d %H:%M')}
            if old.get('pct') == p and old.get('asof') == asof:
                new[key]['checked'] = old.get('checked', new[key]['checked'])   # 같은 값이면 파일을 안 바꿈(쓸데없는 커밋 방지)
            print(key, 'OK', p, asof)
        except Exception as e:
            print(key, '실패(지난 값 유지):', e)
    if new != cur:
        json.dump(new, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        open(OUT, 'a').write('\n')
        print('바뀜')
    else:
        print('그대로')


if __name__ == '__main__':
    main()
