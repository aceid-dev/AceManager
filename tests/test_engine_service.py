from src.services import engine_service as service


def test_invalid_id_does_not_touch_vlc(monkeypatch):
    calls = []
    monkeypatch.setattr(service, "start_player", lambda *a, **k: calls.append(a))
    ok, output = service.run_captured(service.play, "abc")
    assert ok is False and "40" in output and not calls


def test_save_config_rejects_bad_domain():
    ok, _ = service.run_captured(service.save_config, "ftp://x", "lista")
    assert ok is False


def test_run_captured_handles_exit():
    def fail():
        raise SystemExit("fallo")

    assert service.run_captured(fail) == (False, "[ERROR] fallo")
