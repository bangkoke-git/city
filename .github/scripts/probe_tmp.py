import os,sys,json,re,urllib.request,urllib.parse,collections,gzip,base64,concurrent.futures as cf
sys.path.insert(0,'.github/scripts')
K=os.environ['DATA_GO_KR_KEY'].strip(); K=K if '%' in K else urllib.parse.quote(K,safe='')
what=sys.argv[1]
def get(u,**q):
    for n in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(u+'?serviceKey='+K+'&'+urllib.parse.urlencode(q),headers={'User-Agent':'Mozilla/5.0'}),timeout=20 if what.startswith('er') else 60) as f: return f.read().decode('utf-8','replace')
        except urllib.error.HTTPError as e: r='HTTP %d '%e.code+e.read().decode('utf-8','replace')[:300]
        except Exception as e: r='ERR '+type(e).__name__
    return r.replace(K,'KEY')
def dump(tag,s):
    b=base64.b64encode(gzip.compress(s.encode())).decode(); print('BEGIN',tag,len(s),len(b))
    for i in range(0,len(b),4000): print('@'+tag+'@'+b[i:i+4000])
    print('END',tag,flush=True)
what=sys.argv[1]
if what.startswith('er'):
    U='https://apis.data.go.kr/B552657/ErmctInfoInqireService/'
    J=[('BED',U+'getEmrrmRltmUsefulSckbdInfoInqire',dict(STAGE1='경기도',numOfRows=200,pageNo=1)),('BEDY',U+'getEmrrmRltmUsefulSckbdInfoInqire',dict(STAGE1='경기도',STAGE2='양주시',numOfRows=50,pageNo=1)),('LIST',U+'getEgytListInfoInqire',dict(Q0='경기도',numOfRows=200,pageNo=1)),('LOC',U+'getEgytLcinfoInqire',dict(WGS84_LON='127.06',WGS84_LAT='37.83',numOfRows=30,pageNo=1))]
    with cf.ThreadPoolExecutor(4) as ex:
        for j,r in zip(J,ex.map(lambda j:get(j[1],**j[2]),J)): dump(what+j[0],r)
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

if what=='full':
    import subprocess
    r=subprocess.run([sys.executable,'.github/scripts/deal.py'],capture_output=True,text=True); print('끝',r.returncode,r.stderr[-1500:].replace(K,'KEY')); print('\n'.join(r.stdout.splitlines()[-6:])[:3000])
    dump('fdeal',open('okjeong/deal.json').read()); dump('fall',open('okjeong/deal_all.json').read())

if what=='live':
    import time
    def w(p):
        t=time.time()
        try: r=urllib.request.urlopen(urllib.request.Request('https://yangju-live.yangju3d.workers.dev/'+p,headers={'User-Agent':'Mozilla/5.0','Origin':'https://bangkoke-git.github.io'}),timeout=40).read().decode()
        except Exception as e: r='ERR '+type(e).__name__+str(getattr(e,'code',''))
        print(p,round(time.time()-t,2),'초',len(r)); return r
    a=w('e'); a=w('e'); dump('wh',w('h')); time.sleep(130); b=w('e'); dump('we',b); dump('st',get('https://apis.data.go.kr/B552584/EvCharger/getChargerStatus',pageNo=1,numOfRows=9999,zcode='41',zscode='41630',dataType='JSON',period=10)); dump('raw',get('https://apis.data.go.kr/B552584/EvCharger/getChargerInfo',pageNo=1,numOfRows=9999,zcode='41',zscode='41630',dataType='JSON'))
    print(a[:80],b[:80])
if what=='files':
    dump('evj',open('okjeong/ev.json').read()); dump('erj',open('okjeong/er.json').read())
