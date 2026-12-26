"""잠깐 쓰는 조사(PR 전에 지움): 양주시 학원·의료기관·약국이 문을 연 해 세기. 주소·인증키는 찍지 않음"""
import collections, json, re, sys, os
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kid
H = {}
def dong(t):
    m = re.search(r'\(([가-힣0-9]+동)', t or '') or re.search(r'양주시 (?:\S+[읍면] )?(\S+동)', t or '')
    return m.group(1) if m else '?'
try:
    A = json.load(open('okjeong/kid.json'))['a']; pos = {re.sub(r'\s', '', r[0]): (r[2], r[3], r[5]) for r in A}
    out = []
    for i in kid.neis():
        n = re.sub(r'\s', '', i['ACA_NM']); p = pos.get(n)
        out.append([i.get('ESTBL_YMD'), i.get('REG_YMD'), i.get('REG_STTUS_NM'), i.get('REALM_SC_NM'), *(p or (None, None, ''))])
    print('ACA', json.dumps(out, ensure_ascii=False, separators=(',', ':')))
except Exception as e:
    print('학원', type(e).__name__, str(e)[:80])
def read(b):
    r = ET.fromstring(b)
    if r.findtext('.//resultCode') not in ('00', '0'):
        raise kid.No('응답 ' + str(r.findtext('.//resultCode')))
    return [{c.tag: c.text for c in i} for i in r.iter('item')], int(r.findtext('.//totalCount') or 0)
for name, op in (('HOS', 'hospInfoServicev2/getHospBasisList'), ('PHA', 'pharmacyInfoService/getParmacyBasisList')):
    try:
        L, n = [], 1
        while True:
            I, t = kid.call(kid.HIRA + op, 'DATA_GO_KR_KEY', 'serviceKey', read, tries=3, numOfRows='500', pageNo=str(n), sidoCd='310000', **({'emdongNm': ''} if 0 else {}), sgguCd='312500')
            L += I; n += 1
            if len(L) >= t or not I or n > 8:
                break
        print(name, t, collections.Counter(i.get('sgguCdNm') for i in L).most_common(3))
        L = [i for i in L if '양주' in (i.get('sgguCdNm') or '') and '남양주' not in (i.get('sgguCdNm') or '')]
        print(name, json.dumps([[i.get('estbDd'), i.get('clCdNm'), i.get('XPos'), i.get('YPos')] for i in L], ensure_ascii=False, separators=(',', ':')))
    except Exception as e:
        print(name, type(e).__name__, str(e)[:80])
