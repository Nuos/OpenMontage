from pathlib import Path
from lib.pipeline_loader import load_pipeline
from schemas.artifacts import load_schema
ROOT=Path(__file__).resolve().parents[2]
PIPES=['director','cinematography','visual-production']
GEN={'image_selector','video_selector'}

def test_load_and_paths():
    for name in PIPES:
        m=load_pipeline(name)
        assert len({s['name'] for s in m['stages']})==len(m['stages'])
        for sk in m.get('required_skills',[]):
            if not sk.startswith('meta/'):
                assert (ROOT/'skills'/(sk+'.md')).exists(), sk
        for s in m['stages']:
            if s.get('skill'): assert (ROOT/'skills'/(s['skill']+'.md')).exists(), s['skill']
            for a in s.get('produces',[]): load_schema(a)

def test_generation_is_blocked_before_preflight():
    for name in ['cinematography','visual-production']:
        seen=False
        for s in load_pipeline(name)['stages']:
            if s['name']=='prompt_preflight': seen=True
            if GEN.intersection(s.get('tools_available',[])): assert seen, (name,s['name'])

def test_director_never_generates_and_alignment_is_present():
    m=load_pipeline('director'); names=[s['name'] for s in m['stages']]
    assert 'department_alignment' in names
    assert not any(GEN.intersection(s.get('tools_available',[])) for s in m['stages'])

def test_visual_production_gate_order():
    names=[s['name'] for s in load_pipeline('visual-production')['stages']]
    assert names.index('prompt_preflight') < names.index('camera_test') < names.index('visual_reality_review') < names.index('prompt_package') < names.index('production_generation') < names.index('final_visual_review')

def test_reality_artifacts():
    for a in ['production_design_contract','material_albedo_contract','casting_reality_contract','character_reality_contract','prompt_preflight_report','visual_reality_report','final_visual_review']:
        load_schema(a)
