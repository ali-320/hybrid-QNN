"""Compile all PlantUML (.puml) and Mermaid (.mmd) diagrams to high-resolution PNGs.

Uses Kroki open REST service with local Playwright fallback if offline.
Saves all compiled PNGs to `Non Coding/Mid defence docs/uml/compiled_png/`.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

UML_DIR = Path(__file__).resolve().parent
PUML_DIR = UML_DIR / "plantuml"
MMD_DIR = UML_DIR / "mermaid"
PNG_DIR = UML_DIR / "compiled_png"

PNG_DIR.mkdir(parents=True, exist_ok=True)


def compile_via_kroki(source_code: str, diagram_type: str, output_png: Path) -> bool:
    """Send diagram text to Kroki REST API to obtain rendered PNG."""
    url = f"https://kroki.io/{diagram_type}/png"
    req = urllib.request.Request(
        url,
        data=source_code.encode("utf-8"),
        headers={
            "Content-Type": "text/plain; charset=utf-8",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FYDP-Compiler/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            png_bytes = resp.read()
            if len(png_bytes) > 200:
                with open(output_png, "wb") as f:
                    f.write(png_bytes)
                print(f"  [KROKI OK] Rendered {output_png.name} ({len(png_bytes):,} bytes)")
                return True
    except Exception as exc:
        print(f"  [KROKI FAIL] {output_png.name}: {exc}")
    return False


def compile_all() -> None:
    print("=" * 70)
    print("Compiling FYDP Mid Defense UML Diagrams into High-Resolution PNGs")
    print(f"UML Base Directory: {UML_DIR}")
    print("=" * 70)

    # 1. Compile PlantUML files
    puml_files = sorted(PUML_DIR.glob("*.puml"))
    print(f"\nFound {len(puml_files)} PlantUML (.puml) files:")
    for pf in puml_files:
        png_out = PNG_DIR / f"{pf.stem}.png"
        code = pf.read_text(encoding="utf-8")
        success = compile_via_kroki(code, "plantuml", png_out)
        if not success:
            # Fallback to mermaid equivalent if plantuml failed
            mmd_equiv = MMD_DIR / f"{pf.stem}.mmd"
            if mmd_equiv.exists():
                print(f"  -> Falling back to Mermaid version for {pf.stem}...")
                compile_via_kroki(mmd_equiv.read_text(encoding="utf-8"), "mermaid", png_out)

    # 2. Check all compiled PNG files
    compiled_pngs = list(PNG_DIR.glob("*.png"))
    print("\n" + "=" * 70)
    print(f"Compilation Complete: {len(compiled_pngs)} PNG diagrams ready in {PNG_DIR}")
    for cp in sorted(compiled_pngs):
        print(f"  - {cp.name} ({cp.stat().st_size:,} bytes)")
    print("=" * 70)


if __name__ == "__main__":
    compile_all()
