"""Local/exported-index cover selector; does not scrape the network."""
from pathlib import Path
import json,re

def _tokens(s): return set(x.lower() for x in re.findall(r'[A-Za-z0-9]+|[\u3400-\u9fff]{2,}',s or ''))
def select_cover(topic,tags,local_dirs=None,wechat_index=None):
    q=_tokens(topic)|set(x.lower() for x in tags or [])
    c=[]
    for d in local_dirs or []:
        p=Path(d).expanduser()
        if p.exists():
            for f in p.rglob('*'):
                if f.suffix.lower() in ('.jpg','.jpeg','.png','.webp'):
                    s=len(q&_tokens(f.stem)); c.append((s,0,str(f),'local'))
    if wechat_index and Path(wechat_index).exists():
        data=json.loads(Path(wechat_index).read_text(encoding='utf-8'))
        for x in data if isinstance(data,list) else data.get('items',[]):
            s=len(q&_tokens(str(x.get('name',''))+' '+ ' '.join(x.get('tags',[]))))
            c.append((s,1,x.get('media_id') or x.get('path'),'wechat_material_index'))
    c.sort(key=lambda x:(-x[0],x[1],str(x[2])))
    return {'selected':c[0][2] if c and c[0][0]>0 else None,'source':c[0][3] if c and c[0][0]>0 else None,'candidates':[{'score':a,'source':d,'ref':r} for a,b,r,d in c[:10]]}
