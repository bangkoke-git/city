import json,os,urllib.parse,urllib.request,time
key=os.environ['DATA_GO_KR_KEY'].strip(); key=key if '%' in key else urllib.parse.quote(key,safe='')
def call(**q):
    q=dict(dict(type='JSON',numOfRows=100,pageNo=1),**q)
    for path in ('ppltnDataStus/selectPpltnDataStus',):
        for n in range(3):
            try:
                with urllib.request.urlopen(f'https://apis.data.go.kr/1741000/{path}?serviceKey={key}&'+urllib.parse.urlencode(q),timeout=25) as r: t=r.read().decode('utf-8','replace')
                break
            except Exception as e: t=f'{type(e).__name__} {getattr(e,"code","")}'; time.sleep(2)
        t=t.replace(key,'KEY')
        try:
            j=json.loads(t); j=j.get('Response') or j.get('response') or j; it=(j.get('items') or {}).get('item') or []; it=[it] if isinstance(it,dict) else it
            print(q,'head',json.dumps(j.get('head'),ensure_ascii=False),'n',len(it))
            for x in it[:3]: print('   ',json.dumps({k:v for k,v in x.items() if not any(c.isdigit() for c in k)},ensure_ascii=False))
        except Exception: print(q,'RAW',t[:300])
Y,S,U='4163000000','1100000000','4115000000'
for lv in (1,2,3,4):
    for a,b in ((Y,S),(Y,U),('4163057000','1135000000'),('4163057000','0000000000')):
        call(mvinAdmmCd=a,mvtAdmmCd=b,srchFrYm='202611',srchToYm='202611',lv=lv)
