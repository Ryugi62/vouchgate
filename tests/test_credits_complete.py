"""Rule (Original Build Window & Disclosure): all third-party components must be credited in the repository.
Every non-stdlib import and every external binary called via subprocess in the repo's .py files is named in CREDITS.md."""
import ast, importlib.util, pathlib, re, sys, sysconfig
R = pathlib.Path(__file__).resolve().parents[1]
LOCAL = {"agent", "api", "domain", "console", "home", "experiments", "tests", "demo", "docs", "conftest"}
ALIAS = {"PIL": "Pillow", "pptx": "python-pptx"}


STDLIB = pathlib.Path(sysconfig.get_paths()["stdlib"]).resolve()


def is_stdlib(top):
    if top in sys.builtin_module_names:
        return True
    spec = importlib.util.find_spec(top)
    if spec is None or spec.origin in (None, "built-in", "frozen"):
        return spec is not None
    o = pathlib.Path(spec.origin).resolve()
    return STDLIB in o.parents and "site-packages" not in o.parts


def third_party():
    mods, bins = set(), set()
    for f in R.rglob("*.py"):
        if ".pytest_cache" in f.parts:
            continue
        src = f.read_text()
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Import):
                names = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
                names = [n.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if top not in LOCAL and not is_stdlib(top):
                    mods.add(ALIAS.get(top, top))
        bins |= set(re.findall(r'\[\s*"(ffmpeg|ffprobe|node)"', src)) | set(re.findall(r'shutil\.which\("(\w+)"\)', src))
    return mods, bins


def test_every_third_party_component_is_credited():
    credits = (R / "CREDITS.md").read_text().lower()
    mods, bins = third_party()
    missing = sorted(x for x in mods | bins if x.lower() not in credits)
    assert missing == [], missing


def test_fonts_used_by_the_video_are_disclosed():
    used = set(re.findall(r'Fonts/(\w+)\.ttc', (R / "docs" / "build_video.py").read_text()))
    credits = (R / "CREDITS.md").read_text()
    assert used and all(u in credits for u in used), used
