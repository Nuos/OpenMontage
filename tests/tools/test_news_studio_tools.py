from tools.audio.kokoro_http_tts import KokoroHttpTTS
from tools.capture.news_web_capture import NewsWebCapture
from tools.tool_registry import registry


def test_kokoro_contract_defaults(monkeypatch):
    monkeypatch.setenv("KOKORO_TTS_BASE_URL", "https://kokoro.example.test")
    tool = KokoroHttpTTS()
    assert tool.name == "kokoro_http_tts"
    assert tool.capability == "tts"
    assert tool.provider == "kokoro_http"
    assert tool.DEFAULT_VOICE_ID == "zf_xiaoxiao"


def test_news_web_capture_rejects_non_http_url(tmp_path):
    tool = NewsWebCapture()
    result = tool.execute({
        "url": "file:///etc/hosts",
        "output_path": str(tmp_path / "capture.png"),
    })
    assert result.success is False
    assert "http(s)" in (result.error or "")


def test_registry_auto_discovers_news_tools():
    registry.clear()
    registry.discover()
    assert registry.get("kokoro_http_tts") is not None
    assert registry.get("news_web_capture") is not None
