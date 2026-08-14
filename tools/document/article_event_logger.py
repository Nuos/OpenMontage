from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime,timezone

BLOCKED_KEYS={'prompt','chain_of_thought','reasoning','access_token','cookie','api_key','password'}
def _sanitize(obj):
    if isinstance(obj,dict): return {k:_sanitize(v) for k,v in obj.items() if k.lower() not in BLOCKED_KEYS}
    if isinstance(obj,list): return [_sanitize(x) for x in obj]
    return obj

def log_event(project_dir,event):
    d=Path(project_dir)/'events'; d.mkdir(parents=True,exist_ok=True); p=d/'article_events.jsonl'
    e=_sanitize(dict(event)); e.setdefault('timestamp',datetime.now(timezone.utc).isoformat())
    with p.open('a',encoding='utf-8') as f:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    return str(p)
