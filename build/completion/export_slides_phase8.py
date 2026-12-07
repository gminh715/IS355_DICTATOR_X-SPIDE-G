"""Export the current PPTX using PowerPoint, without editing or saving its bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import win32com.client

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True, type=Path)
parser.add_argument("--pdf", required=True, type=Path)
parser.add_argument("--images", required=True, type=Path)
args = parser.parse_args()
args.images.mkdir(parents=True, exist_ok=True)
args.pdf.parent.mkdir(parents=True, exist_ok=True)
sys.stdout.reconfigure(encoding="utf-8")
before = hashlib.sha256(args.input.read_bytes()).hexdigest()
app = win32com.client.DispatchEx("PowerPoint.Application")
initial_count = app.Presentations.Count
deck = None
try:
    app.AutomationSecurity = 3
    deck = app.Presentations.Open(str(args.input.resolve()), -1, 0, 0)
    print("PowerPoint", app.Version, "slides", deck.Slides.Count, flush=True)
    for i in range(1, deck.Slides.Count + 1):
        deck.Slides(i).Export(str((args.images/f"slide-{i:02d}.png").resolve()), "PNG", 1600, 900)
    deck.SaveAs(str(args.pdf.resolve()), 32)
finally:
    if deck is not None:
        deck.Close()
    if initial_count == 0:
        app.Quit()
assert hashlib.sha256(args.input.read_bytes()).hexdigest() == before
receipt = {"pptx": str(args.input.resolve()), "pptx_sha256": before, "pdf": str(args.pdf.resolve()), "pdf_sha256": hashlib.sha256(args.pdf.read_bytes()).hexdigest(), "renderer": "Microsoft PowerPoint COM; macros disabled; source opened read-only with no window", "images": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.images.glob("slide-*.png"))}}
(args.images/"export_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8", newline="\n")
print("Exported current PPTX to PDF and PNGs; source bytes unchanged.")
