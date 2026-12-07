"""Render the two "aura"-style cards on the profile README.

  assets/profile-signal.svg  live stats tiles, from data/contributions.json + the public GitHub API
  assets/stack-card.svg      grouped toolkit chips, from data/stack.json

Same rules as the other scripts here: self-contained SVG, SMIL animation only,
presentation attributes instead of <style>, no external fonts or images.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
BG0, BG1 = "#0d1117", "#161b22"
PANEL_STROKE = "#2f81f7"
TEXT, MUTED = "#e6edf3", "#8b949e"
ORBS = [  # (cx, cy, r, color, peak opacity)
    (110, 20, 190, "#58a6ff", 0.55),
    (560, 60, 170, "#39d353", 0.32),
    (470, 250, 170, "#a371f7", 0.50),
    (830, 210, 150, "#2dd4bf", 0.42),
]
TILE_COLORS = ["#58a6ff", "#39c5cf", "#a371f7", "#3fb950"]


def frame(width: int, height: int, title: str, subtitle: str, label: str) -> tuple[list[str], str]:
    """Background, glow orbs, inner panel and heading. Returns (parts, closing tag)."""
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="{escape(label)}" font-family="{FONT}">',
        "<defs>",
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/>'
        f'<stop offset="0.54" stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/></linearGradient>',
    ]
    for i, (_, _, _, c, o) in enumerate(ORBS):
        p.append(
            f'<radialGradient id="orb{i}"><stop offset="0" stop-color="{c}" stop-opacity="{o}"/>'
            f'<stop offset="0.58" stop-color="{c}" stop-opacity="{o / 4:.2f}"/>'
            f'<stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>'
        )
    p.append(f'<clipPath id="clip"><rect width="{width}" height="{height}" rx="18"/></clipPath>')
    p.append("</defs>")
    p.append('<g clip-path="url(#clip)">')
    p.append(f'<rect width="{width}" height="{height}" fill="url(#bg)"/>')
    for i, (cx, cy, r, _, _) in enumerate(ORBS):
        dur = 7 + i * 1.7
        p.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#orb{i})">'
            f'<animate attributeName="r" values="{r};{r * 1.15:.0f};{r}" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.75;1;0.75" dur="{dur:.1f}s" repeatCount="indefinite"/>'
            "</circle>"
        )
    p.append("</g>")
    p.append(f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="18" fill="none" '
             f'stroke="{PANEL_STROKE}" stroke-opacity="0.45"/>')
    p.append(f'<rect x="26" y="24" width="{width - 52}" height="{height - 48}" rx="18" fill="{BG0}" '
             f'fill-opacity="0.55" stroke="{PANEL_STROKE}" stroke-opacity="0.5"/>')
    p.append(f'<text x="46" y="66" font-size="27" font-weight="800" fill="{TEXT}">{escape(title)}</text>')
    p.append(f'<text x="47" y="90" font-size="13" font-weight="600" fill="{MUTED}" letter-spacing="0.4">'
             f'{escape(subtitle)}</text>')
    return p, "</svg>"


def fade_in(delay: float) -> str:
    return (f'<animate attributeName="opacity" from="0" to="1" begin="{delay:.2f}s" dur="0.6s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" from="0,10" to="0,0" '
            f'begin="{delay:.2f}s" dur="0.6s" fill="freeze"/>')


def fmt(n: int) -> str:
    return f"{n / 1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def render_signal(contrib: dict, repos: int) -> str:
    days = contrib.get("days", [])
    active = sum(1 for d in days if d.get("count", 0) > 0)
    tiles = [
        ("Contributions", fmt(contrib.get("total_contributions", 0)), "past year", active / max(len(days), 1)),
        ("Longest streak", f'{contrib.get("longest_streak", {}).get("length", 0)}d', "consecutive days",
         min(contrib.get("longest_streak", {}).get("length", 0) / 120, 1)),
        ("Active days", str(active), f"of {len(days)}", active / max(len(days), 1)),
        ("Public repos", str(repos), "and counting", min(repos / 20, 1)),
    ]
    w, h = 860, 260
    p, end = frame(w, h, "Profile Signal", "Live GitHub activity, refreshed daily", "Profile stats card")
    tw, gap, x0, y0, th = 176, 18, 46, 108, 108
    for i, (label, value, note, frac) in enumerate(tiles):
        x = x0 + i * (tw + gap)
        c = TILE_COLORS[i]
        p.append(f'<g opacity="0">{fade_in(0.15 + i * 0.15)}')
        p.append(f'<rect x="{x}" y="{y0}" width="{tw}" height="{th}" rx="16" fill="{BG0}" fill-opacity="0.85" '
                 f'stroke="{c}" stroke-opacity="0.55"/>')
        p.append(f'<text x="{x + 20}" y="{y0 + 28}" font-size="12" font-weight="700" fill="{MUTED}" '
                 f'letter-spacing="0.8">{escape(label)}</text>')
        p.append(f'<text x="{x + 20}" y="{y0 + 66}" font-size="32" font-weight="800" fill="{c}">{escape(value)}</text>')
        p.append(f'<text x="{x + 20 + len(value) * 19 + 6}" y="{y0 + 66}" font-size="11" fill="{MUTED}">'
                 f'{escape(note)}</text>')
        bw = tw - 40
        p.append(f'<rect x="{x + 20}" y="{y0 + 82}" width="{bw}" height="6" rx="3" fill="#30363d"/>')
        fill = max(bw * frac, 8)
        p.append(f'<rect x="{x + 20}" y="{y0 + 82}" width="0" height="6" rx="3" fill="{c}">'
                 f'<animate attributeName="width" from="0" to="{fill:.1f}" begin="{0.5 + i * 0.15:.2f}s" '
                 f'dur="1.1s" fill="freeze"/></rect>')
        p.append("</g>")
    p.append(end)
    return "\n".join(p)


def render_stack(stack: dict) -> str:
    groups = stack["groups"]
    w = 860
    h = 140 + len(groups) * 46
    p, end = frame(w, h, stack.get("title", "Toolkit"), stack.get("subtitle", ""), "Tech stack card")
    p.append(f'<text x="{w - 60}" y="66" font-size="13" font-weight="700" fill="#58a6ff" text-anchor="end">'
             f'&gt; stack.scan<tspan fill="#58a6ff">'
             f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/> _</tspan></text>')
    y = 138
    for gi, g in enumerate(groups):
        c = g.get("color", TILE_COLORS[gi % len(TILE_COLORS)])
        p.append(f'<g opacity="0">{fade_in(0.15 + gi * 0.18)}')
        p.append(f'<circle cx="52" cy="{y - 4}" r="5" fill="{c}"/>')
        p.append(f'<text x="66" y="{y}" font-size="13" font-weight="700" fill="{TEXT}">{escape(g["name"])}</text>')
        x = 214
        for item in g["items"]:
            cw = len(item) * 6.9 + 26
            if x + cw > w - 46:
                break
            p.append(f'<rect x="{x}" y="{y - 19}" width="{cw:.0f}" height="26" rx="13" fill="{c}" fill-opacity="0.12" '
                     f'stroke="{c}" stroke-opacity="0.6"/>')
            p.append(f'<text x="{x + cw / 2:.0f}" y="{y - 1}" font-size="12.5" font-weight="600" fill="{TEXT}" '
                     f'text-anchor="middle">{escape(item)}</text>')
            x += cw + 10
        p.append("</g>")
        y += 46
    p.append(end)
    return "\n".join(p)


def public_repo_count(user: str, fallback: int) -> int:
    try:
        import requests  # installed in the workflow
        r = requests.get(f"https://api.github.com/users/{user}", timeout=15)
        r.raise_for_status()
        return int(r.json()["public_repos"])
    except Exception:
        return fallback


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-u", "--user", default="Hanumath1506")
    ap.add_argument("--contrib", type=Path, default=Path("data/contributions.json"))
    ap.add_argument("--stack", type=Path, default=Path("data/stack.json"))
    ap.add_argument("--repos", type=int, default=None, help="override public repo count (skips the API call)")
    ap.add_argument("--outdir", type=Path, default=Path("assets"))
    a = ap.parse_args()

    contrib = json.loads(a.contrib.read_text(encoding="utf-8"))
    repos = a.repos if a.repos is not None else public_repo_count(a.user, 0)
    (a.outdir / "profile-signal.svg").write_text(render_signal(contrib, repos), encoding="utf-8")
    (a.outdir / "stack-card.svg").write_text(render_stack(json.loads(a.stack.read_text(encoding="utf-8"))),
                                             encoding="utf-8")
    print(f"done -> {a.outdir}/profile-signal.svg, {a.outdir}/stack-card.svg (repos={repos})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
