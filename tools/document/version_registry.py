from pathlib import Path
from datetime import datetime,timezone
import json,hashlib

def record_version(project_dir,article_version,change_type,content,reason='',changed_sections=None,parent_version=None,package_version='1.0.0'):
    d=Path(project_dir)/'versions'; d.mkdir(parents=True,exist_ok=True); p=d/'article_versions.jsonl'
    h=hashlib.sha256(content.encode('utf-8')).hexdigest()
    e={'timestamp':datetime.now(timezone.utc).isoformat(),'article_version':article_version,'parent_version':parent_version,'change_type':change_type,'changed_sections':changed_sections or [],'reason':reason,'content_hash':h,'package_version':package_version}
    with p.open('a',encoding='utf-8') as f:f.write(json.dumps(e,ensure_ascii=False)+'\n')
    return e
