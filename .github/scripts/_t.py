import json, concurrent.futures as cf, collections, deal, fee
F = json.load(open('.github/scripts/fee_map.json')); M = json.load(open('.github/scripts/deal_map.json'))
with cf.ThreadPoolExecutor(3) as ex: A = dict(zip(F, ex.map(lambda k: deal.auto(k, F[k][0]), F)))
rs = [r for j in [(s, y) for s in ('RTMSDataSvcAptTrade', 'RTMSDataSvcAptRent', 'RTMSDataSvcRHRent') for y in list(deal.months())[:12]] for r in deal.fetch(*j)]
f, g = deal.finder(M), deal.finder(A); C = collections.Counter((f(r), g(r)) for r in rs)
for (a, b), n in sorted(C.items(), key=str):
    if a != b: print('T 다름', a, '|', b, n, A.get(a))
print('T 같음', len({a for a, b in C if a and a == b}))
