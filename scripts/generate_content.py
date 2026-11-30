#!/usr/bin/env python3
"""Genera los JSON de Melancoholic a partir de archivos Markdown/TXT.
Los registros escritos manualmente en los JSON se conservan. Los generados
por este script se reconstruyen en cada ejecución.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, list) else []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def write_json(path, items):
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{path.name} actualizado: {len(items)} registro(s)')


def parse_doc(path):
    raw = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n').strip()
    meta = {}
    body = raw
    if raw.startswith('---\n'):
        parts = raw.split('\n---', 1)
        if len(parts) == 2:
            header = parts[0][4:].splitlines()
            images = []
            collecting_images = False
            for line in header:
                stripped = line.strip()
                if collecting_images and stripped.startswith('- '):
                    images.append(stripped[2:].strip().strip('"\''))
                    continue
                collecting_images = False
                if ':' not in line:
                    continue
                key, value = line.split(':', 1)
                key = key.strip().lower()
                value = value.strip().strip('"\'')
                if key == 'images':
                    if value.startswith('[') and value.endswith(']'):
                        images.extend(x.strip().strip('"\'') for x in value[1:-1].split(',') if x.strip())
                    elif not value:
                        collecting_images = True
                else:
                    meta[key] = value
            if images:
                meta['images'] = images
            body = parts[1].lstrip('\n')
    if not meta.get('title'):
        first = next((line.strip() for line in body.splitlines() if line.strip()), path.stem)
        if first.startswith('# '):
            meta['title'] = first[2:].strip()
            body = body.replace(first, '', 1).lstrip('\n')
        elif path.suffix.lower() == '.txt' and len(body.splitlines()) > 1:
            meta['title'] = first
            body = body.splitlines()[1:]
            body = '\n'.join(body).strip()
        else:
            meta['title'] = path.stem.replace('_', ' ').replace('-', ' ').strip().title()
    return meta, body.strip()


def docs(folder):
    base = ROOT / 'content' / folder
    if not base.exists():
        return []
    return sorted((p for p in base.rglob('*') if p.is_file() and p.suffix.lower() in {'.md', '.txt'} and not p.name.startswith('.')), key=lambda p: p.as_posix().lower())


def generated_records(folder, kind):
    out = []
    for path in docs(folder):
        meta, body = parse_doc(path)
        if not body.strip():
            continue
        record = {'_managed_by': 'melancoholic-content-v1', 'title': meta.get('title', path.stem)}
        if kind == 'writing':
            record.update({'date': meta.get('date', ''), 'excerpt': meta.get('excerpt', ''), 'body': body})
        elif kind == 'diary':
            record.update({'date': meta.get('date', ''), 'text': body})
        else:
            images = meta.get('images', [])
            if isinstance(images, str):
                images = [images] if images else []
            legacy_image = meta.get('image', '')
            if legacy_image and legacy_image not in images:
                images.insert(0, legacy_image)
            record.update({'type': meta.get('type', 'Hallazgo'), 'creator': meta.get('creator', ''), 'year': meta.get('year', ''), 'image': legacy_image or (images[0] if images else ''), 'images': images, 'note': body})
        out.append(record)
    return out


def merge_json(filename, generated):
    path = ROOT / filename
    legacy = [x for x in read_json(path) if not (isinstance(x, dict) and x.get('_managed_by') == 'melancoholic-content-v1')]
    write_json(path, legacy + generated)


def main():
    merge_json('writing.json', generated_records('escritura', 'writing'))
    merge_json('diary.json', generated_records('diario', 'diary'))
    merge_json('library.json', generated_records('biblioteca', 'library'))
    merge_json('favorites.json', generated_records('favoritos', 'library'))


if __name__ == '__main__':
    main()
