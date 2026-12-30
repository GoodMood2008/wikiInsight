from back_end.app.routers.health import get_health


def test_health_ok():
    out = get_health()
    assert out["status"] == "ok"
    assert "version" in out

