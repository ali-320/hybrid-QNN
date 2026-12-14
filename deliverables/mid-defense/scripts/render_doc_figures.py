"""Render the document figure sources (uml/plantuml/fig_*.puml) to PNGs in latex_src/figures/.

Uses the Kroki REST service. Fails loudly: a diagram that does not render
stops the script rather than leaving a stale PNG in place.
"""

from __future__ import annotations

from pathlib import Path
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
PUML_DIR = ROOT / "uml" / "plantuml"
OUT_DIR = ROOT / "latex_src" / "figures"
KROKI = "https://kroki.io/plantuml/png"


def render(source: str, dest: Path) -> int:
    req = urllib.request.Request(
        KROKI,
        data=source.encode("utf-8"),
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            # Kroki sits behind Cloudflare, which rejects the default urllib agent.
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            png = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise SystemExit(f"FAILED {dest.name}: HTTP {exc.code}\n{detail}")
    if len(png) < 1000 or not png.startswith(b"\x89PNG"):
        raise SystemExit(f"FAILED {dest.name}: response was not a PNG ({len(png)} bytes)")
    dest.write_bytes(png)
    return len(png)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = sorted(PUML_DIR.glob("fig_*.puml"))
    if not sources:
        raise SystemExit(f"no fig_*.puml found in {PUML_DIR}")
    for src in sources:
        dest = OUT_DIR / f"{src.stem}.png"
        size = render(src.read_text(encoding="utf-8"), dest)
        print(f"  OK  {dest.name:32s} {size:>9,} bytes")
    print(f"\n{len(sources)} figure(s) rendered into {OUT_DIR}")


if __name__ == "__main__":
    main()
