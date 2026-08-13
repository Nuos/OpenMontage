"""Generate the 3 sample shots for dont-look-back (assets Phase 10).

Submits C3-S04 and C7-S03 (P-S02 already submitted), then polls all three,
downloads, probes, and records traceability into generation_workflow.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ["https_proxy"] = "http://127.0.0.1:4780"
os.environ["http_proxy"] = "http://127.0.0.1:4780"

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.tool_registry import registry  # noqa: E402

PROJ = ROOT / "projects" / "dont-look-back"
PROMPTS = PROJ / "prompts"
VIDEO = PROJ / "assets" / "video"
ART = PROJ / "artifacts"

SAMPLES = {
    "P-S02": {"num_frames": 121, "task_id": "task_NJfp1tv2TxQTuufybF8n2FRUiqLZMKQg"},
    "C3-S04": {"num_frames": 241},
    "C7-S03": {"num_frames": 121},
}

registry.discover()
tool = registry._tools["agnes_video"]


def load_prompt(shot_id: str) -> str:
    text = (PROMPTS / f"prompt_{shot_id}.txt").read_text(encoding="utf-8")
    return text.split("\n", 1)[1].strip()


def main() -> int:
    results: dict[str, dict] = {}

    # 1) submit the two remaining samples (poll=False, rate-limit handled by client)
    for shot_id in ("C3-S04", "C7-S03"):
        prompt = load_prompt(shot_id)
        res = tool.execute({
            "prompt": prompt,
            "operation": "text_to_video",
            "width": 1152, "height": 768,
            "num_frames": SAMPLES[shot_id]["num_frames"],
            "frame_rate": 24,
            "poll": False,
            "output_path": str(VIDEO / f"sample_{shot_id}.mp4"),
        })
        print(f"[submit] {shot_id}: success={res.success}", flush=True)
        if res.success:
            SAMPLES[shot_id]["task_id"] = res.data["task_id"]
            SAMPLES[shot_id]["video_id"] = res.data.get("video_id")
        else:
            print(f"[submit] {shot_id} FAILED: {res.error}", flush=True)
            results[shot_id] = {"error": res.error}
        time.sleep(2)

    # 2) poll all three (sequential polling is fine; each waits for its own task)
    from tools import agnes_client
    for shot_id, spec in SAMPLES.items():
        if shot_id in results:
            continue
        task_id = spec["task_id"]
        print(f"[poll] {shot_id} task={task_id} waiting...", flush=True)
        final = agnes_client.wait_for_video(task_id, video_id=spec.get("video_id"), max_wait_seconds=1800)
        results[shot_id] = {"task_id": task_id, **final}

    # 3) download + probe via the tool's own execute? No — re-run execute would re-submit.
    #    Use agnes_client download directly.
    for shot_id, spec in SAMPLES.items():
        if shot_id in results and "error" in results[shot_id]:
            continue
        final = results[shot_id]
        url = agnes_client.find_media_url(final, agnes_client.VIDEO_URL_KEYS)
        if not url:
            print(f"[download] {shot_id}: no media URL in final response", flush=True)
            continue
        out = VIDEO / f"sample_{shot_id}.mp4"
        agnes_client.download_url(url, out, timeout=600)
        print(f"[download] {shot_id} -> {out} ({out.stat().st_size} bytes)", flush=True)
        results[shot_id]["local_path"] = str(out)

    # 4) probe
    from tools.video._shared import probe_output
    for shot_id in list(results):
        if "local_path" not in results[shot_id]:
            continue
        p = Path(results[shot_id]["local_path"])
        if p.is_file():
            results[shot_id]["probe"] = probe_output(p)

    # 5) persist
    (ART / "sample_results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== SAMPLE SUMMARY ===", flush=True)
    for shot_id, r in results.items():
        print(shot_id, "->", json.dumps({k: v for k, v in r.items() if k != "probe"}, ensure_ascii=False)[:300], flush=True)
    print("results saved:", ART / "sample_results.json", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
