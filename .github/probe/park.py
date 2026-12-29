import os,json,urllib.request,urllib.parse,urllib.error,time,threading
k=os.environ['DATA_GO_KR_KEY'].strip(); k=k if '%' in k else urllib.parse.quote(k,safe='')
def call(op,**q):
    u=f'https://apis.data.go.kr/B553881/Parking_v1/{op}?serviceKey={k}&'+urllib.parse.urlencode(dict(pageNo=1,numOfRows=300,format=2,**q))
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=20) as f: return f.status,f.read().decode('utf-8','replace')
    except urllib.error.HTTPError as e: return e.code,e.read().decode('utf-8','replace')
    except OSError as e: return type(e).__name__,''
def show(tag,op,q):
    for _ in range(2):
        c,t=call(op,**q)
        if c in (200,401,403): break
    try:
        j=json.loads(t); L=next((v for v in j.values() if isinstance(v,list)),[])
        out=f"{tag} {op} {c} code={j.get('resultCode')} {j.get('resultMsg')} total={j.get('totalCount')} rows={len(L)}\n"+'\n'.join(json.dumps(r,ensure_ascii=False) for r in L[:150 if q.get('sigunguCd')=='41630' else 3])
    except ValueError: out=f'{tag} {op} {c} {t[:300]!r}'
    print(out.replace(k,'***'),flush=True)
def dl(pk,uddi):
    ua={'User-Agent':'Mozilla/5.0'}
    for n in range(3):
        try:
            o=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=ua),timeout=20).read()
            j=o(f'https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?publicDataPk={pk}&publicDataDetailPk={uddi}').decode()
            import re; a=re.search(r'FILE_\d+',j)[0]; b=o(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={a}&fileDetailSn=1')
            print('file',pk,a,len(b),'try',n+1,flush=True); return
        except Exception as e: print('file',pk,type(e).__name__,flush=True)
T=[]
for tag,q in (('yangju',{'sidoCd':'41','sigunguCd':'41630'}),('all',{})):
    for op in ('PrkSttusInfo_v1','PrkOprInfo_v1','PrkRealtimeInfo_v1'): T.append(threading.Thread(target=show,args=(tag,op,q)))
for a in (('15161746','uddi:88f2620d-503e-4222-af0c-808a8378bcf6'),('15161468','uddi:69515df8-69ea-47ca-a522-83458cfe3955'),('15161812','uddi:1827e3bf-c5a2-4e27-acb4-9e41be5c8018')): T.append(threading.Thread(target=dl,args=a))
[t.start() for t in T]; [t.join() for t in T]
