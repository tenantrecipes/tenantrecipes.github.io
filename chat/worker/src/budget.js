// Strict, global counters in ONE Durable Object instance (single-threaded => no races).
// Stores only anonymous counters keyed by UTC day/month; old days are purged.
import { DurableObject } from "cloudflare:workers";

export class Budget extends DurableObject {
  // req: {ipHash, sid, neurons, usd, limits:{perIp, perSession, globalDaily, dailyNeurons, monthlyUsd}}
  async reserve(req) {
    const now = new Date();
    const day = now.toISOString().slice(0, 10);
    const month = day.slice(0, 7);
    const s = this.ctx.storage;
    if ((await s.get("day")) !== day) {           // new UTC day: wipe daily counters (incl. IP hashes)
      const keep = { [`m:${month}:usd`]: (await s.get(`m:${month}:usd`)) || 0 };
      await s.deleteAll();
      await s.put({ day, ...keep });
    }
    const L = req.limits;
    const g = (await s.get("g:req")) || 0;
    const n = (await s.get("g:neurons")) || 0;
    const usd = (await s.get(`m:${month}:usd`)) || 0;
    if (!req.free && g >= L.globalDaily) return { ok: false, code: "paused", why: "global-daily" };
    if (n + req.neurons > L.dailyNeurons) return { ok: false, code: "paused", why: "neuron-budget" };
    if (usd + req.usd > L.monthlyUsd) return { ok: false, code: "paused", why: "monthly-usd" };
    const ipKey = `ip:${req.ipHash}`, sKey = `s:${req.sid}`;
    const ipN = (await s.get(ipKey)) || 0;
    const sN = (await s.get(sKey)) || 0;
    if (ipN >= L.perIp) return { ok: false, code: "limit", why: "per-ip-daily" };
    if (sN >= L.perSession) return { ok: false, code: "limit", why: "per-session" };
    await s.put({ "g:req": g + (req.free ? 0 : 1), "g:neurons": n + req.neurons, [`m:${month}:usd`]: usd + req.usd, [ipKey]: ipN + 1, [sKey]: sN + 1 });
    return { ok: true };
  }
  async stats() {
    const s = this.ctx.storage;
    const month = new Date().toISOString().slice(0, 7);
    return { day: await s.get("day"), requests: (await s.get("g:req")) || 0, neurons: (await s.get("g:neurons")) || 0, usdMonth: (await s.get(`m:${month}:usd`)) || 0 };
  }
}
