"""Opening page (SPEC section 4c): index.html is built from home/ + agent/, and home/live.js turns the event stream
into paced events, a waiting notice, or a cut with a fixed reason. Network is faked; timings are shortened."""
import json, pathlib, shutil, subprocess, sys
import pytest
from agent.shop import TICKETS
R = pathlib.Path(__file__).resolve().parents[1]
node = pytest.mark.skipif(not shutil.which("node"), reason="node not installed")


def js(body):
    src = (R / "home" / "live.js").read_text() + """
const enc=new TextEncoder(),nap=ms=>new Promise(r=>setTimeout(r,ms));
const res=(parts,opt={})=>({ok:true,body:new ReadableStream({async start(c){for(const p of parts){if(typeof p==='number')await nap(p);else c.enqueue(enc.encode(p))}
 if(opt.drop)c.error(new Error('net'));else if(!opt.hang)c.close()}})});
const T={gap:5,hold:40,quiet:60,silence:5000};
async function go(fetcher,t={}){const seen=[],w=[];const cut=await liveRun({fetch:fetcher,fault:true,times:{...T,...t},onEvent:e=>seen.push([e.change||e.type,Date.now()]),onWaiting:b=>w.push(b)});return {cut,seen,w,names:seen.map(s=>s[0])}}
(async()=>{""" + body + "})();"
    p = subprocess.run(["node", "-e", src], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


@node
def test_lines_split_across_chunks_arrive_whole_and_in_order():
    r = js("""const r=await go(async(u,o)=>{if(o.method!=='POST'||o.body!=='{"fault":true}')throw 1;return res(['{"type":"sta','rt"}\\n{"type":"ticket","i":0}\\n{"ty','pe":"done"}\\n'])});console.log(JSON.stringify(r))""")
    assert r["names"] == ["start", "ticket", "done"] and r["cut"] is None and r["w"] == []


@node
def test_a_permission_change_is_held_but_revoke_and_rollback_show_together():
    ev = "".join(json.dumps(e) + "\\n" for e in [{"type": "ledger", "change": "revoke"}, {"type": "ledger", "change": "rollback"}, {"type": "ticket"}, {"type": "done"}])
    r = js("const r=await go(async()=>res([" + json.dumps(ev).replace("\\\\n", "\\n") + "]));console.log(JSON.stringify(r))")
    t = [s[1] for s in r["seen"]]
    assert r["names"] == ["revoke", "rollback", "ticket", "done"]
    assert t[1] - t[0] < 30 and t[2] - t[1] >= 35


@node
def test_waiting_shows_after_a_quiet_spell_and_clears_on_the_next_event():
    r = js("""const r=await go(async()=>res(['{"type":"start"}\\n',150,'{"type":"done"}\\n']));console.log(JSON.stringify(r))""")
    assert r["w"] == [True, False] and r["cut"] is None


@node
def test_every_way_a_run_can_stop_gives_a_reason():
    r = js("""const L='{"type":"start"}\\n';const out={};
out.limited=(await go(async()=>res([L,'{"type":"error","reason":"rate_limited"}\\n']))).cut;
out.busy=(await go(async()=>res([L,'{"type":"error","reason":"model_busy"}\\n']))).cut;
out.ended=(await go(async()=>res([L]))).cut;
out.dropped=(await go(async()=>res([L],{drop:true}))).cut;
out.offline=(await go(async()=>{throw new Error('x')})).cut;
out.http=(await go(async()=>({ok:false,status:500}))).cut;
out.silent=(await go(async()=>res([L],{hang:true}),{silence:120})).cut;
console.log(JSON.stringify(out))""")
    assert r == {"limited": "rate_limited", "busy": "model_busy", "ended": "connection", "dropped": "connection",
                 "offline": "connection", "http": "internal_error", "silent": "model_busy"}


@node
def test_cut_text_names_the_ticket_and_the_cause():
    r = js("console.log(JSON.stringify([cutText('rate_limited',3),cutText('model_busy',1),cutText('connection',0),cutText('whatever',2)]))")
    assert r == ["The live run stopped at ticket 3 of 6 because the free model quota ran out.",
                 "The live run stopped at ticket 1 of 6 because the model was too busy.",
                 "The live run could not start because the connection dropped.",
                 "The live run stopped at ticket 2 of 6 because of an error on our side."]


def test_page_is_built_from_the_real_tickets_and_recordings_and_has_no_mockup_switches():
    old = (R / "index.html").read_text()
    subprocess.run([sys.executable, str(R / "home" / "build_home.py")], check=True, capture_output=True)
    page = (R / "index.html").read_text()
    assert page == old, "index.html is stale: run python3 home/build_home.py"
    assert all(json.dumps(t["message"]) in page for t in TICKETS)
    for name in ("healthy", "stale-tool"):
        for line in (R / "agent" / "recorded" / f"{name}.jsonl").read_text().splitlines():
            assert json.dumps(json.loads(line)).replace("<", "\\u003c") in page
    assert "get('state')" not in page and not any("{{" + k in page for k in ("LIVE", "RECORDINGS", "TICKETS"))
    assert not any("가" <= c <= "힣" for c in page)


def test_the_address_opens_this_page_and_the_console_links_back():
    assert "redirects" not in json.loads((R / "vercel.json").read_text())
    c = (R / "console" / "index.html").read_text()
    assert 'id="try"' in c and "Back to the live run" in c


def test_only_the_new_line_fades_in():
    page = (R / "home" / "page.html").read_text()
    assert """t.s=t.s.map(x=>x.replace(' in">','">'))""" in page      # else every event makes the whole ticket blink
