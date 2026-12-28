/* 양주 3D 지도의 1호선 실시간 열차 중계 서버(Cloudflare Worker + Durable Object). 올리는 법 = .github/scripts/rail_up.py(열쇠는 서버의 비밀값으로만).
   서울시 '실시간 열차 위치정보'(OA-12601)는 http로만, 열쇠가 있어야, 하루 1,000번까지라서 지도에서 바로 못 부름 → 여기서 한 번 물은 답을 모두가 나눠 씀.
   ?s=1 = LIVE 줄처럼 급하지 않게 물음(1분에 한 번이면 됨).  /c(열쇠 필요) = 하루 치를 다 썼는지(.github/scripts/cap.py가 메일로 알림)
   답 { now: 지금(초), at: 마지막으로 받은 때(초), ok: 1 받음 · 0 못 받음, why: 'night' 운행 끝 · 'cap' 하루 치를 다 씀 · 'err' 서울시 응답 없음, t: [[열차 번호, 역, 방향 0 북쪽·1 남쪽, 종착, 상태 0 진입·1 도착·2 출발·3 앞 역 출발, 그때(초), 급행 1, 막차 1], …], nx: 다음에 물어볼 때까지 쉴 초 } */
import { DurableObject } from "cloudflare:workers";
const NEAR = new Set(["회룡", "의정부", "가능", "녹양", "양주", "덕계", "덕정", "지행", "동두천중앙", "보산", "동두천", "소요산"]);   // 양주 둘레만 보냄
const HOT = { 0: ["녹양", "양주", "덕계", "덕정"], 1: ["지행", "덕정", "덕계", "양주"] };                                          // 지도에 보이거나 곧 들어올 열차
const OK_FROM = ["https://bangkoke-git.github.io"], CAP = 960, UTC9 = 324e5;
const sec = s => Math.round(Date.parse(String(s).trim().replace(" ", "T") + "+09:00") / 1000) || 0;
export class Rail extends DurableObject {
  constructor(ctx, env) { super(ctx, env); this.m = null; this.c = { d: "", n: 0 }; this.p = null; this.bad = 0; ctx.blockConcurrencyWhile(async () => { this.m = await ctx.storage.get("m") || null; this.c = await ctx.storage.get("c") || this.c; }); }
  /* 다음에 물을 때까지 쉴 시간(초): 남은 시간에 남은 횟수를 고르게. 지도 안에 열차가 있으면 촘촘히 */
  gap(k, slow) {
    const left = CAP - this.c.n, rest = 86400 - (k.getUTCHours() * 3600 + k.getUTCMinutes() * 60 + k.getUTCSeconds()); if (left <= 0) return Infinity;
    const base = rest / left * 0.7, hot = this.m && this.m.t.some(a => HOT[a[2]].includes(a[1]) && Date.now() / 1000 - a[5] < 600); return Math.max(this.bad ? 45 : slow ? 58 : hot ? 16 : 40, Math.min(base, 150));
  }
  async go(slow) {
    const now = Date.now(), k = new Date(now + UTC9), d = k.toISOString().slice(0, 10), hm = k.getUTCHours() * 100 + k.getUTCMinutes(); if (this.c.d !== d) this.c = { d, n: 0 };
    if (hm >= 100 && hm < 450) return { now: Math.round(now / 1000), at: 0, ok: 0, why: "night", t: [], nx: 120 };
    const g = this.gap(k, slow); if (!this.p && now - Math.max(this.m ? this.m.at * 1000 : 0, this.last || 0) >= g * 1000) { this.last = now; this.p = this.ask(now).finally(() => { this.p = null; }); }
    if (this.p) await this.p;
    const m = this.m, old = !m || Date.now() / 1000 - m.at > 240; return { now: Math.round(Date.now() / 1000), at: m ? m.at : 0, ok: old ? 0 : 1, why: old ? this.c.n >= CAP ? "cap" : "err" : "", t: old ? [] : m.t, nx: Math.ceil(Math.max(5, Math.min(120, this.gap(k, slow) - (Date.now() - (this.last || 0)) / 1000))) + 1 };
  }
  cap(tell) { const d = new Date(Date.now() + UTC9).toISOString().slice(0, 10), v = this.c.d === d ? this.c : { n: 0 }, t = !!v.told; if (tell && v.full && !t) { v.told = 1; this.ctx.storage.put("c", this.c); } return { d, n: v.n, full: !!v.full, told: t }; }
  async ask(now) {
    if (++this.c.n >= CAP) this.c.full = 1; this.ctx.storage.put("c", this.c);
    try {
      const r = await fetch("http://swopenapi.seoul.go.kr/api/subway/" + this.env.K + "/json/realtimePosition/0/200/" + encodeURIComponent("1호선"), { signal: AbortSignal.timeout(9000) }), x = await r.json(), e = x.errorMessage || x;
      if (/337/.test(e.code || "")) { this.c.n = CAP; this.c.full = 1; this.ctx.storage.put("c", this.c); this.bad = 1; return; }                // 서울시가 '하루 치를 다 썼다'고 하면 그날은 그만
      if (!x.realtimePositionList && !/INFO-200/.test(e.code || "")) { this.bad = 1; return; }
      const t = (x.realtimePositionList || []).filter(a => NEAR.has(a.statnNm)).map(a => [a.trainNo, a.statnNm, +a.updnLine, a.statnTnm, +a.trainSttus, sec(a.recptnDt), +a.directAt ? 1 : 0, +a.lstcarAt ? 1 : 0]);
      this.bad = 0; this.m = { at: Math.round(now / 1000), t }; this.ctx.storage.put("m", this.m);
    } catch (e) { this.bad = 1; }
  }
}
export default {
  async fetch(q, env) {
    const o = q.headers.get("Origin") || "", H = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", Vary: "Origin", "X-Content-Type-Options": "nosniff" };
    if (!OK_FROM.includes(o) || q.method !== "GET") return new Response("{}", { status: 403, headers: H }); H["Access-Control-Allow-Origin"] = o;
    try {
      const u = new URL(q.url), S = env.RAIL.get(env.RAIL.idFromName("line1"), { locationHint: "apac" }); if (u.pathname === "/c") return env.C && q.headers.get("X-Key") === env.C ? new Response(JSON.stringify(await S.cap(u.searchParams.has("tell"))), { headers: H }) : new Response("{}", { status: 404, headers: H });
      return new Response(JSON.stringify(await S.go(u.searchParams.has("s"))), { headers: H });
    }
    catch (e) { return new Response('{"ok":0,"why":"err","t":[]}', { status: 503, headers: H }); }
  }
};
