"""데모 덱(로컬) — README 「Core metrics」 정의 문장을 그대로 읽어 넣는다(문장 복붙 대신 원문 인용으로 3곳 일치 보장)."""
import re, pathlib
from pptx import Presentation
from pptx.util import Pt
R = pathlib.Path(__file__).resolve().parents[1]
readme = (R/"README.md").read_text()
defs = [l[2:] for l in re.search(r"## Core metrics.*?\n(- \*\*Verifier.*?\n- \*\*Human.*?\n)", readme, re.S).group(1).splitlines()]
defs = [d.replace("**", "") for d in defs]
e6 = (R/"experiments/out-e6.txt").read_text(); e7 = (R/"experiments/out-e7.txt").read_text()
up = re.search(r"상한 ([\d.]+%)", e6).group(1); red = re.findall(r"감소율 ([\d.]+%)", e7)
slides = [("VouchGate — Verifier-Budgeted Agent Autonomy", ["The verifier that grants \"success\" has an error budget too.", "Over budget → it loses approval rights → its promotions are rolled back."]),
          ("Metric definitions", defs),
          ("Results (replay, labeled)", [f"Real-model verifier: 0 false passes / 78 audited PASS, 95% upper bound {up} (injected errors)", f"Human approvals: -{red[1]} real-model stream, -{red[0]} rollback stream", "Over-limit payments: 8 refusal receipts / 9 requests (synthetic requests)"]),
          ("Limits", ["Naturally occurring real-model false passes so far: 0.", "Worker and verifier share a model family; correlated errors not measured."])]
p = Presentation()
for title, lines in slides:
    s = p.slides.add_slide(p.slide_layouts[1]); s.shapes.title.text = title
    tf = s.placeholders[1].text_frame; tf.text = lines[0]
    for l in lines[1:]: tf.add_paragraph().text = l
    for para in tf.paragraphs:
        for r in para.runs: r.font.size = Pt(18)
p.save(R/"docs/deck.pptx"); print("slides", len(slides))
