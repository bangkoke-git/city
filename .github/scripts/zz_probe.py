import json, os, collections, urllib.parse, urllib.request, re, time, sys
import kid
S={}
import gzip,base64
D0=set()
def dump():
    for k in list(S):
        if k in D0: continue
        D0.add(k); b=base64.b64encode(gzip.compress(json.dumps(S[k],ensure_ascii=False).encode())).decode()
        for i in range(0,len(b),30000): print('@@',k,i//30000,b[i:i+30000],flush=True)

def raw(u,**q):
    k=urllib.parse.unquote(os.environ['DATA_GO_KR_KEY']).strip()
    for n in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode({'serviceKey':k,**q}),headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r: return r.read().decode('utf-8','replace')
        except urllib.error.HTTPError as e: err=f'HTTP {e.code} '+e.read().decode('utf-8','replace')[:200].replace(k,'***')
        except Exception as e: err=type(e).__name__
        time.sleep(3*n+1)
    return 'ERR '+err
def part(f):
    try: f()
    except BaseException as e: print('FAIL',f.__name__,type(e).__name__,str(e)[:200],flush=True)
def st():
    A=kid.stores(); L=kid.LIFE; print('stores',len(L),sorted(L[0]))
    keep=('bizesId','bizesNm','brchNm','indsLclsNm','indsMclsNm','indsSclsNm','rdnmAdr','bldNm','dongNo','flrNo','hoNo','lon','lat','bldMngNo')
    S['stores']=[[i.get(k) or '' for k in keep] for i in L]
    for k in keep: print(k,sum(bool(i.get(k)) for i in L))
def permit():
    grp=''
    for u in ('animal_hospitals','fitness_centers','swimming_pools','public_baths','optical_shops','laundries','bakeries','rest_cafes_v2','beauty_salons_v2','general_restaurants_v2'):
        R=[]; t0=time.time(); f={'cond[OPN_ATMY_GRP_CD::EQ]':grp} if grp else {'cond[ROAD_NM_ADDR::LIKE]':'경기도 양주시'}
        for p in range(1,120):
            t1=time.time(); t=raw(f'https://apis.data.go.kr/1741000/{u}/info',pageNo=p,numOfRows=100,returnType='json',**f)
            try: b=json.loads(t)['response']['body']; I=b['items']['item'] if b.get('items') else []
            except Exception as e: print(u,p,t[:300],flush=True); break
            I=[I] if isinstance(I,dict) else I; R+=I
            if p==1: print(u,b['totalCount'],round(time.time()-t1,1),sorted(I[0]) if I and not grp else '',flush=True)
            if len(R)>=int(b['totalCount']) or not I: break
        if not grp and R: grp=collections.Counter(r.get('OPN_ATMY_GRP_CD') for r in R).most_common(1)[0][0]; print('grp',grp)
        S[u]=[{k:v for k,v in r.items() if k in ('OPN_ATMY_GRP_CD','MNG_NO','ROAD_NM_ADDR','LOTNO_ADDR','BPLC_NM','DTL_SALS_STTS_NM','SALS_STTS_NM','SALS_STTS_CD','LCPMT_YMD','CLSBIZ_YMD','CRD_INFO_X','CRD_INFO_Y','BZSTAT_SE_NM','SNTTN_BZSTAT_NM','LAST_MDFCN_PNT','ROBIZ_YMD')} for r in R]; dump()
        print(u,len(R),round(time.time()-t0),collections.Counter(r.get('SALS_STTS_NM') for r in R),collections.Counter((r.get('LCPMT_YMD') or '')[:7] for r in R if (r.get('LCPMT_YMD') or '')[:4]=='2026'),flush=True)
def hosp():
    R=[]
    for p in range(1,6):
        L=kid.hget('hospInfoServicev2/getHospBasisList',sidoCd='310000',sgguCd='311500') if 0 else None
        break
    y=kid.ykiho('양주예쓰병원'); i=[q for q in kid.hget('hospInfoServicev2/getHospBasisList',yadmNm='양주예쓰병원')][0]; print({k:v for k,v in i.items() if k!='ykiho'})
    sg=i['sgguCd']
    for p in range(1,12):
        L=kid.call(kid.HIRA+'hospInfoServicev2/getHospBasisList','DATA_GO_KR_KEY','serviceKey',kid.hread,numOfRows='100',pageNo=str(p),sgguCd=sg); R+=L
        if len(L)<100: break
    print('hira',len(R),collections.Counter(q.get('clCdNm') for q in R)); S['hira']=R
def npay():
    for op in ('getNonPaymentItemHospDtlList','getNonPaymentItemHospList2','getNonPaymentItemHospList'):
        print(op,re.sub(r'<ykiho>.*?</ykiho>','',raw('https://apis.data.go.kr/B551182/nonPaymentDamtInfoService/'+op,pageNo=1,numOfRows=2,yadmNm='양주예쓰병원'))[:1200],flush=True)
    for q in S.get('hira',[]):
        if q.get('clCdNm') in ('종합병원','병원','요양병원','정신병원','치과병원','한방병원','상급종합'):
            t=raw('https://apis.data.go.kr/B551182/nonPaymentDamtInfoService/getNonPaymentItemHospDtlList',pageNo=1,numOfRows=1000,ykiho=q['ykiho'])
            print(q['yadmNm'],q['clCdNm'],re.findall(r'<totalCount>(\d+)',t),t[:80].replace('\n','')); S.setdefault('npay',{})[q['yadmNm']]=t
def dtl():
    ex=[q for q in S['hira'] if q.get('clCdNm') in ('의원','치과의원','한의원')][::40][:8]
    for q in ex:
        for op in ('getDtlInfo2.8','getMedOftInfo2.8','getSpcSbjtSdrInfo2.8'):
            print(q['yadmNm'],op,raw(kid.HIRA+'MadmDtlInfoService2.8/'+op,ykiho=q['ykiho'],numOfRows=50,pageNo=1)[-900:].replace('\n','')[:900],flush=True)
ok=0
for u in ('https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong','https://apis.data.go.kr/B551182/hospInfoServicev2/getHospBasisList'):
    try: urllib.request.urlopen(u,timeout=12); ok+=1
    except urllib.error.HTTPError: ok+=1
    except Exception as e: print('안 됨',type(e).__name__)
if not ok: sys.exit('이 컴퓨터는 안 받아 줌')
for f in {'a':(st,hosp,npay,dtl),'b':(permit,)}[sys.argv[1]]: part(f); dump()
