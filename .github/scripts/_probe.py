import re,urllib.request
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=40) as r:return r.read()
    except Exception as e:print('X',u,type(e).__name__,e);return b''
U='https://kess.kedi.re.kr'
for p in('/index','/contents/dataset?itemCode=04&menuId=m_02_04_03_02','/post/6731850?itemCode=04&menuId=m_02_04_03_01'):
    t=g(U+p).decode('utf-8','replace');print('##',p,len(t));t2=re.sub(r'<(script|style).*?</\1>','',t,flags=re.S)
    for h,x in re.findall(r'href="([^"]+)"[^>]*>(.*?)</a>',t2,re.S):
        x=re.sub(r'\s+',' ',re.sub('<[^>]+>',' ',x)).strip()
        if x and re.search('학교|데이터|엑셀|xls|zip|통계',x+h):print(x[:90],'|',h[:140])
