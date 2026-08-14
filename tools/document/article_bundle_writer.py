"""Deterministic article file writer and hasher."""
from pathlib import Path
import hashlib,json,re

def safe_name(v):
    v=re.sub(r'[\\/:*?"<>|]+','-',v.strip()); v=re.sub(r'\s+','-',v).strip('.-'); return v[:100] or 'article'
def write_bundle(project_dir,title,content,fmt='html',metadata=None):
    d=Path(project_dir).expanduser().resolve()/'renders'; d.mkdir(parents=True,exist_ok=True)
    ext={'html':'.html','wechat_html':'.html','markdown':'.md','text':'.txt'}[fmt]
    p=d/(safe_name(title)+ext); p.write_text(content,encoding='utf-8'); raw=content.encode('utf-8'); h=hashlib.sha256(raw).hexdigest()
    m=p.with_suffix('.meta.json'); m.write_text(json.dumps({'title':title,'format':fmt,'path':str(p),'sha256':h,'bytes':len(raw),'metadata':metadata or {}},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'content_path':str(p),'metadata_path':str(m),'sha256':h,'bytes':len(raw)}
