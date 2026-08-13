#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import yaml, jsonschema

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('openmontage_root'); args=ap.parse_args(); root=Path(args.openmontage_root).resolve(); errors=[]
    manifest_path=root/'pipeline_defs/story-lab.yaml'
    if not manifest_path.exists(): errors.append('missing pipeline_defs/story-lab.yaml')
    else:
        manifest=yaml.safe_load(manifest_path.read_text(encoding='utf-8'))
        schema_path=root/'schemas/pipelines/pipeline_manifest.schema.json'
        if schema_path.exists():
            try: jsonschema.validate(manifest,json.loads(schema_path.read_text(encoding='utf-8')))
            except Exception as e: errors.append(f'manifest schema: {e}')
        sys.path.insert(0,str(root));
        try:
            from lib.story_lab_contract import validate_manifest_artifact_flow
            errors += validate_manifest_artifact_flow(manifest)
        except Exception as e: errors.append(f'flow validation: {e}')
    for name in ['creative_intake','concept_analysis','creative_proposal','story_bible','story_architecture','screenplay_draft','screenplay_final','rewrite_report','creative_final_review','delivery_manifest']:
        p=root/'schemas/artifacts'/f'{name}.schema.json'
        if not p.exists(): errors.append(f'missing schema {name}'); continue
        try: jsonschema.Draft202012Validator.check_schema(json.loads(p.read_text(encoding='utf-8')))
        except Exception as e: errors.append(f'{name} schema invalid: {e}')
    ai=(root/'schemas/artifacts/__init__.py').read_text(encoding='utf-8') if (root/'schemas/artifacts/__init__.py').exists() else ''
    cp=(root/'lib/checkpoint.py').read_text(encoding='utf-8') if (root/'lib/checkpoint.py').exists() else ''
    if 'STORY-LAB V2 ARTIFACT REGISTRY' not in ai: errors.append('artifact registry patch not installed')
    if 'STORY-LAB V2 CHECKPOINT CONTRACT' not in cp: errors.append('checkpoint contract patch not installed')
    try:
        from schemas.artifacts import ARTIFACT_NAMES
        expected={'creative_intake','concept_analysis','creative_proposal','story_bible','story_architecture','screenplay_draft','screenplay_final','rewrite_report','creative_final_review','delivery_manifest'}
        missing=sorted(expected-set(ARTIFACT_NAMES))
        if missing: errors.append(f'artifact names not live-registered: {missing}')
        from lib.pipeline_loader import load_pipeline
        live=load_pipeline('story-lab')
        if live.get('name')!='story-lab': errors.append('live pipeline loader returned wrong manifest')
    except Exception as e:
        errors.append(f'live OpenMontage import validation: {e}')
    skills=list((root/'skills/pipelines/story-lab').rglob('*.md')) if (root/'skills/pipelines/story-lab').exists() else []
    if len(skills)<18: errors.append(f'expected >=18 story-lab skills, found {len(skills)}')
    if errors:
        print('FAILED'); [print('- '+e) for e in errors]; return 1
    print('PASS: Story Lab v2 installation and contracts validated'); return 0
if __name__=='__main__': raise SystemExit(main())
