"""Extract archived feedback with bundled pypdf and render read-only page previews."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

from pypdf import PdfReader
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/completion/phase7_pdf"
OUT.mkdir(exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
sources = []
for path in sorted((ROOT / "doc/archive/week5").glob("DICTATOR_*.pdf")):
    reader = PdfReader(path)
    pages = [{"page": i, "text": page.extract_text(extraction_mode="layout")} for i, page in enumerate(reader.pages, 1)]
    prefix = OUT/path.stem
    prefix.with_suffix(".json").write_text(json.dumps(pages, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    prefix.with_suffix(".txt").write_text("\n\n".join(f"=== PDF PAGE {p['page']} ===\n{p['text']}" for p in pages), encoding="utf-8", newline="\n")
    cmd = [shutil.which("pdftoppm"), "-scale-to", "1200", "-png", str(path), str(prefix)]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert result.returncode == 0, result.stderr
    images = sorted(OUT.glob(path.stem + "-*.png"))
    assert len(images) == len(pages)
    for offset in range(0, len(images), 4):
        sheet = Image.new("RGB", (1240, 1640), "#dddddd")
        draw = ImageDraw.Draw(sheet)
        for i, image in enumerate(images[offset:offset+4]):
            page = Image.open(image).convert("RGB")
            page.thumbnail((600, 790))
            x, y = (i % 2) * 620 + 10, (i // 2) * 820 + 25
            sheet.paste(page, (x, y))
            draw.text((x, y-18), image.stem, fill="black")
        sheet.save(OUT / f"{path.stem}_contact_{offset//4+1}.png")
    sources.append({"file": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "pages": len(pages), "extractor": "bundled pypdf", "render_command": cmd, "render_exit_code": result.returncode})
    print(path.name, len(pages), "pages", sum(len(p["text"]) for p in pages), "characters")
(ROOT/"build/completion/phase7_pdf_sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
