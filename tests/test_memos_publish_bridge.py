"""Memos publish adapter contracts for the writer and environment loader."""

import json
import os

import pytest

import memos_cli
from haber_kurator.modules import writer


class _Response:
    def __init__(self, payload):
        self.body = json.dumps(payload).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_post_to_memos_success_path(monkeypatch):
    monkeypatch.setattr(memos_cli, "load_env", lambda: None)
    monkeypatch.setenv("MEMOS_API_URL", "https://memos.test/api/v1/memos")
    monkeypatch.setenv("MEMOS_TOKEN", "token")
    requests = []

    def fake_urlopen(request, timeout=15):
        requests.append((request, timeout))
        return _Response({"name": "memos/memo-123"})

    monkeypatch.setattr(memos_cli.urllib.request, "urlopen", fake_urlopen)
    result = writer.WriterMixin().post_to_memos("article body", "news")

    assert result == "memo-123"
    assert len(requests) == 1
    assert requests[0][0].get_method() == "POST"
    assert requests[0][0].full_url == "https://memos.test/api/v1/memos"


def test_post_memo_rejects_success_response_without_id():
    from unittest.mock import patch

    with patch.object(memos_cli, "_get_url_token", return_value=("https://memos.test", "token")), \
            patch.object(memos_cli, "_api_request", return_value={}):
        with pytest.raises(RuntimeError, match="memo name"):
            memos_cli.post_memo("article")


def test_post_memo_rejects_empty_id(capsys):
    from unittest.mock import patch

    with patch.object(memos_cli, "_get_url_token", return_value=("https://memos.test", "token")), \
            patch.object(memos_cli, "_api_request", return_value={"name": "memos/"}):
        with pytest.raises(RuntimeError, match="valid memo ID"):
            memos_cli.post_memo("article")
    assert "Success!" not in capsys.readouterr().out


def test_load_env_preserves_existing_environment_values(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("MEMOS_TOKEN=file-token\nMEMOS_API_URL=https://file.test\n", encoding="utf-8")
    monkeypatch.setattr(memos_cli.os.path, "join", lambda *_: str(env_file))
    monkeypatch.setenv("MEMOS_TOKEN", "process-token")
    monkeypatch.delenv("MEMOS_API_URL", raising=False)

    memos_cli.load_env()

    assert os.environ["MEMOS_TOKEN"] == "process-token"
    assert os.environ["MEMOS_API_URL"] == "https://file.test"


def test_post_to_memos_missing_token_logs_error(monkeypatch, caplog):
    monkeypatch.setattr(memos_cli, "load_env", lambda: None)
    monkeypatch.delenv("MEMOS_TOKEN", raising=False)

    assert writer.WriterMixin().post_to_memos("article") is None
    assert "MEMOS_TOKEN" in caplog.text


def test_writer_load_env_delegates_to_memos_cli(monkeypatch):
    called = []
    monkeypatch.setattr(writer, "load_env", lambda: called.append(True))

    writer.WriterMixin()._load_env()

    assert called == [True]
