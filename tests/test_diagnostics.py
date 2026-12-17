from bravo.diagnostics import report, scrub


def test_scrub_hides_secrets():
    text = ("key sk-ant-api03-abcdefghijkl ANTHROPIC_API_KEY=sk-x password: hunter2 "
            "http://1.2.3.4:8765/#key=AbC_123 ghp_" + "a" * 30)
    out = scrub(text, ["mywebtoken"])
    for secret in ("sk-ant-api03-abcdefghijkl", "hunter2", "AbC_123", "ghp_aaaa", "sk-x"):
        assert secret not in out
    assert "[hidden]" in out


def test_report_has_status_and_no_secrets(settings, store, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-SECRETSECRET")
    (settings.home / "web_token").write_text("TOKEN123456", encoding="utf-8")
    (settings.home / "bravo.log").write_text("started\nusing key sk-ant-api03-SECRETSECRET\n"
                                             "link http://x/#key=TOKEN123456\n", encoding="utf-8")
    store.create_objective("Build slugify")
    text = report(settings, store)
    assert "build" in text and "claude key: saved" in text and "Build slugify" in text
    assert "SECRETSECRET" not in text and "TOKEN123456" not in text
