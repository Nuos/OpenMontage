"""Visual reality QA — deterministic exposure/color sanity checks for generated images."""
from __future__ import annotations
from pathlib import Path
from typing import Any
from tools.base_tool import BaseTool, ToolTier, ToolStability, ToolRuntime, ExecutionMode, Determinism, ResourceProfile, ToolResult

PROFILES = {
    "day": {"max_crushed_black_percent": 2.0, "max_deep_shadow_percent": 25.0, "min_median_luma": 65.0, "max_highlight_clip_percent": 3.0},
    "dawn_dusk": {"max_crushed_black_percent": 3.0, "max_deep_shadow_percent": 35.0, "min_median_luma": 45.0, "max_highlight_clip_percent": 4.0},
    "night": {"max_crushed_black_percent": 5.0, "max_deep_shadow_percent": 55.0, "min_median_luma": 24.0, "max_highlight_clip_percent": 5.0},
}

class VisualRealityQA(BaseTool):
    name = "visual_reality_qa"
    version = "2.0.0"
    tier = ToolTier.ANALYZE
    stability = ToolStability.BETA
    runtime = ToolRuntime.LOCAL
    execution_mode = ExecutionMode.SYNC
    determinism = Determinism.DETERMINISTIC
    capability = "analysis"
    provider = "openmontage"
    dependencies = ["python:PIL"]
    install_instructions = "pip install Pillow"
    capabilities = ["measure_black_crush", "measure_shadow_dominance", "measure_luminance", "measure_chroma", "measure_shadow_texture"]
    best_for = ["camera tests", "detecting globally blackened generations", "exposure/color sanity checks"]
    not_good_for = ["judging actor identity", "judging whether a face is photorealistic", "semantic material recognition"]
    resource_profile = ResourceProfile(cpu_cores=1, ram_mb=512, vram_mb=0, disk_mb=50, network_required=False)
    input_schema = {"type":"object","required":["image_path"],"properties":{"image_path":{"type":"string"},"profile":{"type":"string","enum":["day","dawn_dusk","night","custom"],"default":"dawn_dusk"},"thresholds":{"type":"object"}}}
    output_schema = {"type":"object","required":["pass","metrics","thresholds","failures","semantic_review_required"]}
    user_visible_verification = ["Review crushed-black/deep-shadow percentages", "Then run semantic visual review for real-human/material identity"]

    @staticmethod
    def _percentile(hist:list[int], q:float)->float:
        total=sum(hist); target=total*q; acc=0
        for i,n in enumerate(hist):
            acc += n
            if acc >= target:
                return float(i)
        return 255.0

    def execute(self, inputs:dict[str,Any])->ToolResult:
        # Import lazily: OpenMontage registry must be able to discover this tool even when Pillow is not installed.
        from PIL import Image, ImageFilter, ImageStat
        path=Path(inputs["image_path"])
        if not path.is_file():
            return ToolResult(success=False,error=f"Image not found: {path}")
        profile=inputs.get("profile","dawn_dusk")
        thresholds=dict(PROFILES.get(profile, PROFILES["dawn_dusk"]))
        thresholds.update(inputs.get("thresholds") or {})
        work=Image.open(path).convert("RGB")
        work.thumbnail((1600,1600))
        gray=work.convert("L"); hist=gray.histogram(); total=sum(hist)
        crushed=sum(hist[:9])*100.0/total
        deep=sum(hist[:25])*100.0/total
        clip=sum(hist[248:])*100.0/total
        mean=float(ImageStat.Stat(gray).mean[0]); median=self._percentile(hist,0.5)
        rgb=list(work.getdata())
        chromas=[max(px)-min(px) for px in rgb]
        mean_chroma=sum(chromas)/len(chromas)
        near_gray=sum(1 for c in chromas if c <= 8)*100.0/len(chromas)
        edges=gray.filter(ImageFilter.FIND_EDGES)
        gvals=list(gray.getdata()); evals=list(edges.getdata())
        shadow_edges=[e for g,e in zip(gvals,evals) if g < 64]
        shadow_texture=(sum(shadow_edges)/len(shadow_edges)) if shadow_edges else 0.0
        metrics={
            "crushed_black_percent":round(crushed,3),
            "deep_shadow_percent":round(deep,3),
            "highlight_clip_percent":round(clip,3),
            "mean_luma":round(mean,2),
            "median_luma":round(median,2),
            "mean_chroma":round(mean_chroma,2),
            "near_gray_percent":round(near_gray,2),
            "shadow_texture_proxy":round(shadow_texture,2),
            "width":work.width,
            "height":work.height,
        }
        failures=[]
        if crushed > float(thresholds["max_crushed_black_percent"]): failures.append("crushed_black_exceeds_limit")
        if deep > float(thresholds["max_deep_shadow_percent"]): failures.append("deep_shadow_exceeds_limit")
        if median < float(thresholds["min_median_luma"]): failures.append("median_luma_below_profile_floor")
        if clip > float(thresholds["max_highlight_clip_percent"]): failures.append("highlight_clip_exceeds_limit")
        data={"pass":not failures,"profile":profile,"metrics":metrics,"thresholds":thresholds,"failures":failures,"semantic_review_required":True,"semantic_review_note":"Technical metrics cannot judge live-action actor realism or recognize material classes; run visual-reality-reviewer next."}
        return ToolResult(success=True,data=data)
