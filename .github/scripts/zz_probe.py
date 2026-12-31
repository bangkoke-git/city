import urllib.request,urllib.error,sys
ok=0
for u in ('https://apis.data.go.kr/B553077/api/open/sdsc2/storeListInDong','https://apis.data.go.kr/B551182/hospInfoServicev2/getHospBasisList'):
    try: urllib.request.urlopen(u,timeout=12); ok+=1
    except urllib.error.HTTPError: ok+=1
    except Exception as e: print('안 됨',type(e).__name__)
sys.exit(0 if ok else '이 컴퓨터는 안 받아 줌')
