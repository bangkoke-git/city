import json,os,urllib.parse,urllib.request,time,collections,re
from concurrent.futures import ThreadPoolExecutor
key=os.environ['DATA_GO_KR_KEY'].strip(); key=key if '%' in key else urllib.parse.quote(key,safe='')
def call(a,lv,fr,to,page):
    q=urllib.parse.urlencode(dict(type='JSON',numOfRows=100,pageNo=page,mvinAdmmCd='4163000000',mvtAdmmCd=a,srchFrYm=fr,srchToYm=to,lv=lv))
    for n in range(6):
        try:
            with urllib.request.urlopen(f'https://apis.data.go.kr/1741000/ppltnDataStus/selectPpltnDataStus?serviceKey={key}&'+q,timeout=30) as r: j=json.loads(r.read().decode())
            j=j.get('Response') or j.get('response') or j; h=j['head']
            if h['resultCode'] not in('0','3'): raise ValueError(h['resultMsg'])
            it=(j.get('items') or {}).get('item') or []
            return int(h['totalCount']),[it] if isinstance(it,dict) else it
        except Exception as e: w=type(e).__name__; time.sleep(2+2*n)
    raise SystemExit('실패 '+a+fr+w)
def alls(a,lv,fr,to):
    t,L=call(a,lv,fr,to,1); p=1
    while len(L)<t: p+=1; m=call(a,lv,fr,to,p)[1]; L=L+m; assert m
    return a,lv,fr,t,L
S='11 26 27 28 29 30 31 36 41 43 44 46 47 48 50 51 52 12 13'.split(); Q=[('202512','202602'),('202603','202605'),('202606','202608'),('202609','202611')]
J=[(s+'00000000',lv,*q) for s in S for lv in ((2,3) if s in ('11','41') else (3,)) for q in Q]
with ThreadPoolExecutor(8) as p: R=list(p.map(lambda j:alls(*j),J))
num=lambda x:int(x['totNmprCnt'])
tot=collections.defaultdict(lambda:[0,0]); ym=collections.Counter()
c2=collections.Counter(); c3=collections.defaultdict(collections.Counter); d3=collections.defaultdict(collections.Counter)
A={'옥정1동':'옥정','옥정2동':'옥정','회천2동':'회천','회천1동':'덕정','회천3동':'덕정','양주2동':'고읍'}
nm=lambda x:x['mvtCtpvNm']+' '+(x.get('mvtSggNm') or '').split(' ')[0]
for a,lv,fr,t,L in R:
    for x in L:
        tot[a][lv-2]+=num(x)
        if lv==2: c2[nm(x)]+=num(x); ym[x['statsYm']]+=num(x)
        else:
            for g in ('전체',A.get(x.get('mvinDongNm'),'그밖')): c3[g][nm(x)]+=num(x); d3[g][nm(x)+' '+(x.get('mvtDongNm') or '')]+=num(x)
print('도별 lv2/lv3',dict(tot)); print('달',sorted(ym.items()))
print('다름',[(k,v,c3['전체'][k]) for k,v in c2.items() if v!=c3['전체'][k]][:10],len(c2))
for g in ('전체','옥정','회천','덕정','고읍'):
    print('##',g,'합',sum(c3[g].values())); print(' 시군구',c3[g].most_common(13)); print(' 동',d3[g].most_common(16))
