"""Before the repo goes public: every file in the tree (not only the submission texts) has
no home paths, no e-mail addresses, no API-key-shaped strings; the video carries only container-format tags (no encoder/title/location/creation time)."""
import pathlib, re, subprocess, zipfile
R = pathlib.Path(__file__).resolve().parents[1]
BAD = {"home path": re.compile(r"/Users/|/home/[a-z]"), "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
       "openai key": re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "google key": re.compile(r"AIza[0-9A-Za-z_-]{30,}"),
       "github token": re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}")}
SKIP = {".git", ".pytest_cache", "__pycache__"}


def texts():
    for f in sorted(R.rglob("*")):
        if f.is_dir() or SKIP & set(f.parts) or f.name == pathlib.Path(__file__).name:
            continue
        if f.suffix == ".pptx":
            with zipfile.ZipFile(f) as z:
                yield f, "\n".join(z.read(n).decode("utf-8", "ignore") for n in z.namelist() if n.endswith(".xml"))
        elif f.suffix in (".jpg", ".png", ".mp4"):
            continue
        else:
            yield f, f.read_text("utf-8", "ignore")


def hits():
    return [(str(f.relative_to(R)), k, m.group(0)) for f, t in texts() for k, rx in BAD.items() for m in [rx.search(t)] if m]


def test_tree_has_no_private_traces():
    assert hits() == []


def test_video_has_no_metadata_tags():
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags", "-of", "default=nw=1",
                          str(R / "docs" / "demo.mp4")], capture_output=True, text=True).stdout.strip()
    keys = {l.split("=", 1)[0] for l in out.splitlines() if l}
    assert keys <= {"TAG:major_brand", "TAG:minor_version", "TAG:compatible_brands"}, keys  # container format only
