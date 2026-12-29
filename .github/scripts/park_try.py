import os,re,json,html,time,urllib.request,urllib.parse
k=os.environ['DATA_GO_KR_KEY'].strip(); K=k if '%' in k else urllib.parse.quote(k,safe='')
import http.cookiejar
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def get(u,data=None,n=4):
    for i in range(n):
        try:
            with op.open(urllib.request.Request(u,data=data,headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.data.go.kr/data/15012896/standard.do'}),timeout=60) as f: return f.status,dict(f.headers),f.read()
        except Exception as e: w=(type(e).__name__,getattr(e,'code','')); time.sleep(3)
    return w,{},b''
hid=lambda s:s.replace(k,'***').replace(K,'***')
for q in ('&insttNm='+urllib.parse.quote('경기도 양주시'),'&instt_nm='+urllib.parse.quote('경기도 양주시'),''):
    s,h,b=get(f'https://api.data.go.kr/openapi/tn_pubr_prkplce_info_api?serviceKey={K}&pageNo=1&numOfRows=100&type=json{q}',n=2)
    print('API',q[:10],s,len(b),hid(b[:300].decode('utf8','replace')))
s,h,b=get('https://www.data.go.kr/data/15012896/standard.do'); t=b.decode('utf8','replace'); print('page',s,len(b))
for r in (r'fn_\w+\([^)]*\)',r'[\w/]+\.do\b[^"\'<> ]{0,120}',r'publicDataDetailPk[^&;<]{0,90}',r'atchFileId[^&;<]{0,60}',r'uddi[^"\'<> ]{0,60}'):
    print(r,sorted(set(re.findall(r,t)))[:40])
for m in re.finditer(r'<form.*?</form>',t,re.S): print('FORM',re.sub(r'\s+',' ',re.sub(r'<option.*?</option>','',m[0],flags=re.S))[:900])
for m in re.finditer(r'(function fn_\w*[dD]own\w*|function fn_\w*[sS]earch\w*)[^}]*\}',t): print('FN',re.sub(r'\s+',' ',m[0])[:700])
print(re.findall(r'<script[^>]+src="([^"]+)"',t)[:40])
S,h,b=get(f'https://apis.data.go.kr/B553881/Parking_v1/PrkRealtimeInfo_v1?serviceKey={K}&pageNo=1&numOfRows=100&format=2&sidoCd=41&sigunguCd=41630'); print('REAL',S,hid(b[:900].decode('utf8','replace')))
for i in (15161746,15161468):
    s,h,b=get(f'https://www.data.go.kr/data/{i}/fileData.do'); t=b.decode('utf8','replace'); print(i,s,sorted(set(re.findall(r'fn_fileDataDown\([^)]*\)',t)))[:3],re.findall(r'업데이트[^가-힣]*|20\d\d-\d\d-\d\d',t)[:6])
