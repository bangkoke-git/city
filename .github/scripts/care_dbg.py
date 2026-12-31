import json, os, re, fee
for n, w in json.load(open(os.path.join(fee.HERE, 'fee_map.json'))).items():
    try:
        d = fee.item(fee.call('AptBasisInfoServiceV6', 'getAphusDtlInfoV6', kaptCode=w[0]))
        print(n, json.dumps({k: v for k, v in d.items() if k not in ('subwayLine', 'subwayStation', 'educationFacility', 'convenientFacility', 'welfareFacility')}, ensure_ascii=False))
    except fee.ApiError as e: print(n, e)
