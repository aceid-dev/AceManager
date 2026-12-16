from pathlib import Path
import threading
import time

from src.services import engine_service as service


def test_invalid_id_does_not_touch_vlc(monkeypatch):
    calls = []
    monkeypatch.setattr(service, "start_player", lambda *a, **k: calls.append(a))
    ok, output = service.run_captured(service.play, "abc")
    assert ok is False and "40" in output and not calls


def test_save_config_rejects_bad_domain(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "config_path", lambda: tmp_path / "config.ini")
    ok, _ = service.run_captured(service.save_config, "ftp://x", "lista")
    assert ok is False


def test_run_captured_handles_exit():
    def fail():
        raise SystemExit("fallo")
    assert service.run_captured(fail) == (False, "[ERROR] fallo")


def test_apply_url_splits_domain_and_name(monkeypatch):
    saved = []
    monkeypatch.setattr(service, "save_config", lambda *a: saved.append(a) or True)
    assert service.apply_url("https://host.com/a/b/lista.m3u")
    assert saved == [("https://host.com/a/b", "lista.m3u")]


def test_absolute_list_url_does_not_require_domain(monkeypatch, tmp_path):
    path = tmp_path / "config.ini"
    path.write_text("dominio = https://old.example\nlista = old.m3u\n", encoding="ascii")
    monkeypatch.setattr(service, "config_path", lambda: path)
    assert service.save_config("", "https://cdn.example/path/lista.m3u")
    content = path.read_text(encoding="ascii")
    assert "dominio = \n" in content
    assert "lista = https://cdn.example/path/lista.m3u" in content


def test_relative_list_requires_valid_domain(monkeypatch, tmp_path):
    monkeypatch.setattr(service, "config_path", lambda: tmp_path / "config.ini")
    assert service.save_config("", "lista.m3u") is False


def test_play_starts_engine_before_launching_player(monkeypatch):
    calls = []
    running = {"value": False}
    monkeypatch.setattr(service, "extract_ace_stream_id", lambda value: value)
    monkeypatch.setattr(service, "is_running", lambda: running["value"])
    def start_engine():
        calls.append("start")
        running["value"] = True
        return True
    monkeypatch.setattr(service, "start_ace_engine", start_engine)
    monkeypatch.setattr(service, "start_player", lambda *a, **k: calls.append("player") or True)
    assert service.play("a" * 40)
    assert calls == ["start", "player"]


def test_play_does_not_launch_player_if_engine_fails(monkeypatch):
    calls = []
    monkeypatch.setattr(service, "extract_ace_stream_id", lambda value: value)
    monkeypatch.setattr(service, "is_running", lambda: False)
    monkeypatch.setattr(service, "start_ace_engine", lambda: False)
    monkeypatch.setattr(service, "start_player", lambda *a, **k: calls.append("player") or True)
    assert service.play("a" * 40) is False
    assert not calls


def test_run_captured_serializes_global_stream_redirection():
    active = 0
    max_active = 0
    guard = threading.Lock()
    def action():
        nonlocal active, max_active
        with guard:
            active += 1
            max_active = max(max_active, active)
        time.sleep(0.03)
        with guard:
            active -= 1
        return True
    threads = [threading.Thread(target=service.run_captured, args=(action,)) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert max_active == 1


def test_config_reader_and_list_launcher_share_resolver(monkeypatch, tmp_path):
    path = tmp_path / "config.ini"
    path.write_text("dominio = https://example.com\nlista = channels.m3u\n", encoding="ascii")
    monkeypatch.setattr(service, "config_path", lambda: path)
    monkeypatch.setattr(service, "resolve_config_file", lambda: path)
    monkeypatch.setattr(service.lista_acestream, "resolve_config_file", lambda: path)
    assert service.read_config() == ("https://example.com", "channels.m3u")
    assert service.lista_acestream.find_config_ini() == path


def test_split_list_url_preserves_query_string():
    assert service.fix.split_list_url("https://host.example/path/lista.m3u?token=abc") == (
        "https://host.example/path", "lista.m3u?token=abc"
    )
