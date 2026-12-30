/* 양주 3D 지도의 광역버스·시내버스 실시간 중계 서버(Cloudflare Worker + Durable Object). 올리는 법 = .github/scripts/bus_up.py(열쇠는 서버의 비밀값으로만).
   경기도 버스도착정보(6410000/busarrivalservice)와 버스위치정보(6410000/buslocationservice)는 열쇠가 있어야 하고 각각 하루 1,000번까지 → 한 번 물은 답을 30초 동안 모두가 나눠 씀.
   /s?i=<정류장> 도착: { now, at, ok, why, r: [[노선 번째, 몇째 정류장(staOrder), 첫 버스 [차, 몇 정류장 전, 몇 초 뒤, 빈자리 또는 -1, 상태 0 지나는 중·1 도착·2 출발, 2층이면 2], 둘째 버스 …], …] }
   /s?i=…&p=1 = 정류장 위 버튼용(화면 가운데 정류장): 60초 나눠 씀, 하루 360번까지
   /r?i=<노선 번째> 위치(따라가기·버스 보기): { now, ok, why, R: { 노선 번째: [받은 때, [[차, 몇째 정류장, 상태, 빈자리, 2층이면 2, 차 번호], …]] } }
   /l?i=1,4,7 LIVE 줄: 화면을 지나는 노선들. 이미 받아 둔 답을 주고, 온 지도를 통틀어 2분에 한 번만 가장 오래된 노선 하나를 새로 물음. 답 모양은 /r과 같음
   시내버스(2026-12-31, okjeong/cbus.json): 도착·위치 하루 1,000번씩을 광역버스 500번, 시내버스 500번으로 나눔(사용자 "시내버스와 광역 500 씩 부여"). 함께 서는 정류장의 도착은 광역버스 몫. 노선은 번째가 아니라 노선 번호(9자리)로 주고받음
   /s?i=<정류장>&c=1 도착(시내버스까지): r: [[노선 번호, 몇째 정류장, 첫 버스 [… 위와 같은 여섯 가지, 혼잡도 1 여유·2 보통·3 혼잡·4 매우 혼잡 또는 -1, 저상이면 1], 둘째 버스, (목록에 없는 노선만) 이름, 가는 곳, 갈래], …]. c 없이 물으면 광역버스만(옛 화면도 그대로 됨)
   /r?i=<시내버스 노선 번호> 위치: { …, R: { 노선 번호: [받은 때, [[… 위와 같은 여섯 가지, 혼잡도], …]] } }. 한눈에 보기에서 고른 노선만 물음(LIVE 줄은 시내버스를 안 물음)
   why: 'ccap' 시내버스 몫을 다 씀 · 'night' 버스가 안 다니는 시간 · 'cap' 하루 치를 다 씀 · 'err' 응답 없음.  /c(열쇠 필요) = 하루 치를 다 썼는지(.github/scripts/cap.py가 메일로 알림) */
