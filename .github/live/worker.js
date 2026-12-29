/* 양주 3D 지도의 전기차 충전기 빈자리와 응급실 빈 병상 중계 서버(Cloudflare Worker + Durable Object). 올리는 법 = .github/scripts/live_up.py(열쇠는 서버의 비밀값으로만).
   정부 자료는 열쇠가 있어야 하고 하루 1,000번까지 → 한 번 받은 답을 모두가 나눠 씀. 아무도 안 보면 안 물음.
   /e 충전기: { now, at, ok, why, s: { 충전소 번호: '012,113' } }  '012' = 01번 충전기가 2. 2 비어 있음 · 3 충전 중 · 1 연결 안 됨 · 4 멈춤 · 5 점검 중 · 9 모름. 2분에 한 번만 새로 받음(최근 10분에 바뀐 것만. 10분 넘게 안 물었거나 한 시간이 지나면 전체를 다시)
   /h 응급실: { now, at, ok, why, h: [[병원 번호, 빈 병상(0 아래면 넘침), 모든 병상 또는 -1, 병원이 알린 때 '202612291050'], …] }  5분에 한 번만
   why: 'cap' 하루 치를 다 씀 · 'err' 응답 없음.  /c?i=e|h(열쇠 필요) = 하루 치를 다 썼는지(.github/scripts/cap.py가 메일로 알림) */
import { DurableObject } from "cloudflare:workers";
const OK_FROM = ["https://bangkoke-git.github.io"], CAP = { e: 960, h: 960 }, UTC9 = 324e5, B = "https://apis.data.go.kr/", EV = "B552584/EvCharger/getCharger", Z = "&pageNo=1&numOfRows=9999&zcode=41&zscode=41630&dataType=JSON";
const sec = () => Math.round(Date.now() / 1000);
export class Live extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.P = new Map(); this.e = { at: 0, all: 0, s: {} }; this.h = { at: 0, h: [] }; this.c = { d: "", e: 0, h: 0, full: {}, told: {} }; this.t = { e: 0, h: 0 };
    ctx.blockConcurrencyWhile(async () => { for (const k of ["c", "e", "h"]) this[k] = await ctx.storage.get(k) || this[k]; });
  }
  day() { const d = new Date(Date.now() + UTC9).toISOString().slice(0, 10); if (this.c.d !== d) this.c = { d, e: 0, h: 0, full: {}, told: {} }; }
  full(k) { if (!this.c.full[k]) { this.c.full[k] = 1; this.ctx.storage.put("c", this.c); } }
  one(key, f) { let p = this.P.get(key); if (!p) { p = f().finally(() => this.P.delete(key)); this.P.set(key, p); } return p; }
  /* 한 번 물음. 답이 없으면 ''. 정부가 '하루 치를 다 썼다'(22)고 하면 그날은 그만 */
  async ask(k, path, ms) {
    if (this.c[k] >= CAP[k]) { this.full(k); return ""; } this.c[k]++; this.ctx.storage.put("c", this.c);
    try { const t = await (await fetch(B + path + "&serviceKey=" + encodeURIComponent(this.env.K), { signal: AbortSignal.timeout(ms) })).text(); if (/LIMITED_NUMBER|<returnReasonCode>22</.test(t.slice(0, 900)) || /quota exceeded/i.test(t.slice(0, 900))) { this.c[k] = CAP[k]; this.full(k); return ""; } return t; } catch (e) { return ""; }
  }
  out(k, o, old) { const now = sec(), ok = o.at && now - o.at < old; return { now, at: ok ? o.at : 0, ok: ok ? 1 : 0, why: ok ? "" : this.c[k] >= CAP[k] ? "cap" : "err" }; }
  async ev() {
    this.day(); if (sec() - this.e.at >= 120 && sec() - this.t.e >= 45) await this.one("e", async () => {
      this.t.e = sec(); const all = sec() - this.e.at > 540 || sec() - this.e.all > 3600, L = []; let t = await this.ask("e", EV + (all ? "Info?" : "Status?period=10") + Z, all ? 25000 : 12000); if (!t) return;
      try { for (const r of (JSON.parse(t).items || {}).item || []) L.push([r.statId, r.chgerId, r.stat, r.delYn]); } catch (e) { return; } t = ""; if (all && L.length < 1000) return;   // 일부만 온 때
      const s = all ? {} : this.e.s, by = {}; for (const [a, b, c, d] of L) if (/^\w+$/.test(a) && /^\w+$/.test(b) && d !== "Y") (by[a] = by[a] || {})[b] = /^\d$/.test(c) ? c : "9";
      for (const a in by) { if (!all && !s[a]) continue; const m = {}; for (const q of (s[a] || "").split(",")) if (q) m[q.slice(0, -1)] = q.slice(-1); for (const b in by[a]) if (all || m[b]) m[b] = by[a][b]; s[a] = Object.keys(m).sort().map(b => b + m[b]).join(); }
      this.e = { at: sec(), all: all ? sec() : this.e.all, s }; this.ctx.storage.put("e", this.e);
    });
    const o = this.out("e", this.e, 900); return { ...o, s: o.ok ? this.e.s : {} };
  }
  async er() {
    this.day(); if (sec() - this.h.at >= 300 && sec() - this.t.h >= 60) await this.one("h", async () => {
      this.t.h = sec(); const t = await this.ask("h", "B552657/ErmctInfoInqireService/getEmrrmRltmUsefulSckbdInfoInqire?STAGE1=" + encodeURIComponent("경기도") + "&pageNo=1&numOfRows=300", 20000), L = []; if (!t) return;
      for (const m of t.matchAll(/<item>([\s\S]*?)<\/item>/g)) { const g = k => (m[1].match(new RegExp("<" + k + ">([^<]*)<")) || [])[1] || "", v = g("hvec"); if (/^\w+$/.test(g("hpid")) && /^-?\d+$/.test(v)) L.push([g("hpid"), +v, /^\d+$/.test(g("hvs01")) ? +g("hvs01") : -1, g("hvidate").slice(0, 12)]); }
      if (L.length) { this.h = { at: sec(), h: L }; this.ctx.storage.put("h", this.h); }
    });
    const o = this.out("h", this.h, 1800); return { ...o, h: o.ok ? this.h.h : [] };
  }
  cap(k, tell) { this.day(); const f = !!this.c.full[k], t = !!this.c.told[k]; if (tell && f && !t) { this.c.told[k] = 1; this.ctx.storage.put("c", this.c); } return { d: this.c.d, n: this.c[k], full: f, told: t }; }
}
export default {
  async fetch(q, env) {
    const o = q.headers.get("Origin") || "", H = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", Vary: "Origin", "X-Content-Type-Options": "nosniff" }, no = c => new Response("{}", { status: c, headers: H });
    if (!OK_FROM.includes(o) || q.method !== "GET") return no(403); H["Access-Control-Allow-Origin"] = o;
    const u = new URL(q.url), i = u.searchParams.get("i") || "", S = () => env.LIVE.get(env.LIVE.idFromName("yangju"), { locationHint: "apac" }), P = u.pathname;
    try {
      let x; if (P === "/e") x = await S().ev(); else if (P === "/h") x = await S().er(); else if (P === "/c" && env.C && q.headers.get("X-Key") === env.C && /^[eh]$/.test(i)) x = await S().cap(i, u.searchParams.has("tell")); else return no(404);
      return new Response(JSON.stringify(x), { headers: H });
    } catch (e) { return new Response('{"ok":0,"why":"err"}', { status: 503, headers: H }); }
  }
};
