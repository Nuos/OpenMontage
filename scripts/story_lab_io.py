from __future__ import annotations
import json
from pathlib import Path

def scene_heading(scene):
    s=scene['slugline']; return f"{s['int_ext']}. {s['location']} - {s['time']}"

def to_fountain(screenplay: dict) -> str:
    out=[f"Title: {screenplay['title']}","Draft date: Story Lab v2","",""]
    for sc in screenplay['scenes']:
        out += [scene_heading(sc),""]
        for b in sc['blocks']:
            t=b['type']
            if t=='action': out += [b['text'],""]
            elif t=='dialogue':
                out.append(b['character'].upper())
                if b.get('parenthetical'): out.append(f"({b['parenthetical']})")
                out += [b['text'],""]
            elif t=='transition': out += [f"> {b['text']}",""]
            elif t=='super': out += [f"SUPER: {b['text']}",""]
            elif t=='sound': out += [f"SOUND: {b['text']}",""]
            elif t=='silence': out += [f"SILENCE — {b['dramatic_function']}",""]
            elif t=='insert': out += [f"INSERT — {b['text']}",""]
            elif t=='shot': out += [f"SHOT — {b['text']}",""]
    return '\n'.join(out).rstrip()+"\n"

def to_markdown(screenplay: dict) -> str:
    out=[f"# {screenplay['title']}","",f"**预计时长：** {screenplay['estimated_runtime_minutes']} 分钟","",f"> {screenplay['logline']}",""]
    for sc in screenplay['scenes']:
        out += [f"## {sc['id']} · {scene_heading(sc)}",""]
        for b in sc['blocks']:
            t=b['type']
            if t=='action': out += [b['text'],""]
            elif t=='dialogue':
                par=f"（{b['parenthetical']}）" if b.get('parenthetical') else ''
                out += [f"**{b['character']}** {par}","",b['text'],""]
            elif t=='sound': out += [f"*声音：{b['text']}*",""]
            elif t=='silence': out += [f"*静默：{b['dramatic_function']}*",""]
            else: out += [f"*{t.upper()}：{b.get('text','')}*",""]
    return '\n'.join(out).rstrip()+"\n"

def load_checkpoint_artifact(project_dir: Path, stage: str, artifact: str):
    cp=project_dir/f'checkpoint_{stage}.json'
    data=json.loads(cp.read_text(encoding='utf-8'))
    return data['artifacts'][artifact]
