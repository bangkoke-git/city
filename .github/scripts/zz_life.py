import kid,json,gzip,base64
kid.stores(); K=('bizesId','bizesNm','brchNm','indsLclsNm','indsMclsNm','indsSclsNm','rdnmAdr','bldNm','dongNo','flrNo','hoNo','lon','lat')
t=base64.b64encode(gzip.compress(json.dumps([[i.get(k) or '' for k in K] for i in kid.LIFE],ensure_ascii=False).encode())).decode(); print(len(kid.LIFE))
for i in range(0,len(t),30000): print('@@ life',i//30000,t[i:i+30000],flush=True)
