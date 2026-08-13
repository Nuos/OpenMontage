#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, shutil, zipfile
from datetime import datetime, timezone
from pathlib import Path
from story_lab_io import load_checkpoint_artifact, to_fountain, to_markdown

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--project-dir',required=True); ap.add_argument('--output-dir'); args=ap.parse_args()
    project=Path(args.project_dir).resolve(); out=Path(args.output_dir).resolve() if args.output_dir else project/'delivery'
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    screenplay=load_checkpoint_artifact(project,'rewrite','screenplay_final')
    bible=load_checkpoint_artifact(project,'story_bible','story_bible')
    arch=load_checkpoint_artifact(project,'architecture','story_architecture')
    qa=load_checkpoint_artifact(project,'final_qa','creative_final_review')
    proposal=load_checkpoint_artifact(project,'creative_proposal','creative_proposal')
    optional={}
    for stage,artifact in [('intake','creative_intake'),('analysis','concept_analysis'),('rewrite','rewrite_report')]:
        try: optional[artifact]=load_checkpoint_artifact(project,stage,artifact)
        except Exception: pass
    dump(out/'screenplay_final.json',screenplay); (out/'screenplay_final.fountain').write_text(to_fountain(screenplay),encoding='utf-8'); (out/'screenplay_final.md').write_text(to_markdown(screenplay),encoding='utf-8')
    dump(out/'story_bible.json',bible); dump(out/'story_architecture.json',arch); dump(out/'creative_final_review.json',qa); dump(out/'creative_proposal.json',proposal)
    for name,obj in optional.items(): dump(out/f'{name}.json',obj)
    handoff=["# Downstream Handoff","","## Approved Direction",proposal['approval']['canonical_direction_summary'],"","## Character Anchors"]
    handoff += [f"- {c['name']}: desire={c['desire']}; arc={c['arc']}" for c in bible['characters']]
    handoff += ["","## World Rules"]+[f"- {r['id']}: {r['rule']}" for r in bible['world_rules']]
    handoff += ["","## Visual Motifs"]+[f"- {x}" for x in bible['motif_system']['visual']]
    handoff += ["","## Sound Motifs"]+[f"- {x}" for x in bible['motif_system']['sound']]
    handoff += ["","## QA Verdict",f"- {qa['verdict']}",f"- {qa['reviewer_summary']}"]
    (out/'HANDOFF.md').write_text('\n'.join(handoff)+'\n',encoding='utf-8')
    index=["# Story Lab Delivery","",f"Project: {screenplay['project_id']}",f"Title: {screenplay['title']}",f"QA: {qa['verdict']}","","## Files"]
    for p in sorted(out.iterdir()): index.append(f"- {p.name}")
    (out/'INDEX.md').write_text('\n'.join(index)+'\n',encoding='utf-8')
    files=[]
    for p in sorted(out.iterdir()):
        if p.is_file(): files.append({'path':p.name,'artifact':None,'sha256':sha(p),'bytes':p.stat().st_size})
    runtime={'version':'2.0','project_id':screenplay['project_id'],'generated_at':datetime.now(timezone.utc).isoformat(),'files':files,'qa_verdict':qa['verdict']}
    dump(out/'package_runtime_manifest.json',runtime)
    zip_path=out.parent/f"{screenplay['project_id']}-story-lab-delivery.zip"
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.iterdir()): z.write(p,p.name)
    digest=sha(zip_path); (zip_path.with_suffix(zip_path.suffix+'.sha256')).write_text(f"{digest}  {zip_path.name}\n",encoding='utf-8')
    print(json.dumps({'package_root':str(out),'package_zip':str(zip_path),'package_sha256':digest,'files':len(files)+1},indent=2))
if __name__=='__main__': main()
