import os,sys,json,re,urllib.request,urllib.parse,collections,gzip,base64,concurrent.futures as cf
sys.path.insert(0,'.github/scripts')
K=os.environ['DATA_GO_KR_KEY'].strip(); K=K if '%' in K else urllib.parse.quote(K,safe='')
def get(u,**q):
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u+'?serviceKey='+K+'&'+urllib.parse.urlencode(q),headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as f: return f.read().decode('utf-8','replace')
        except urllib.error.HTTPError as e: r='HTTP %d '%e.code+e.read().decode('utf-8','replace')[:300]
        except Exception as e: r='ERR '+type(e).__name__
    return r.replace(K,'KEY')
def dump(tag,s):
    b=base64.b64encode(gzip.compress(s.encode())).decode(); print('BEGIN',tag,len(s),len(b))
    for i in range(0,len(b),4000): print('@'+tag+'@'+b[i:i+4000])
    print('END',tag,flush=True)
what=sys.argv[1]
if what=='er':
    for op in ('getEmrrmRltmUsefulSckbdInfoInqire','getEgytListInfoInqire'):
        for a,b in (('경기도','양주시'),('경기도','의정부시'),('경기도','동두천시'),('경기도','포천시'),('경기도','남양주시')):
            dump(op[3:8]+b,get('https://apis.data.go.kr/B552657/ErmctInfoInqireService/'+op,STAGE1=a,STAGE2=b,Q0=a,Q1=b,numOfRows=50,pageNo=1))
    dump('erall',get('https://apis.data.go.kr/B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire',STAGE1='경기도',numOfRows=200,pageNo=1))
if what=='ev':
    dump('evinfo',get('https://apis.data.go.kr/B552584/EvCharger/getChargerInfo',pageNo=1,numOfRows=9999,zcode='41',zscode='41630',dataType='JSON'))
    dump('evstat',get('https://apis.data.go.kr/B552584/EvCharger/getChargerStatus',pageNo=1,numOfRows=9999,period=10,zcode='41',zscode='41630',dataType='JSON'))
if what=='deal':
    import fee
    from deal import months
    def one(ym):
        try:
            rows,p=[],1
            while True:
                b=fee.call('RTMSDataSvcAptTradeDev','getRTMSDataSvcAptTradeDev',LAWD_CD=fee.SIGUNGU,DEAL_YMD=ym,numOfRows=1000,pageNo=p); g=fee.items(b); rows+=g
                if len(rows)>=int(fee.num(b.get('totalCount'))) or not g: return rows
                p+=1
        except Exception as e: return [{'err':str(e),'ym':ym}]
    with cf.ThreadPoolExecutor(3) as ex: R=[r for x in ex.map(one,list(months())) for r in x]
    dump('deal',json.dumps(R,ensure_ascii=False,separators=(',',':')))