import { DurableObject } from "cloudflare:workers";
const RT = /*@R*/[]/*@*/, ST = new Set(/*@S*/[]/*@*/);   // bus_up.py가 okjeong/bus.json에서 넣음: 노선 번호들, 물어봐도 되는 정류장
const RC = new Set(/*@C*/[]/*@*/), SC = new Set(/*@D*/[]/*@*/), CHOLD = 40;   // okjeong/cbus.json에서: 시내버스 노선 번호들, 시내버스만 서는 정류장
const OK_FROM = ["https://bangkoke-git.github.io"], SHARE = 500, LIVE = 340, PEEK = 360, UTC9 = 324e5, HOLD = 30, B = "https://apis.data.go.kr/6410000/";
const num = v => v === "" || v == null || isNaN(+v) ? -1 : +v;
export class Bus extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env); this.A = new Map(); this.P = new Map(); this.R = {}; this.lt = 0; this.c = { d: "", a: 0, l: 0, ca: 0, cl: 0, full: {}, told: {} };
    ctx.blockConcurrencyWhile(async () => { this.c = await ctx.storage.get("c") || this.c; const s = await ctx.storage.get("R"); if (s) { this.R = s.R; this.lt = s.lt; } });
  }
  /* 새벽 1시 40분~4시 20분은 안 물음. LIVE 줄은 새벽 5시~밤 12시 30분만 */
  day() { const k = new Date(Date.now() + UTC9), d = k.toISOString().slice(0, 10), hm = k.getUTCHours() * 100 + k.getUTCMinutes(); if (this.c.d !== d) this.c = { d, a: 0, l: 0, ca: 0, cl: 0, full: {}, told: {} }; return hm; }
  /* 하루 몫: k = 'a' 도착·'l' 위치. c[k] = 둘이 쓴 합, c['c' + k] = 그 가운데 시내버스. 12/31은 만들면서 도착 정보를 약 290번 써서 시내버스 도착만 그날 200번(지나면 지워도 됨) */
  wide(k) { return this.c[k] - (this.c["c" + k] || 0); }
  left(k, city) { return !(this.c.out || {})[k] && (city ? (this.c["c" + k] || 0) < (k === "a" && this.c.d === "2026-12-31" ? 200 : SHARE) : this.wide(k) < SHARE); }
  use(k, city) { if (!this.left(k, city)) { this.full(city ? "c" + k : k); return false; } this.c[k]++; if (city) this.c["c" + k] = (this.c["c" + k] || 0) + 1; this.ctx.storage.put("c", this.c); return true; }
  full(k) { if (!this.c.full[k]) { this.c.full[k] = 1; this.ctx.storage.put("c", this.c); } }
  /* 한 번 물음. 답이 없으면 null. 정부가 '하루 치를 다 썼다'(22)고 하면 그날은 그만 */
  async ask(k, path, q, city) {
    if (!this.use(k, city)) return null; let t = "";
    try { t = await (await fetch(B + path + "?serviceKey=" + encodeURIComponent(this.env.K) + "&format=json&" + q, { signal: AbortSignal.timeout(9000) })).text(); const x = JSON.parse(t).response; return [0, 4].includes(+x.msgHeader.resultCode) ? x.msgBody || {} : null; }
    catch (e) { if (/LIMITED_NUMBER|<returnReasonCode>22</.test(t) || /quota exceeded/i.test(t)) { this.c.out = { ...this.c.out, [k]: 1 }; this.full(k); } return null; }
  }
  /* 같은 것을 여럿이 한꺼번에 물어도 한 번만 */
  one(key, f) { let p = this.P.get(key); if (!p) { p = f().finally(() => this.P.delete(key)); this.P.set(key, p); } return p; }
  why(k, city) { return this.left(k, city) ? "err" : city ? "ccap" : "cap"; }
  /* p = 정류장 위 버튼을 띄우려고 화면이 스스로 물은 것: 답을 60초 나눠 쓰고, 하루 360번을 넘으면 새로 안 물음(누른 사람 몫을 남김) */
  async stop(i, p, c) {
    const cs = SC.has(i);
    const now = Date.now() / 1000, hm = this.day(); if (hm >= 140 && hm < 420) return { now: Math.round(now), at: 0, ok: 0, why: "night", r: [] };
    let m = this.A.get(i); if (!m || now - m.at >= (p ? 60 : cs ? CHOLD : HOLD) && !(p && this.wide("a") >= PEEK)) {
      if (p && this.wide("a") >= PEEK) return { now: Math.round(now), at: 0, ok: 0, why: "peek", r: [] };
      await this.one("s" + i, async () => {
        const x = await this.ask("a", "busarrivalservice/v2/getBusArrivalListv2", "stationId=" + i, cs); if (!x) return; const L = [].concat(x.busArrivalList || []), v = (r, n) => r["vehId" + n] ? [String(r["vehId" + n]), num(r["locationNo" + n]), num(r["predictTimeSec" + n]) >= 0 ? num(r["predictTimeSec" + n]) : num(r["predictTime" + n]) * 60, num(r["remainSeatCnt" + n]), num(r["stateCd" + n]), +r["lowPlate" + n] === 2 ? 2 : 0, num(r["crowded" + n]), +r["lowPlate" + n] === 1 ? 1 : 0] : 0;
        this.A.set(i, { at: Math.round(Date.now() / 1000), r: L.map(r => { const k = String(r.routeId); return [k, +r.staOrder, v(r, 1), v(r, 2), ...(RC.has(k) || RT.includes(k) ? [] : [String(r.routeName || ""), String(r.routeDestName || ""), +r.routeTypeCd || 0])]; }) }); if (this.A.size > 80) for (const [k, q] of this.A) if (now - q.at > 300) this.A.delete(k);
      }); m = this.A.get(i);
    }
    const ok = m && Date.now() / 1000 - m.at < 90; return { now: Math.round(Date.now() / 1000), at: ok ? m.at : 0, ok: ok ? 1 : 0, why: ok ? "" : this.why("a", cs), r: !ok ? [] : c ? m.r.filter(r => r[2] || r.length < 5) : m.r.map(r => [RT.indexOf(r[0]), ...r.slice(1, 4)]).filter(r => r[0] >= 0) };
  }
  async route(i) {
    const city = RC.has(i); await this.one("r" + i, async () => {
      const x = await this.ask("l", "buslocationservice/v2/getBusLocationListv2", "routeId=" + (city ? i : RT[i]), city); if (!x) return;
      this.R[i] = [Math.round(Date.now() / 1000), [].concat(x.busLocationList || []).map(r => [String(r.vehId), +r.stationSeq, num(r.stateCd), num(r.remainSeatCnt), +r.lowPlate === 2 ? 2 : 0, String(r.plateNo || ""), ...(city ? [num(r.crowded)] : [])])]; for (const k in this.R) if (k.length > 3 && Date.now() / 1000 - this.R[k][0] > 600) delete this.R[k]; this.ctx.storage.put("R", { R: this.R, lt: this.lt });
    });
  }
  pack(I, hold) { const now = Date.now() / 1000, R = {}; for (const i of I) if (this.R[i] && now - this.R[i][0] < hold) R[i] = this.R[i]; return R; }
  async run(i) {
    const hm = this.day(); if (hm >= 140 && hm < 420) return { now: Math.round(Date.now() / 1000), ok: 0, why: "night", R: {} };
    const city = RC.has(i); if (!this.R[i] || Date.now() / 1000 - this.R[i][0] >= (city ? CHOLD : HOLD)) await this.route(i); const R = this.pack([i], 90); return { now: Math.round(Date.now() / 1000), ok: R[i] ? 1 : 0, why: R[i] ? "" : this.why("l", city), R };
  }
  async live(I) {
    const hm = this.day(), now = Date.now(); if (hm >= 30 && hm < 500) return { now: Math.round(now / 1000), ok: 0, why: "night", R: {} };
    if (I.length && now - this.lt >= 12e4 && this.wide("l") < LIVE) { const i = [...I].sort((a, b) => (this.R[a] ? this.R[a][0] : 0) - (this.R[b] ? this.R[b][0] : 0))[0]; if (!this.R[i] || now / 1000 - this.R[i][0] >= 100) { this.lt = now; await this.route(i); } }
    return { now: Math.round(Date.now() / 1000), ok: this.wide("l") < LIVE ? 1 : 0, why: this.wide("l") < LIVE ? "" : "cap", R: this.pack(I, 330) };
  }
  cap(k, tell) { this.day(); const f = !!this.c.full[k], t = !!this.c.told[k]; if (tell && f && !t) { this.c.told[k] = 1; this.ctx.storage.put("c", this.c); } return { d: this.c.d, n: k[1] ? this.c[k] || 0 : this.wide(k), full: f, told: t }; }
}
export default {
  async fetch(q, env) {
    const o = q.headers.get("Origin") || "", H = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", Vary: "Origin", "X-Content-Type-Options": "nosniff" }, no = c => new Response("{}", { status: c, headers: H });
    if (!OK_FROM.includes(o) || q.method !== "GET") return no(403); H["Access-Control-Allow-Origin"] = o;
    const u = new URL(q.url), i = u.searchParams.get("i") || "", S = () => env.BUS.get(env.BUS.idFromName("yangju"), { locationHint: "apac" }), P = u.pathname;
    try {
      let x; if (P === "/s" && (ST.has(i) || SC.has(i))) x = await S().stop(i, u.searchParams.has("p"), u.searchParams.has("c"));
      else if (P === "/r" && /^\d{1,2}$/.test(i) && +i < RT.length) x = await S().run(+i);
      else if (P === "/r" && RC.has(i)) x = await S().run(i);
      else if (P === "/l") x = await S().live([...new Set(i.split(",").filter(k => /^\d{1,2}$/.test(k) && +k < RT.length).map(Number))]);
      else if (P === "/c" && env.C && q.headers.get("X-Key") === env.C && /^c?[al]$/.test(i)) x = await S().cap(i, u.searchParams.has("tell"));
      else return no(404);
      return new Response(JSON.stringify(x), { headers: H });
    } catch (e) { return new Response('{"ok":0,"why":"err"}', { status: 503, headers: H }); }
  }
};
