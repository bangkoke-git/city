import re,time,urllib.request,urllib.parse,http.cookiejar
op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
S='https://www.data.go.kr'
def get(u,data=None,n=4):
    for i in range(n):
        try:
            with op.open(urllib.request.Request(S+u,data=data,headers={'User-Agent':'Mozilla/5.0','Referer':S+'/data/15012896/standard.do','X-Requested-With':'XMLHttpRequest'}),timeout=60) as f: return f.status,dict(f.headers),f.read()
        except Exception as e: w=(type(e).__name__,getattr(e,'code','')); time.sleep(3)
    return w,{},b''
s,h,b=get('/data/15012896/standard.do'); t=b.decode('utf8','replace'); print('page',s,len(b))
i=t.find('id="colCondition"'); print(re.sub(r'\s+',' ',t[i:i+4000]))
for j in ('/js/biz/mvc/std/std-download-manager.js','/js/biz/mvc/std/std-detail-view.js'):
    s,h,b=get(j); print('=====',j,s,len(b)); print(b.decode('utf8','replace')[:30000])
