"""Devpost written summary (docs/devpost-story.md), drafted before the form opens:
the standard Devpost story sections, every number traceable to README or an experiment output file,
honest about users, no internal traces."""
import pathlib, re
R = pathlib.Path(__file__).resolve().parents[1]
S = (R / "docs" / "devpost-story.md").read_text()
SECTIONS = ["## Inspiration", "## What it does", "## How we built it", "## Challenges we ran into",
            "## Accomplishments that we're proud of", "## What we learned", "## What's next"]


def test_has_every_devpost_section_in_order():
    pos = [S.find(h) for h in SECTIONS]
    assert -1 not in pos and pos == sorted(pos), pos


def test_every_number_is_in_readme_or_an_output_file():
    corpus = (R / "README.md").read_text() + "".join(p.read_text() for p in (R / "experiments").glob("out-*"))
    nums = set(re.findall(r"\d[\d,]*(?:\.\d+)?%?", S))
    missing = sorted(n for n in nums if n not in corpus)
    assert missing == [], missing


def test_honest_about_users_and_clean():
    assert "no paying customer" in S and "no external users yet" in S
    assert not re.search(r"[가-힣]|\[\[|projects/", S)
    assert len(S) <= 6000


def test_story_test_count_matches_readme_quickstart():
    story = re.search(r"(\d+) tests check", S).group(1)
    readme = re.search(r"→ (\d+) tests green", (R / "README.md").read_text()).group(1)
    assert story == readme
