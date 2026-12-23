import os, re, urllib.parse, fee
raw = os.environ['DATA_GO_KR_KEY'].strip(); key = raw if '%' in raw else urllib.parse.quote(raw, safe='')
for svc, op in (('RTMSDataSvcRHTrade', 'getRTMSDataSvcRHTrade'), ('RTMSDataSvcRHTradeDev', 'getRTMSDataSvcRHTradeDev'), ('RTMSDataSvcRHTrade', 'getNope'), ('RTMSDataSvcNope', 'getNope'), ('RTMSDataSvcRHRent', 'getRTMSDataSvcRHRent'), ('RTMSDataSvcSHTrade', 'getRTMSDataSvcSHTrade'), ('RTMSDataSvcAptTradeDev', 'getRTMSDataSvcAptTradeDev'), ('RTMSDataSvcSilvTrade', 'getRTMSDataSvcSilvTrade'), ('RTMSDataSvcOffiTrade', 'getRTMSDataSvcOffiTrade')):
    for n in range(5):
        try:
            st, t = fee.get(f'/1613000/{svc}/{op}?serviceKey={key}&LAWD_CD=41630&DEAL_YMD=202611&numOfRows=3&pageNo=1'); break
        except Exception as e: st, t = 0, type(e).__name__
    print('P', svc, op, st, re.sub(r'\s+', ' ', t.replace(key, '*').replace(raw, '*'))[:230])
