// Same rules as domain/ledger.py replay(), for the offline console. Pure function, no network.
function replay(events, opt) {
  const o = Object.assign({promote_after: 5, verifier_budget: 0.1, min_audits: 10, demote_after: 3, max_level: null}, opt || {});
  const levels = {}, wins = {}, fails = {}, audits = {}, promos = [], revoked = new Set(), trace = [];
  let rollbacks = 0;
  for (const e of events) {
    const a = e.agent, v = e.verifier;
    if (e.audited && e.verdict_pass) {
      audits[v] = audits[v] || [0, 0];
      audits[v][0] += 1;
      if (!e.truth_pass) audits[v][1] += 1;
      const [n, fa] = audits[v];
      if (!revoked.has(v) && n >= o.min_audits && fa / n > o.verifier_budget) {
        revoked.add(v);
        for (const p of promos) {
          if (p[1] === v && p[2]) { p[2] = false; levels[p[0]] = Math.max(0, (levels[p[0]] || 0) - 1); rollbacks += 1; }
        }
        trace.push(["revoke", e.i, v, n, fa]);
      }
    }
    if (e.verdict_pass) {
      if (revoked.has(v)) continue;
      wins[a] = (wins[a] || 0) + 1;
      if (wins[a] >= o.promote_after) {
        wins[a] = 0;
        if (o.max_level !== null && o.max_level !== undefined && (levels[a] || 0) >= o.max_level) continue;  // policy top level: no further promotion
        levels[a] = (levels[a] || 0) + 1; promos.push([a, v, true]); trace.push(["promote", e.i, a, v]);
      }
    } else {
      fails[a] = (fails[a] || 0) + 1;
      if (fails[a] >= o.demote_after) { fails[a] = 0; levels[a] = Math.max(0, (levels[a] || 0) - 1); trace.push(["demote", e.i, a]); }
    }
  }
  return {levels: levels, revoked: Array.from(revoked), rollbacks: rollbacks, trace: trace};
}
if (typeof module !== "undefined") module.exports = {replay: replay};
