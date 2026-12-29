"""양주 주차장 자료 확인. 민영은 이름에 개인 이름이 섞여 있어 기록에는 합계만 찍음"""
import os,json,re,time,collections,urllib.request,urllib.parse
from concurrent.futures import ThreadPoolExecutor
k=os.environ['DATA_GO_KR_KEY'].strip(); k=k if '%' in k else urllib.parse.quote(k,safe='')
def call(op,p=1,n=1000):
    u=f'https://apis.data.go.kr/B553881/Parking_v1/{op}?serviceKey={k}&'+urllib.parse.urlencode(dict(pageNo=p,numOfRows=n,format=2,sidoCd=41,sigunguCd=41630))
    for _ in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as f: j=json.loads(f.read())
            return int(j['totalCount']),next((v for v in j.values() if isinstance(v,list)),[])
        except Exception as e: w=type(e).__name__; time.sleep(1)
    print('fail',op,p,w); return 0,[]
def real(tag):
    for r in call('PrkRealtimeInfo_v1')[1]: print('real',tag,time.strftime('%H:%M:%S',time.gmtime()),r['prk_plce_nm'],r['pkfc_Available_ParkingLots_total'],'/',r['pkfc_ParkingLots_total'])
real('a')
with ThreadPoolExecutor(4) as ex:
    S=[r for x in ex.map(lambda p:call('PrkSttusInfo_v1',p)[1],range(1,15)) for r in x]
    O=[r for x in ex.map(lambda p:call('PrkOprInfo_v1',p)[1],range(1,15)) for r in x]
O={r['prk_center_id']:r for r in O}
ids={r['prk_center_id'] for r in S}
print('rows',len(S),'unique',len(ids),'opr',len(O),collections.Counter(r['prk_manage_agent_nm'] for r in S))
num=lambda v:int(float(v or 0)) if re.fullmatch(r'[\d.]+',str(v or '0')) else 0
D=['옥정동','율정동','고암동','회암동','회정동','덕정동','덕계동','고읍동','광사동','만송동','삼숭동','남방동','마전동','봉양동']
dong=lambda r:next((d for d in D if d in r['prk_plce_adres']),'기타')
fee=lambda r:sum(num((O.get(r['prk_center_id'],{}).get(a) or {}).get(b)) for a,b in (('basic_info','parking_chrge_bs_chrge'),('basic_info','parking_chrge_adit_unit_chrge'),('fxamt_info','parking_chrge_one_day_chrge'),('fxamt_info','parking_chrge_mon_unit_chrge')))
for r in S:
    if r['prk_manage_agent_nm']!='민영':
        o=O.get(r['prk_center_id'],{}); b=o.get('basic_info') or {}; f=o.get('fxamt_info') or {}
        print('PUB',r['prk_manage_agent_nm'],r['prk_center_id'],r['prk_plce_nm'],r['prk_plce_adres'],r['prk_cmprt_co'],r['prk_plce_entrc_la'][:9],r['prk_plce_entrc_lo'][:9],r['parkng_chrge_se_nm'],'fee',o.get('opertn_bs_free_time'),*b.values(),*f.values())
P=[r for r in S if r['prk_manage_agent_nm']=='민영']
kind=lambda r:r['prk_center_id'].split('-')[1]
print('민영 kind',collections.Counter(map(kind,P)).most_common(12))
for d in D+['기타']:
    L=[r for r in P if dong(r)==d]; print('민영',d,len(L),'10면+',sum(num(r['prk_cmprt_co'])>=10 for r in L),'50면+',sum(num(r['prk_cmprt_co'])>=50 for r in L),'요금값',sum(fee(r)>0 for r in L),'이름없음',sum(len(r['prk_plce_nm'].strip())<2 for r in L))
H=re.compile(r'주택|아파트|다가구|\(')
for r in P:
    if (fee(r)>0 or '주차장' in r['prk_plce_nm']) and not H.search(r['prk_plce_nm']): print('PRV',r['prk_plce_nm'],dong(r),r['prk_cmprt_co'],'fee',fee(r))
real('b')
