"""잠깐 쓰는 조사(PR 전에 지움): 양주시 병원·의원이 문을 연 해 세기. 주소·인증키는 찍지 않음"""
import collections, json, os, sys
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kid
def read(b):
    r = ET.fromstring(b)
    if r.findtext('.//resultCode') not in ('00', '0'):
        raise kid.No('응답 ' + str(r.findtext('.//resultCode')))
    return [{c.tag: c.text for c in i} for i in r.iter('item')], int(r.findtext('.//totalCount') or 0)
L = []
for d in '옥정동 율정동 고암동 덕정동 회정동 덕계동 삼숭동 만송동 광사동 고읍동 회암동 봉양동'.split():
    try:
        I, t = kid.call(kid.HIRA + 'hospInfoServicev2/getHospBasisList', 'DATA_GO_KR_KEY', 'serviceKey', read, tries=3, numOfRows='500', pageNo='1', emdongNm=d)
        I = [i for i in I if '양주시' in (i.get('addr') or '') and '남양주' not in i['addr']]; L += I; print(d, t, len(I))
    except Exception as e:
        print(d, type(e).__name__, str(e)[:80])
print('HOS', json.dumps([[i.get('estbDd'), i.get('clCdNm'), i.get('XPos'), i.get('YPos')] for i in L], ensure_ascii=False, separators=(',', ':')))
