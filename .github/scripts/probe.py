"""병원 자료가 받아지는지 읽어 보기만 함(시험용, main에는 올리지 않음). 인증키는 찍지 않음"""
import os, re, urllib.error, urllib.parse, urllib.request
K = urllib.parse.unquote(os.environ.get('DATA_GO_KR_KEY', ''))


def hide(t):
    for k in {K, urllib.parse.quote(K, safe=''), urllib.parse.quote_plus(K)} - {''}:
        t = t.replace(k, '***')
    return t


def get(path, **q):
    u = 'https://apis.data.go.kr/' + path + '?' + urllib.parse.urlencode({**q, 'serviceKey': K})
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30) as r:
                return r.status, hide(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            return e.code, hide(e.read().decode('utf-8', 'replace'))
        except Exception as e:
            err = type(e).__name__
    return 0, err


s, t = get('B551182/hospInfoServicev2/getHospBasisList', xPos='127.0750', yPos='37.8150', radius='8000', dgsbjtCd='11', numOfRows='300')
print('===== 심평원 소아청소년과 진료 병원', s, len(t), re.findall('<totalCount>.*?</totalCount>', t))
if '<item>' not in t:
    print(t[:600])
for i in re.findall('(?s)<item>(.*?)</item>', t):
    d = dict(re.findall(r'<(\w+)>([^<]*)</', i))
    print('|'.join(d.get(k, '') for k in ('yadmNm', 'clCdNm', 'addr', 'telno', 'XPos', 'YPos', 'distance', 'ykiho')))
for n, op, q in (('병의원', 'getHsptlMdcncListInfoInqire', {'QD': 'D002'}), ('달빛', 'getBabyListInfoInqire', {})):
    s, t = get('B552657/HsptlAsembySearchService/' + op, Q0='경기도', Q1='양주시', numOfRows='3', **q)
    print('===== 중앙의료원', n, s, len(t)); print(t[:1500])
