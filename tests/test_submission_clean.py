"""sc-0014: submission texts (README, credits, docs, deck, console) carry no internal traces:
no Hangul, no wiki links [[...]], no vault paths (projects/), no internal judge phrases."""
import pathlib, re, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]
FILES = ["README.md", "CREDITS.md", "docs/video-script.md", "docs/architecture.md", "docs/citations.md", "console/index.html"]
BAD = [re.compile(r"[가-힣]"), re.compile(r"\[\["), re.compile(r"projects/"), re.compile(r"메인 판단")]

def _deck_text():
    from pptx import Presentation
    p = Presentation(str(R/"docs/deck.pptx"))
    return "\n".join(sh.text_frame.text for s in p.slides for sh in s.shapes if sh.has_text_frame)

def hits():
    subprocess.run([sys.executable, str(R/"console/build_console.py")], check=True, capture_output=True)
    texts = {f: (R/f).read_text() for f in FILES}
    texts["docs/deck.pptx"] = _deck_text()
    return [(f, b.pattern) for f, t in texts.items() for b in BAD if b.search(t)]

def test_submission_texts_have_zero_internal_traces():
    assert hits() == []
