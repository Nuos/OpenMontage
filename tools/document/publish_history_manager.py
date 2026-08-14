"""Local publication-history import, deduplication, and recording tool."""
from __future__ import annotations
import json,re
from pathlib import Path
from difflib import SequenceMatcher
from datetime import datetime,timezone


def normalize(s:str)->str:
    return re.sub(r'[^0-9A-Za-z\u3400-\u9fff]+','',s or '').lower()

def bigrams(s:str)->set[str]:
    s=normalize(s); return {s[i:i+2] for i in range(max(0,len(s)-1))} or ({s} if s else set())

def jaccard(a:set,b:set)->float:
    return len(a&b)/len(a|b) if a|b else 0.0

def parse_publish_log(path:Path):
    rows=[]
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.startswith('|'): continue
        parts=[x.strip() for x in line.strip('|').split('|')]
        if len(parts)>=3 and re.match(r'\d{4}-',parts[0]):
            tag_text=parts[3] if len(parts)>=4 else ''
            rows.append({'date':parts[0],'title':parts[1],'media_id':parts[2],'topic_tags':[x for x in re.split(r'[/,，；; ]+',tag_text) if x]})
    return rows

def score(query:dict,entry:dict)->float:
    title_seq=SequenceMatcher(None,normalize(query.get('title','')),normalize(entry.get('title',''))).ratio()
    title_bg=jaccard(bigrams(query.get('title','')),bigrams(entry.get('title','')))
    tags=jaccard(set(query.get('topic_tags',[])),set(entry.get('topic_tags',[])))
    keywords=jaccard(set(query.get('keywords',[])),set(entry.get('keywords',[])))
    return round(0.50*title_seq+0.35*title_bg+0.10*tags+0.05*keywords,4)

def risk_level(v:float)->str:
    if v>=0.82:return 'NEAR_DUPLICATE_BLOCK'
    if v>=0.62:return 'SAME_TOPIC_NEW_ANGLE_REQUIRED'
    return 'DISTINCT'

class PublicationHistoryManager:
    version='1.0.0'
    def __init__(self,root='~/Documents/wechat-final-publish'):
        self.root=Path(root).expanduser(); self.root.mkdir(parents=True,exist_ok=True)
        (self.root/'entries').mkdir(exist_ok=True); (self.root/'versions').mkdir(exist_ok=True)
    def _write_cache(self,rows):
        tag_counts={}
        for r in rows:
            for tag in r.get('topic_tags',[]): tag_counts[tag]=tag_counts.get(tag,0)+1
        cache={'updated_at':datetime.now(timezone.utc).isoformat(),'record_count':len(rows),'tag_counts':dict(sorted(tag_counts.items(),key=lambda x:(-x[1],x[0]))),'recent_titles':[r.get('title','') for r in rows[-50:]]}
        (self.root/'topic_cache.json').write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf-8')
        return cache
    def import_markdown(self,path):
        source=Path(path); rows=parse_publish_log(source); idx=self.root/'index.jsonl'
        with idx.open('w',encoding='utf-8') as f:
            for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
        target=self.root/'PUBLISH_LOG.md'
        if source.resolve()!=target.resolve(): target.write_text(source.read_text(encoding='utf-8'),encoding='utf-8')
        self._write_cache(rows)
        return len(rows)
    def entries(self):
        idx=self.root/'index.jsonl'
        if not idx.exists():
            md=self.root/'PUBLISH_LOG.md'
            if md.exists(): self.import_markdown(md)
        if not idx.exists(): return []
        return [json.loads(x) for x in idx.read_text(encoding='utf-8').splitlines() if x.strip()]
    def check(self,query):
        matches=sorted([({**e},score(query,e)) for e in self.entries()],key=lambda x:x[1],reverse=True)[:8]
        top=matches[0][1] if matches else 0.0
        return {'risk_score':top,'risk_level':risk_level(top),'matched_entries':[{**e,'score':s} for e,s in matches]}
    def append(self,entry):
        idx=self.root/'index.jsonl'; entry=dict(entry); entry.setdefault('recorded_at',datetime.now(timezone.utc).isoformat())
        with idx.open('a',encoding='utf-8') as f:f.write(json.dumps(entry,ensure_ascii=False)+'\n')
        md=self.root/'PUBLISH_LOG.md'
        if not md.exists(): md.write_text('# WeChat Publication History (Deduplication)'+'\n\n'+'| Date | Title | media_id | Topic tags |\\n|---|---|---|---|'+'\n',encoding='utf-8')
        def clean(v): return str(v or '').replace('|','｜').replace('\n',' ')
        tags='/'.join(entry.get('topic_tags',[]))
        row='| '+clean(entry.get('date',''))+' | '+clean(entry.get('title',''))+' | '+clean(entry.get('media_id',''))+' | '+clean(tags)+' |\n'
        with md.open('a',encoding='utf-8') as f:f.write(row)
        self._write_cache(self.entries())
        return entry
