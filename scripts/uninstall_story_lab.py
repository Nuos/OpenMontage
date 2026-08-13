#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, shutil
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('openmontage_root'); args=ap.parse_args(); repo=Path(args.openmontage_root).resolve()
    receipt_path=repo/'.story_lab_install/receipt.json'
    if not receipt_path.exists(): raise SystemExit('No Story Lab install receipt found')
    receipt=json.loads(receipt_path.read_text(encoding='utf-8')); backup=repo/receipt['backup']
    for rel in ['schemas/artifacts/__init__.py','lib/checkpoint.py']:
        src=backup/rel
        if not src.exists(): raise SystemExit(f'Missing backup: {src}')
        shutil.copy2(src,repo/rel)
    for rel in receipt.get('installed_files',[]):
        p=repo/rel
        if p.exists() and rel not in ['lib/checkpoint.py','schemas/artifacts/__init__.py']: p.unlink()
    for name in ['story_lab_io.py','package_story_lab.py','validate_story_lab.py','uninstall_story_lab.py']:
        p=repo/'scripts'/name
        if p.exists(): p.unlink()
    print('Story Lab overlay removed; core files restored from backup.')
if __name__=='__main__': main()
