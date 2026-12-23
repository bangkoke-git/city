import json,os,re,sys,urllib.request,http.cookiejar,urllib.parse,zipfile,io,struct
UA={'User-Agent':'Mozilla/5.0','Referer':'https://www.data.go.kr/data/15159265/fileData.do'}
o=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
def g(u,d=None): return o.open(urllib.request.Request(u,data=d,headers=UA),timeout=120)
for pk in ('15159265',):
    s=g(f'https://www.data.go.kr/data/{pk}/fileData.do').read().decode('utf-8','replace')
    dp=re.search(r"fn_fileDataDown\('\d+', '(uddi:[^']+)'",s).group(1)
    q=urllib.parse.urlencode({'publicDataPk':pk,'publicDataDetailPk':dp,'atchFileId':'','fileDetailSn':'1'})
    t=g('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?'+q).read().decode('utf-8','replace'); print('J',t[:1500])
    m=re.search(r'"atchFileId"\s*:\s*"([^"]+)"',t); n=re.search(r'"fileDetailSn"\s*:\s*"?(\d+)',t)
    if not m: continue
    r=g(f'https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId={m.group(1)}&fileDetailSn={n.group(1) if n else 1}')
    b=r.read(); print(r.headers.get('Content-Disposition'),len(b),b[:4]); os.makedirs('out',exist_ok=True); open(f'out/{pk}.zip','wb').write(b)
    if b[:2]==b'PK':
        for i in zipfile.ZipFile(io.BytesIO(b)).infolist(): print(i.filename,i.file_size)
