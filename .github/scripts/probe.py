import json,os,re,sys,urllib.request
sys.path.insert(0,'.github/scripts'); import fee
if fee.reachable():
    W=json.load(open('.github/scripts/fee_map.json',encoding='utf-8'))
    for k in ['옥정센트럴파크푸르지오','양주옥정LH3단지','회천중앙역 로제비앙 그랜드센텀','양주윤중','힐스테이트 파티오포레 2단지']:
        for op in ('getAphusBassInfoV6','getAphusDtlInfoV6'):
            try: d=fee.item(fee.call('AptBasisInfoServiceV6',op,kaptCode=W[k][0])); print(k,op,json.dumps({a:b for a,b in d.items() if not re.search('Tel|Fax',a)},ensure_ascii=False))
            except Exception as e: print(k,op,'ERR',e)
else: print('api unreachable')
try:
    r=urllib.request.Request('https://www.data.go.kr/data/15159265/fileData.do',headers={'User-Agent':'Mozilla/5.0'})
    s=urllib.request.urlopen(r,timeout=60).read().decode('utf-8','replace')
    print(len(s)); [print('DL',m[:300]) for m in re.findall(r'[^\n]*(?:fileDataDown|atchFileId|contentUrl|fileDetailSn|publicDataDetailPk|uddi)[^\n]*',s)[:25]]
    t=re.sub(r'<script.*?</script>|<style.*?</style>','',s,flags=re.S);t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',t));i=t.find('파일데이터명');print(t[i:i+2500])
except Exception as e: print('page ERR',type(e).__name__,e)
