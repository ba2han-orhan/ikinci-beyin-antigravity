#!/usr/bin/env python3
"""Vault'ta sözcük araması: `kaynak:satır` ve eşleşen paragrafı verir.

Kullanım (vault kökünde): python .beyin/scripts/memory_lookup.py "sorgu" --format text
"""
import argparse
import json
from pathlib import Path
import sys
import authority
import memory_search


def print_text(rows):
    if not rows:
        print('sonuç yok')
    for row in rows:
        print(f"{row['source']}:{row.get('line', 1)}  [{row.get('section', '')}]  {row['score']}")
        print(row['text'])


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):  # Windows konsolu cp1254
        stream.reconfigure(encoding='utf-8', errors='replace')
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('query')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--historical', action='store_true', help='eski kararları öne al')
    parser.add_argument('--kb', action='store_true', help='550 derlenmiş makaleleri de ara')
    parser.add_argument('--engine', choices=('sources', 'pilot'), default='sources')
    parser.add_argument('--format', choices=('json', 'text'), default='json')
    parser.add_argument('--limit', type=int, default=5)
    args = parser.parse_args()
    if args.limit < 0:
        parser.error('--limit negatif olamaz')
    if not args.root.is_dir():
        parser.error(f'--root bir dizin değil: {args.root}')
    try:
        skipped = []
        if args.engine == 'pilot':
            rows = authority.lookup(args.root, args.query, args.historical)[:args.limit]
        else:
            index = memory_search.SearchIndex(args.root, exclude=() if args.kb else (memory_search.KB_CONCEPTS,))
            rows, skipped = index.lookup(args.query, args.historical, args.limit), index.skipped
        if args.format == 'text':
            print_text(rows)
        else:
            print(json.dumps(rows, ensure_ascii=False))
        if skipped:
            print(f'atlanan: {len(skipped)} not', file=sys.stderr)
    except (OSError, ValueError) as error:
        print(json.dumps({'error': type(error).__name__}))
        raise SystemExit(1)
