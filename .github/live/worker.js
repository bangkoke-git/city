/* 양주 3D 지도의 전기차 충전기 빈자리, 응급실 빈 병상, 역 주차장 빈자리 중계 서버(Cloudflare Worker + Durable Object). 올리는 법 = .github/scripts/live_up.py(열쇠는 서버의 비밀값으로만).
   정부 자료는 열쇠가 있어야 하고 하루 1,000번까지 → 한 번 받은 답을 모두가 나눠 씀. 아무도 안 보면 안 물음.
   /e 충전기: { now, at, ok, why, s: { 충전소 번호: '012,113' } }  '012' = 01번 충전기가 2. 2 비어 있음 · 3 충전 중 · 1 연결 안 됨 · 4 멈춤 · 5 점검 중 · 9 모름. 2분에 한 번만 새로 받음(최근 10분에 바뀐 것만. 10분 넘게 안 물었거나 한 시간이 지나면 전체를 다시)
   /h 응급실: { now, at, ok, why, h: [[병원 번호, 빈 병상(0 아래면 넘침), 모든 병상 또는 -1, 병원이 알린 때 '202612291050'], …] }  5분에 한 번만
   /p 역 주차장(덕정역·양주역·양주역B, 교통안전공단): { now, at, ok, why, p: [[번호, 빈자리, 모든 칸, 숫자가 바뀐 때(초)], …] }  1분에 한 번만. 정부 자료에 시각이 없어 계속 물었는데 10시간 넘게 숫자가 그대로인 곳은 멈춘 것으로 보고 뺌
   why: 'cap' 하루 치를 다 씀 · 'err' 응답 없음.  /c?i=e|h(열쇠 필요) = 하루 치를 다 썼는지(.github/scripts/cap.py가 메일로 알림) */
