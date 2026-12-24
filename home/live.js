// Reads one live run from /api/run and hands its events to the page at a readable pace. No DOM in here.
const TIMES = {gap: 250, hold: 1200, quiet: 8000, silence: 90000};   // ms: between events, after a permission change, before "waiting", before giving up
const CAUSE = {rate_limited: 'because the free model quota ran out', model_busy: 'because the model was too busy', connection: 'because the connection dropped'};
const cutText = (reason, ticket) => `The live run ${ticket ? `stopped at ticket ${ticket} of 6` : 'could not start'} ${CAUSE[reason] || 'because of an error on our side'}.`;

// Resolves to null when the run finished, or to the reason it was cut.
async function liveRun({fetch, fault, onEvent, onWaiting, times = TIMES, signal}) {
  const queue = [], ctl = new AbortController(), pause = ms => new Promise(r => setTimeout(r, ms));
  let wake = () => {}, heard = Date.now();
  const push = e => { queue.push(e); heard = Date.now(); wake(); };
  if (signal) signal.addEventListener('abort', () => { ctl.abort(); push({type: 'error', reason: 'stopped'}); });
  (async () => {
    try {
      const r = await fetch('/api/run', {method: 'POST', body: JSON.stringify({fault}), signal: ctl.signal});
      if (!r.ok) return push({type: 'error', reason: 'internal_error'});
      const reader = r.body.getReader(), dec = new TextDecoder();
      for (let buf = '';;) {
        const {done, value} = await reader.read();
        if (done) break;
        const lines = (buf + dec.decode(value, {stream: true})).split('\n');
        buf = lines.pop();
        for (const l of lines) if (l.trim()) push(JSON.parse(l));
      }
    } catch (_) {}
    push({type: 'error', reason: 'connection'});      // only reached by the page when no done or error came first
  })();
  let last = null, waiting = false;
  for (;;) {
    while (!queue.length) {
      const idle = Date.now() - heard;
      if (idle >= times.silence) { ctl.abort(); return 'model_busy'; }
      if (idle >= times.quiet && !waiting) onWaiting(waiting = true);
      await Promise.race([new Promise(r => { wake = r; }), pause((waiting ? times.silence : times.quiet) - idle)]);
    }
    const e = queue.shift();
    if (waiting) onWaiting(waiting = false);
    if (last) await pause(e.change === 'rollback' ? 0 : last.type === 'ledger' ? times.hold : times.gap);
    if (signal && signal.aborted) return 'stopped';
    if (e.type === 'error') return e.reason;
    onEvent(last = e);
    if (e.type === 'done') return null;
  }
}
