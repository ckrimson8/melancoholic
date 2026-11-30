#!/usr/bin/env python3
"""Regenera gallery.json a partir de las imágenes de assets/gallery/.
Conserva los pies de foto ya existentes para las rutas que no cambian.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GALLERY_DIR = ROOT / "assets" / "gallery"
JSON_FILE = ROOT / "gallery.json"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}

try:
    previous = json.loads(JSON_FILE.read_text(encoding="utf-8"))
    if not isinstance(previous, list):
        previous = []
except (FileNotFoundError, json.JSONDecodeError):
    previous = []

captions = {
    item.get("image"): item.get("caption", "")
    for item in previous
    if isinstance(item, dict) and isinstance(item.get("image"), str)
}

images = sorted(
    (p for p in GALLERY_DIR.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS and not p.name.startswith(".")),
    key=lambda p: p.as_posix().lower(),
)
items = []
for image in images:
    relative = image.relative_to(ROOT).as_posix()
    caption = captions.get(relative)
    if not caption:
        caption = image.stem.replace("_", " ").replace("-", " ").strip()
    items.append({"image": relative, "caption": caption})

JSON_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"gallery.json actualizado: {len(items)} imagen(es)")
