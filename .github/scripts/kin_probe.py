import json, os, urllib.parse, urllib.request
for s in ['schoolBus', 'afterSchoolPresent', 'teachersInfo', 'yearOfWork', 'schoolMeal', 'classArea', 'building']:
    q = urllib.parse.urlencode({'key': os.environ['KINDER_KEY'].strip(), 'sidoCode': '41', 'sggCode': '41630', 'pageCnt': '200', 'currentPage': '1'})
    try:
        J = json.loads(urllib.request.urlopen(urllib.request.Request(f'https://e-childschoolinfo.moe.go.kr/api/notice/{s}.do?{q}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
        L = J.get('kinderInfo') or []; K = [k for k in (L[0] if L else {}) if k not in ('officeedu', 'subofficeedu', 'key', 'establish', 'addr', 'telno', 'kindercode')]
        print('##', s, len(L), {k: v for k, v in J.items() if k != 'kinderInfo'}); print('KEYS', json.dumps(K))
        for i in L: print('ROW', s, json.dumps([i.get(k) for k in K], ensure_ascii=False))
    except Exception as e: print('##', s, type(e).__name__, getattr(e, 'code', ''))   # 주소에 키가 있으니 오류 글은 찍지 않음
