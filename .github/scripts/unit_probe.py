"""평형 목록 만들기(한 번만): 건축물대장 전유공용면적 → 단지별 [전용, 공급, 세대수]"""
import concurrent.futures as cf, json, os, re, sys, time
part = int(sys.argv[1]); sys.argv = ['x']
import fee
L = {'A10027239':'955','A10022629':'885','A10026829':'958','A10024462':'968','A10023794':'960','A10023789':'959','A10023519':'946','A10023160':'945','A10025028':'970','A48283901':'1046','A10023236':'1043','A10023290':'1043-1','A10026259':'1051','A10026963':'1047','A10025608':'936','A10025819':'1084','A10025844':'1085','A10023265':'938','A10023541':'937','A10024848':'1095','A10022817':'1096','A10023408':'1097','A10024948':'1098','A10024956':'1099','A10020747':'1022','A10023212':'869','A10022741':'868','A10026991':'1032','A10024385':'1026-1','A10026075':'1026','A10026014':'943','A48283902':'1027','A48213001':'176','P1':'904-1','P4':'909-1','P6':'911-1','A10022534':'905-1','A10022544':'906-1','A10022545':'910-1','A10022654':'886','A10022517':'890-3','A10023378':'893'}
if not fee.reachable():
    print('정부 서버에 연결 안 됨'); sys.exit(0)
done = json.load(open('.github/scripts/done.json')) if os.path.exists('.github/scripts/done.json') else []
todo = [c for i, c in enumerate([c for c in L if c not in done]) if i % 2 == part]
def page(a):
    c, n = a; b, _, j = L[c].partition('-')
    try:
        r = fee.call('BldRgstHubService', 'getBrExposPubuseAreaInfo', sigunguCd='41630', bjdongCd='11400', platGbCd='0', bun=b.zfill(4), ji=(j or '0').zfill(4), numOfRows=100, pageNo=n)
        return int(r.get('totalCount') or 0), fee.items(r)
    except fee.ApiError as e:
        return -1, str(e)
end = time.time() + 50 * 60
with cf.ThreadPoolExecutor(3) as ex:
    for c in todo:
        t, first = page((c, 1))
        if t <= 0 or time.time() > end:
            print('못받음', c, t, first if t < 0 else ''); continue
        rs = list(ex.map(page, [(c, n) for n in range(2, (t + 99) // 100 + 1)]))
        for _ in range(5):   # 빠진 쪽만 다시
            miss = [i for i, x in enumerate(rs) if x[0] < 0 or not x[1]]
            if not miss or time.time() > end: break
            time.sleep(8)
            for i, x in zip(miss, ex.map(page, [(c, i + 2) for i in miss])): rs[i] = x
        bad = sum(1 for x in rs if x[0] < 0); rows = first + [r for x in rs if x[0] >= 0 for r in x[1]]
        U, kinds = {}, {}
        for r in rows:
            k = (r.get('dongNm'), r.get('hoNm')); u = U.setdefault(k, [0, 0, set(), '']); a = float(r.get('area') or 0); s = (r.get('etcPurps') or '')
            pub = r.get('exposPubuseGbCdNm') == '공용'; mainb = r.get('mainAtchGbCdNm') == '주건축물'
            key = (r.get('flrNoNm') if pub else '', s, a, mainb)
            if key in u[2]: continue      # 같은 줄이 두 번 온 것
            u[2].add(key)
            if not pub: u[0] += a; u[3] = r.get('mainPurpsCdNm') or ''
            elif mainb and not re.search('주차|기계|전기|관리|경비|펌프|연결통로|경로당|어린이|보육|지하(?!계단)', s): u[1] += a; kinds[s] = kinds.get(s, 0) + 1
            else: kinds['X ' + ('주' if mainb else '부') + s[:24]] = kinds.get('X ' + ('주' if mainb else '부') + s[:24], 0) + 1
        T = {}
        for (d, h), u in U.items():
            q = T.setdefault((round(u[0], 2), round(u[0] + u[1], 2), u[3]), [0, set()]); q[0] += 1; q[1].add(re.sub(r'\D', '', d or ''))
        print('KIND', c, json.dumps(sorted(kinds.items(), key=lambda x: -x[1])[:12], ensure_ascii=False))
        print('UNIT', json.dumps({'c': c, 'rows': len(rows), 'total': t, 'bad': bad, 'n': len(U), 'T': [[*k, v[0], sorted(v[1])] for k, v in sorted(T.items())]}, ensure_ascii=False), flush=True)
print('끝')
