import json,re,urllib.request,http.cookiejar,urllib.parse,zipfile,io
import shapefile,pyproj
from shapely.geometry import shape,box,mapping
from shapely.ops import transform
UA={'User-Agent':'Mozilla/5.0','Referer':'https://www.data.go.kr/data/15159265/fileData.do'}
o=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
g=lambda u:o.open(urllib.request.Request(u,headers=UA),timeout=120)
s=g('https://www.data.go.kr/data/15159265/fileData.do').read().decode()
dp=re.search(r"fn_fileDataDown\('\d+', '(uddi:[^']+)'",s).group(1)
t=g('https://www.data.go.kr/tcs/dss/selectFileDataDownload.do?'+urllib.parse.urlencode({'publicDataPk':'15159265','publicDataDetailPk':dp,'atchFileId':'','fileDetailSn':'1'})).read().decode()
i=t.find('atchFileId'); print('T',t[i:i+200])
z=zipfile.ZipFile(io.BytesIO(g('https://www.data.go.kr/cmm/cmm/fileDownload.do?atchFileId=%s&fileDetailSn=1'%re.search(r'"atchFileId"\s*:\s*"([^"]+)"',t).group(1)).read()))
f={n[-3:]:z.read(n) for n in z.namelist()}; print(f['cpg'],f['prj'].decode())
r=shapefile.Reader(shp=io.BytesIO(f['shp']),shx=io.BytesIO(f['shx']),dbf=io.BytesIO(f['dbf']),encoding=f['cpg'].decode().strip() or 'utf-8')
print([x[:3] for x in r.fields])
T=pyproj.Transformer.from_crs(pyproj.CRS.from_wkt(f['prj'].decode()),4326,always_xy=True); I=pyproj.Transformer.from_crs(4326,pyproj.CRS.from_wkt(f['prj'].decode()),always_xy=True)
a=I.transform(127.0,37.73);b=I.transform(127.14,37.88);B=box(min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1]))
for x in r.iterShapeRecords(bbox=B.bounds):
    p=transform(T.transform,shape(x.shape.__geo_interface__).simplify(1.5))
    j=mapping(p); print('@@',json.dumps({'p':x.record.as_dict(),'g':{'type':j['type'],'coordinates':json.loads(json.dumps(j['coordinates']),parse_float=lambda v:round(float(v),6))}},ensure_ascii=False,default=str))
