from lib.pipeline_loader import get_stage_order, list_pipelines, load_pipeline


def test_news_studio_manifest_loads_and_is_discovered():
    assert "news-studio" in list_pipelines()
    manifest = load_pipeline("news-studio")
    assert manifest["name"] == "news-studio"
    assert manifest["category"] == "documentary"
    assert get_stage_order(manifest) == [
        "research",
        "proposal",
        "script",
        "scene_plan",
        "assets",
        "edit",
        "compose",
        "publish",
    ]


def test_news_studio_has_expected_human_gates():
    manifest = load_pipeline("news-studio")
    stages = {stage["name"]: stage for stage in manifest["stages"]}
    assert stages["proposal"]["human_approval_default"] is True
    assert stages["script"]["human_approval_default"] is True
    assert stages["scene_plan"]["human_approval_default"] is True
    assert stages["assets"]["human_approval_default"] is True
    assert stages["publish"]["human_approval_default"] is True


def test_news_studio_duration_and_source_policy():
    manifest = load_pipeline("news-studio")
    metadata = manifest["metadata"]
    assert metadata["min_duration_seconds"] == 180
    assert metadata["max_duration_seconds"] == 300
    assert metadata["source_visual_policy"] == "real-source-only"
    assert metadata["default_voice_provider"] == "kokoro_http"
    assert metadata["default_voice_id"] == "zf_xiaoxiao"
