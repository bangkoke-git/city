import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pop
n = int(os.environ['N'])
if n <= 3:   # 진짜 그대로
    pop.main()
    d = pop.load(pop.OUT, {}); s = pop.load(pop.STATE, {})
    for k in s['auto']: print('Z', k, s['auto'][k], d['names'].get(k), d['ages'].get(k), 'ages')
    print('Z', d['ym'], d['ageYm'], len(d['names']), s.get('asked'))
    print('이어서'); pop.main()
    import subprocess; print(subprocess.run(['git', 'diff', '--stat'], capture_output=True, text=True).stdout)
    print(subprocess.run(['git', 'diff', '-U0', 'okjeong/pop.json'], capture_output=True, text=True).stdout)
else:   # 이미 아는 단지를 모르는 셈 치고 찾아 견주기
    dongs = [['고읍동'], ['만송동'], ['회정동', '덕계동']][n - 4]
    pm = pop.load(os.path.join(pop.HERE, 'pop_map.json'), {}); hh = pop.units(pop.load('okjeong/fee.json', {}), pop.load('okjeong/info.json', {})['names'])
    know = {k: v for k, v in pm.items() if v[0].split()[0] in dongs and pop.norm(k) in hh}
    T, B = pop.tongs('202611', dongs); U = {g: {**T[g], **B[g]} for g in T}
    keep = {}
    one = lambda op, ym, d=None: keep.setdefault((ym, tuple(sorted(d or []))), None) or keep.__setitem__((ym, tuple(sorted(d or []))), TT(ym, d)) or keep[(ym, tuple(sorted(d or [])))]
    TT = pop.tongs; pop.tongs = lambda ym, d=None: one(0, ym, dongs)
    CC = pop.clubs(); pop.clubs = lambda: CC
    got = {}
    for k in know:   # 자기만 모르는 셈 치고 하나씩
        got.update(pop.find_old({k: hh[pop.norm(k)]}, U, '202611', {(v[0], t) for q, v in pm.items() if q != k for t in v[1:]}) or {})
    for k in know: print('Y', '맞음' if (got or {}).get(k) == know[k] else '없음' if k not in (got or {}) else '다름', k, know[k], (got or {}).get(k))
