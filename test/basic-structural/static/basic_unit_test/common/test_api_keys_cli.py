"""api_keys_cli: keys are never printed, unset keys are skipped, statuses map to OK/FAIL."""
# pylint: disable=missing-function-docstring
from ai_platform.backend.ui_layer.cli import api_keys_cli as cli
from ai_platform.common.util import env


def test_unset_key_is_reported_not_set(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert cli.check("OPENAI_API_KEY") == {"name": "OPENAI_API_KEY", "status": None,
                                           "ok": False, "note": "not set"}


def test_status_and_key_never_printed(monkeypatch, capsys):
    secret = "sk-test-SECRET-123"
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    monkeypatch.setattr(cli, "load_env", lambda: False)
    calls = []

    def fake(url, headers, timeout):  # pylint: disable=unused-argument
        calls.append((url, headers))
        return 401, "bad key"

    monkeypatch.setattr(cli, "_request", fake)
    assert cli.main(["OPENAI_API_KEY"]) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "401" in out and secret not in out
    assert calls[0][1]["Authorization"] == f"Bearer {secret}"


def test_load_env_reads_file_without_overriding(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("AIP_A=from_file\nAIP_B=x\nAIP_C=${AIP_B}y\n", encoding="utf-8")
    monkeypatch.setenv("AIP_A", "from_shell")
    for name in ("AIP_B", "AIP_C"):
        monkeypatch.delenv(name, raising=False)
    assert env.load_env(path) is True
    assert env.has_key("AIP_B") and not env.has_key("AIP_MISSING")
    import os  # pylint: disable=import-outside-toplevel
    assert os.environ["AIP_A"] == "from_shell" and os.environ["AIP_C"] == "xy"
    assert env.load_env(tmp_path / "absent") is False
