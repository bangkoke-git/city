# 시험(이 브랜치에서만, 읽기만 함): 땅 번호를 직접 주면 평형 목록이 맞게 나오는지. 주소·인증키는 찍지 않음.
import collections, sys
sys.path.insert(0, '.github/scripts')
import fee
from fee import ApiError, num
if not fee.reachable(): raise SystemExit('정부 서버에 연결 안 됨')
for name, code, lot in [('14단지', 'A10023328', '1032'), ('15단지', 'A10022729', '1036'), ('10단지', 'A10022665', '939'), ('트루엘', 'A10022547', '1049')]:
    try:
        i = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusBassInfoV6', kaptCode=code)); units = {}
        fee.read_lot(units, lot, str(i.get('bjdCode')))
        home = {k: v for k, v in units.items() if v['home']}
        fee.LOTS[code] = [lot]; v = {}; fee.size(code, v); fee.types(code, v)
        print('##', name, lot, 'K-apt', v['hh'], '대장 집', len(home), dict(collections.Counter(k[1] for k in home)))
        print('  전용면적 합: K-apt', v['area'], '대장', round(sum(sum(u['own'].values()) for u in home.values()), 2))
        print('  평형', v.get('ty'), flush=True)
    except ApiError as e: print('##', name, '실패', e, flush=True)
