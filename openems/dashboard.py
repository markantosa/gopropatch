"""Live progress dashboard: python dashboard.py  ->  http://localhost:8765  (local only)"""
import config, os, re, csv, json, time, http.server
LOG = os.environ.get("DASH_LOG", os.path.join(config.ROOT, "logs", "campaign2_CG3.log"))
TOTAL = int(os.environ.get("DASH_TOTAL", 23))
T0 = time.time(); USED0 = float(os.environ.get("DASH_USED_MIN", 38)) * 60; BUDGET = float(os.environ.get("DASH_BUDGET_MIN", 120)) * 60
PAGE = """<!doctype html><meta charset=utf-8><title>Sweep progress</title>
<style>:root{--bg:#fff;--fg:#1d2330;--mut:#6b7385;--ln:#dde1ea;--ac:#2a6df4;--ok:#1f9d55;--bad:#d64545}
@media(prefers-color-scheme:dark){:root{--bg:#14171f;--fg:#e6e9f0;--mut:#8f97aa;--ln:#2a3040;--ac:#6b9bff}}
body{margin:0;padding:20px 16px;background:var(--bg);color:var(--fg);font:14px system-ui,sans-serif;max-width:860px;margin-inline:auto}
h1{font-size:18px;margin:0 0 14px}.row{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.c{flex:1 1 150px;border:1px solid var(--ln);border-radius:8px;padding:10px 12px}.c b{display:block;font-size:22px}.c span{color:var(--mut);font-size:12px}
.bar{height:10px;background:var(--ln);border-radius:5px;overflow:hidden;margin:6px 0 14px}.bar i{display:block;height:100%;background:var(--ac)}
table{width:100%;border-collapse:collapse}td,th{padding:5px 6px;border-bottom:1px solid var(--ln);text-align:right}td:first-child,th:first-child{text-align:left}
th{color:var(--mut);font-weight:500}.best{color:var(--ok);font-weight:600}</style>
<h1>GoPro coupler sweep</h1><div class=row id=k></div>
<div>Current case: <span id=cur>-</span></div><div class=bar><i id=cb style=width:0></i></div>
<div>Time budget used: <span id=bt></span></div><div class=bar><i id=bb style=width:0></i></div>
<canvas id=ch height=170 style="width:100%;border:1px solid var(--ln);border-radius:8px;margin-bottom:14px"></canvas>
<table><thead><tr><th>case<th>S21 dB<th>S11 dB<th>run s</tr></thead><tbody id=t></tbody></table>
<script>
const $=i=>document.getElementById(i);
async function tick(){try{const d=await (await fetch('/status')).json();
$('k').innerHTML=[['Cases done',d.rows.length+' / '+d.total],['Best S21',d.best?d.best.S21_dB.toFixed(1)+' dB':'-'],['Avg per case',d.avg?d.avg.toFixed(0)+' s':'-'],['ETA',d.eta_min!=null?d.eta_min.toFixed(0)+' min':'-']].map(x=>`<div class=c><b>${x[1]}</b><span>${x[0]}</span></div>`).join('');
$('cur').textContent=d.step?`timestep ${d.step} of ${d.maxstep} (${d.energy})`:(d.finished?'finished':'starting...');$('cb').style.width=Math.min(100,100*d.step/d.maxstep)+'%';
$('bt').textContent=(d.elapsed_min).toFixed(0)+' of '+d.budget+' min';$('bb').style.width=Math.min(100,100*d.elapsed_min/d.budget)+'%';
$('t').innerHTML=d.rows.map(r=>`<tr><td class="${d.best&&r.case==d.best.case?'best':''}">${r.case}<td>${(+r.S21_dB).toFixed(1)}<td>${(+r.S11_dB).toFixed(1)}<td>${r.runtime_s}</tr>`).join('');
const c=$('ch'),x=c.getContext('2d');c.width=c.clientWidth;x.clearRect(0,0,c.width,c.height);const v=d.rows.map(r=>+r.S21_dB);
if(v.length){const lo=Math.min(...v)-1,hi=Math.max(...v)+1,w=c.width,h=c.height;x.strokeStyle=getComputedStyle(document.body).color;x.fillStyle='#2a6df4';x.font='11px system-ui';x.fillText('S21 per case (dB), in run order',8,14);
x.beginPath();v.forEach((y,i)=>{const px=20+i*(w-40)/Math.max(1,22),py=h-20-(y-lo)/(hi-lo)*(h-44);i?x.lineTo(px,py):x.moveTo(px,py)});x.globalAlpha=.4;x.stroke();x.globalAlpha=1;
v.forEach((y,i)=>{const px=20+i*(w-40)/Math.max(1,22),py=h-20-(y-lo)/(hi-lo)*(h-44);x.beginPath();x.arc(px,py,3.5,0,7);x.fill()});x.fillText(hi.toFixed(0),2,28);x.fillText(lo.toFixed(0),2,h-8)}
}catch(e){}}
tick();setInterval(tick,3000);</script>"""
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/status":
            rows = list(csv.DictReader(open(config.RESULTS_CSV))) if os.path.exists(config.RESULTS_CSV) else []
            tail = open(LOG, errors="ignore").read()[-6000:] if os.path.exists(LOG) else ""
            m = re.findall(r"Timestep:\s+(\d+).*?Energy: ~([\d.e+-]+) \(\s*([-\d.]+)dB\)", tail)
            fin = "DONE" in tail
            avg = sum(float(r["runtime_s"]) for r in rows) / len(rows) if rows else None
            el = (USED0 + time.time() - T0) / 60
            left = max(0, TOTAL - len(rows))
            best = max(rows, key=lambda r: float(r["S21_dB"])) if rows else None
            if best: best = dict(best, S21_dB=float(best["S21_dB"]))
            d = dict(rows=rows, best=best, avg=avg, eta_min=(left * avg / 60 if avg else None), elapsed_min=el, finished=fin,
                     step=int(m[-1][0]) if m and not fin else 0, maxstep=15000, energy=(m[-1][2] + " dB" if m else ""), total=TOTAL, budget=int(BUDGET / 60))
            body = json.dumps(d).encode(); ct = "application/json"
        else: body = PAGE.encode(); ct = "text/html; charset=utf-8"
        self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(body)
http.server.ThreadingHTTPServer(("127.0.0.1", 8765), H).serve_forever()
