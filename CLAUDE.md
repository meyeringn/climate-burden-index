# Climate Burden Index

Composite climate-vulnerability score for every Philadelphia census tract, built from CDC/ATSDR EJI 2024 and SVI 2022. Python pipeline plus a static lookup page (`index.html`, GitHub Pages from `main`).

## Commands
- `python3 -m unittest discover tests -v`: score and equity-audit tests. Run after every change.
- `python3 scripts/build_scores.py`: rebuild `data/cbi-philadelphia.json` from the committed snapshots in `data/raw/` (standard library only, no network).
- `python3 scripts/fetch_sources.py fetch`: re-download sources (needs network, about 3 minutes). The `fetch-data` workflow does this on a schedule and commits the results.
- Preview the page: `python3 -m http.server 8000`, then open http://localhost:8000.

## Rules
- Never invent, hand-edit, or "fill in" a score. Every number on the page comes from `data/cbi-philadelphia.json`, which `build_scores.py` writes. If data is missing, show that it is missing.
- A change to weights or method needs a matching update to `methodology.md` and a test.
- Use identity-first language: "Disabled people", "Disabled residents". Census and CDC variable names (for example "population with a disability") stay as published.
- The page's Content-Security-Policy meta tag allows only Google Fonts. Adding an outside host means updating it.
- Accessibility target is WCAG 2.1 AA. Never use color alone to carry meaning on the map or table.

## Workflow
- Small, targeted edits; don't regenerate `index.html` wholesale.
- Don't commit `__pycache__/` (it's in `.gitignore`).
