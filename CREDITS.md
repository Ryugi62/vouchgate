# Credits

## Open-source components
- pytest 8.4.2 — test runner (MIT)
- python-pptx 1.0.2 — builds docs/deck.pptx (MIT)
- Python standard library only in domain/, console/, agent/ and api/
- Pillow 11.3.0 — renders the demo video frames in docs/build_video.py (MIT-CMU / HPND)
- FFmpeg 7.0 (ffmpeg, ffprobe) — encodes docs/demo.mp4 and checks its duration/tags in tests; called as an external program, not bundled (LGPL-2.1+/GPL depending on build)
- Node.js v24 (node) — runs tests/test_console_input.py and tests/test_home.py to check the browser code; those tests are skipped if node is absent (MIT)
- Playwright (Chromium) — records docs/live-run.mp4 in docs/record_live_run.py (Apache-2.0)

## Fonts
- Menlo and HelveticaNeue (macOS system fonts) — used only to rasterize captions and terminal text into docs/demo.mp4; font files are not included in this repository

## Models used during experiments (not shipped)
- Anthropic Claude (sub-agents) — worker answers and verifier verdicts in experiments/e2–e6
- Google Gemini (gemini-3.8-flash via REST) — independent idea-judging only, not part of the product

## Models used by the live run
- Google Gemini 3.5 Flash-Lite (worker agent) and Gemini 3.1 Flash-Lite (verifier agent), via the Gemini API free tier; each is the other's fallback
- Hosting: Vercel (serverless function and static page), GitHub Pages (console)

## Development assistance
- Anthropic Claude Code — used to write code, tests and documentation in this repository

## External code
- None copied. Comparison references (TrustRail, earned-autonomy repos, AWS staged-autonomy design) are cited in README, no code reused.