import { DurableObject } from "cloudflare:workers";
const OK_FROM = ["https://bangkoke-git.github.io"], CAP = { e: 960, h: 960, p: 2000 }, UTC9 = 324e5, B = "https://apis.data.go.kr/", EV = "B552584/EvCharger/getCharger", Z = "&pageNo=1&numOfRows=9999&zcode=41&zscode=41630&dataType=JSON";
const sec = () => Math.round(Date.now() / 1000);
export class Live extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.P = new Map(); this.e = { at: 0, all: 0, s: {} }; this.h = { at: 0, h: [] }; this.p = { at: 0, p: {} }; this.c = { d: "", e: 0, h: 0, p: 0, full: {}, told: {} }; this.t = { e: 0, h: 0, p: 0 };
    ctx.blockConcurrencyWhile(async () => { for (const k of ["c", "e", "h", "p"]) this[k] = await ctx.storage.get(k) || this[k]; });
  }
  day() { const d = new Date(Date.now() + UTC9).toISOString().slice(0, 10); if (this.c.d !== d) this.c = { d, e: 0, h: 0, p: 0, full: {}, told: {} }; }
  full(k) { if (!this.c.full[k]) { this.c.full[k] = 1; this.ctx.storage.put("c", this.c); } }
  one(key, f) { let p = this.P.get(key); if (!p) { p = f().finally(() => this.P.delete(key)); this.P.set(key, p); } return p; }
  /* 한 번 물음. 답이 없으면 ''. 정부가 '하루 치를 다 썼다'(22)고 하면 그날은 그만 */
  async ask(k, path, ms) {
    if ((this.c[k] || 0) >= CAP[k]) { this.full(k); return ""; } this.c[k] = (this.c[k] || 0) + 1; this.ctx.storage.put("c", this.c);
    try { const t = await (await fetch(B + path + "&serviceKey=" + encodeURIComponent(this.env.K), { signal: AbortSignal.timeout(ms) })).text(); if (/LIMITED_NUMBER|<returnReasonCode>22</.test(t.slice(0, 900)) || /quota exceeded/i.test(t.slice(0, 900))) { this.c[k] = CAP[k]; this.full(k); return ""; } return t; } catch (e) { return ""; }
  }
  out(k, o, old) { const now = sec(), ok = o.at && now - o.at < old; return { now, at: ok ? o.at : 0, ok: ok ? 1 : 0, why: ok ? "" : this.c[k] >= CAP[k] ? "cap" : "err" }; }
  async ev() {
    /* 전체 자료(Info)는 12분쯤 늦게 옴(2026-12-29에 잼) → 전체를 받으면 바로 최근 바뀐 것(Status, 10분치)을 덧씌우고, 그 사이에 빠진 몇 분은 5분 뒤 전체를 한 번 더 받아 메움. 충전기마다 바뀐 때(this.u)가 더 새것만 받아들임 */
    this.day(); if (sec() - this.e.at >= 120 && sec() - this.t.e >= 45) await this.one("e", async () => {
      this.t.e = sec(); const cold = sec() - this.e.at > 540 || !this.u, all = cold || sec() - this.e.all > (this.e.two ? 300 : 3600); if (cold) this.u = {};
      const take = (t, all, s) => {
        const L = []; try { for (const r of (JSON.parse(t).items || {}).item || []) L.push(r); } catch (e) { return null; } if (all && L.length < 1000) return null;   // 일부만 온 때
        const by = {}, U = this.u; for (const { statId: a, chgerId: b, stat: c, delYn: d, statUpdDt: u } of L) if (/^\w+$/.test(a) && /^\w+$/.test(b) && d !== "Y") (by[a] = by[a] || {})[b] = [/^\d$/.test(c) ? c : "9", +u || 0];
        const o = all ? {} : s; for (const a in by) { if (!all && !s[a]) continue; const m = {}; for (const q of (s[a] || "").split(",")) if (q) m[q.slice(0, -1)] = q.slice(-1); const n = all ? {} : m; for (const b in by[a]) { const [c, u] = by[a][b], k = a + b; if (!all && !m[b]) continue; if (m[b] && U[k] > u) n[b] = m[b]; else { n[b] = c; U[k] = u; } } o[a] = Object.keys(n).sort().map(b => b + n[b]).join(); }
        return o;
      };
      let s = this.e.s; if (all) { const t = await this.ask("e", EV + "Info?" + Z, 25000), o = t && take(t, 1, cold ? {} : s); if (!o) return; s = o; }
      const t = await this.ask("e", EV + "Status?period=10" + Z, 12000), o = t && take(t, 0, s); if (!o && !all) return;
      this.e = { at: sec(), all: all ? sec() : this.e.all, two: all ? cold : this.e.two, s: o || s }; this.ctx.storage.put("e", this.e);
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
  async pk() {
    this.day(); if (sec() - this.p.at >= 60 && sec() - this.t.p >= 45) await this.one("p", async () => {
      this.t.p = sec(); const t = await this.ask("p", "B553881/Parking_v1/PrkRealtimeInfo_v1?pageNo=1&numOfRows=100&format=2&sidoCd=41&sigunguCd=41630", 12000), o = {}, gap = sec() - this.p.at > 1800; let L; try { L = JSON.parse(t).PrkRealtimeInfo; } catch (e) { return; }
      for (const r of Array.isArray(L) ? L : []) { const id = r.prk_center_id, f = r.pkfc_Available_ParkingLots_total, n = r.pkfc_ParkingLots_total, w = this.p.p[id]; if (/^[\d-]+$/.test(id) && /^\d+$/.test(f) && /^\d+$/.test(n) && +n && +f <= +n) o[id] = [+f, +n, w && w[0] === +f && !gap ? w[2] : sec()]; }
      if (Object.keys(o).length) { this.p = { at: sec(), p: o }; this.ctx.storage.put("p", this.p); }
    });
    const o = this.out("p", this.p, 600); return { ...o, p: o.ok ? Object.entries(this.p.p).filter(e => sec() - e[1][2] < 36e3).map(e => [e[0], ...e[1]]) : [] };
  }
  cap(k, tell) { this.day(); const f = !!this.c.full[k], t = !!this.c.told[k]; if (tell && f && !t) { this.c.told[k] = 1; this.ctx.storage.put("c", this.c); } return { d: this.c.d, n: this.c[k], full: f, told: t }; }
}
export default {
  async fetch(q, env) {
    const o = q.headers.get("Origin") || "", H = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", Vary: "Origin", "X-Content-Type-Options": "nosniff" }, no = c => new Response("{}", { status: c, headers: H });
    if (!OK_FROM.includes(o) || q.method !== "GET") return no(403); H["Access-Control-Allow-Origin"] = o;
    const u = new URL(q.url), i = u.searchParams.get("i") || "", S = () => env.LIVE.get(env.LIVE.idFromName("yangju"), { locationHint: "apac" }), P = u.pathname;
    try {
      let x; if (P === "/e") x = await S().ev(); else if (P === "/h") x = await S().er(); else if (P === "/p") x = await S().pk(); else if (P === "/c" && env.C && q.headers.get("X-Key") === env.C && /^[ehp]$/.test(i)) x = await S().cap(i, u.searchParams.has("tell")); else return no(404);
      return new Response(JSON.stringify(x), { headers: H });
    } catch (e) { return new Response('{"ok":0,"why":"err"}', { status: 503, headers: H }); }
  }
};
