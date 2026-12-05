"""Backend coverage for the /v2/admin routes that had zero tests before
this pass: /admins (GET/POST/DELETE), /otps (sms_gateway-blocked case),
/otps/lookup, /logs (Module 54 Live Logs tab), /feedback. Same fixtures
and session pattern as the existing test_admin_*.py files.
"""
from __future__ import annotations

from unittest.mock import patch

import pytest

from agro_mirai.api.app import create_app
from agro_mirai.persistence.sqlite_store import SQLiteDataStore


def _app_and_client(config_overrides=None):
    store = SQLiteDataStore(":memory:")
    config = {"TESTING": True, "DATA_STORE": store, "API_KEY": "x", "FARMER_ID": "y"}
    if config_overrides:
        config.update(config_overrides)
    app = create_app(config)
    return app, app.test_client()


def _admin_session(client, store, phone="+919000000090", name="Admin"):
    from _otp_helpers import register_and_login

    register_and_login(client, phone, name=name)
    admin = store.get_farmer_by_phone(phone)
    admin.role = "admin"
    store.save_farmer(admin)
    register_and_login(client, phone, name=name)
    return admin


def _farmer_session(client, phone, name="Farmer"):
    from _otp_helpers import register_and_login

    register_and_login(client, phone, name=name)


# ── /admins ──────────────────────────────────────────────────────────────────

def test_list_admins_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000101")
    resp = client.get("/v2/admin/admins")
    assert resp.status_code == 403


def test_list_admins_returns_only_admin_role():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    admin = _admin_session(client, store)
    _farmer_session(client, "+919000000102", name="Plain")
    from _otp_helpers import register_and_login
    register_and_login(client, "+919000000090", name="Admin")  # back to admin session

    resp = client.get("/v2/admin/admins")
    assert resp.status_code == 200
    ids = {i["id"] for i in resp.get_json()["items"]}
    assert admin.id in ids
    assert len(ids) == 1


def test_create_admin_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000103")
    resp = client.post("/v2/admin/admins", json={"email": "new@x.com", "password": "longenough1"})
    assert resp.status_code == 403


def test_create_admin_happy_path_writes_audit_log():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)

    resp = client.post("/v2/admin/admins", json={
        "email": "newadmin@example.com", "password": "longenough1", "name": "New Admin",
    })
    assert resp.status_code == 201
    body = resp.get_json()
    assert body["role"] == "admin"
    assert body["name"] == "New Admin"

    created = store.get_farmer_by_email("newadmin@example.com")
    assert created is not None
    assert created.role == "admin"

    audit = [a for a in store.list_audit_log() if a.action == "admin.create"]
    assert len(audit) == 1
    assert audit[0].target_id == created.id


def test_create_admin_defaults_name_from_email_local_part():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)

    resp = client.post("/v2/admin/admins", json={"email": "localpart@example.com", "password": "longenough1"})
    assert resp.status_code == 201
    assert resp.get_json()["name"] == "localpart"


@pytest.mark.parametrize("body,expected_status", [
    ({"email": "", "password": "longenough1"}, 400),
    ({"email": "not-an-email", "password": "longenough1"}, 400),
    ({"email": "ok@example.com", "password": "short"}, 400),
    ({"email": "ok@example.com"}, 400),
    ({}, 400),
])
def test_create_admin_rejects_invalid_input(body, expected_status):
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.post("/v2/admin/admins", json=body)
    assert resp.status_code == expected_status
    assert resp.get_json()["error"]["code"] == "INVALID_INPUT"


def test_create_admin_rejects_duplicate_email():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)

    first = client.post("/v2/admin/admins", json={"email": "dup@example.com", "password": "longenough1"})
    assert first.status_code == 201
    second = client.post("/v2/admin/admins", json={"email": "dup@example.com", "password": "longenough1"})
    assert second.status_code == 409
    assert second.get_json()["error"]["code"] == "CONFLICT"


def test_create_admin_email_is_case_and_whitespace_normalized_for_dup_check():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)

    assert client.post("/v2/admin/admins", json={"email": "Case@Example.com", "password": "longenough1"}).status_code == 201
    dup = client.post("/v2/admin/admins", json={"email": "  case@example.com  ", "password": "longenough1"})
    assert dup.status_code == 409


def test_revoke_admin_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000104")
    resp = client.delete("/v2/admin/admins/some-id")
    assert resp.status_code == 403


def test_revoke_admin_demotes_and_audits():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)

    other = client.post("/v2/admin/admins", json={"email": "other@example.com", "password": "longenough1"}).get_json()
    resp = client.delete(f"/v2/admin/admins/{other['id']}")
    assert resp.status_code == 200
    assert resp.get_json() == {"revoked": True}

    reloaded = store.get_farmer(other["id"])
    assert reloaded.role == "farmer"

    audit = [a for a in store.list_audit_log() if a.action == "admin.revoke"]
    assert len(audit) == 1
    assert audit[0].target_id == other["id"]


def test_revoke_admin_cannot_revoke_self():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    admin = _admin_session(client, store)

    resp = client.delete(f"/v2/admin/admins/{admin.id}")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "INVALID_INPUT"
    assert store.get_farmer(admin.id).role == "admin"


def test_revoke_admin_404_when_not_found():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.delete("/v2/admin/admins/does-not-exist")
    assert resp.status_code == 404


def test_revoke_admin_404_when_target_is_not_an_admin():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    _farmer_session(client, "+919000000105", name="PlainFarmer")
    plain = store.get_farmer_by_phone("+919000000105")
    from _otp_helpers import register_and_login
    register_and_login(client, "+919000000090", name="Admin")

    resp = client.delete(f"/v2/admin/admins/{plain.id}")
    assert resp.status_code == 404


# ── /otps (dev/demo pending-OTP list) ────────────────────────────────────────

def test_pending_otps_blocked_with_real_sms_provider_configured():
    app, client = _app_and_client({"OTP_PROVIDER": "sms_gateway"})
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.get("/v2/admin/otps")
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "NOT_FOUND"


def test_pending_otps_allowed_with_log_provider():
    app, client = _app_and_client({"OTP_PROVIDER": "log"})
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.get("/v2/admin/otps")
    assert resp.status_code == 200
    assert "items" in resp.get_json()


# ── /otps/lookup (Render-log backup path) ────────────────────────────────────

def test_otp_lookup_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000106")
    resp = client.get("/v2/admin/otps/lookup?phone=+919000000106")
    assert resp.status_code == 403


def test_otp_lookup_rejects_invalid_phone():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.get("/v2/admin/otps/lookup?phone=not-a-phone")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "BAD_REQUEST"


def test_otp_lookup_404_when_render_has_no_match():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    with patch("agro_mirai.api.routes.admin.find_latest_otp", return_value=None):
        resp = client.get("/v2/admin/otps/lookup?phone=+919000000199")
    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "NOT_FOUND"


def test_otp_lookup_returns_found_otp_with_age():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    found = {"phone": "+919000000199", "otp": "123456", "issued_at": "2026-01-01T00:00:00+00:00"}
    with patch("agro_mirai.api.routes.admin.find_latest_otp", return_value=found), \
         patch("agro_mirai.api.routes.admin.seconds_old", return_value=42):
        resp = client.get("/v2/admin/otps/lookup?phone=+919000000199")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["otp"] == "123456"
    assert body["seconds_old"] == 42


# ── /logs (Live Logs tab, Module 54) ─────────────────────────────────────────

def test_live_logs_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000107")
    resp = client.get("/v2/admin/logs")
    assert resp.status_code == 403


def test_live_logs_unauthenticated_gets_401():
    app, client = _app_and_client()
    resp = client.get("/v2/admin/logs")
    assert resp.status_code == 401


def test_live_logs_degrades_gracefully_when_render_unreachable():
    """Never 500s on a Render-side failure -- same contract as
    /otps/lookup's backing client, which already returns a clean
    ok:false dict rather than raising."""
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    with patch("agro_mirai.api.routes.admin.fetch_recent_logs",
               return_value={"ok": False, "logs": [], "error": "Render API not configured"}):
        resp = client.get("/v2/admin/logs")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["ok"] is False
    assert body["logs"] == []
    assert "error" in body


def test_live_logs_returns_logs_on_success():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    fake = {"ok": True, "logs": [{"timestamp": "2026-01-01T00:00:00Z", "message": "hello"}], "error": None}
    with patch("agro_mirai.api.routes.admin.fetch_recent_logs", return_value=fake) as mock_fetch:
        resp = client.get("/v2/admin/logs")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["ok"] is True
    assert body["logs"][0]["message"] == "hello"
    mock_fetch.assert_called_once_with(limit=200, start_time=None)


def test_live_logs_passes_since_cursor_through_to_fetch():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    fake = {"ok": True, "logs": [], "error": None}
    with patch("agro_mirai.api.routes.admin.fetch_recent_logs", return_value=fake) as mock_fetch:
        resp = client.get("/v2/admin/logs?since=2026-01-01T00%3A00%3A00Z")
    assert resp.status_code == 200
    mock_fetch.assert_called_once_with(limit=200, start_time="2026-01-01T00:00:00Z")


def test_live_logs_blank_since_treated_as_no_cursor():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    fake = {"ok": True, "logs": [], "error": None}
    with patch("agro_mirai.api.routes.admin.fetch_recent_logs", return_value=fake) as mock_fetch:
        resp = client.get("/v2/admin/logs?since=   ")
    assert resp.status_code == 200
    mock_fetch.assert_called_once_with(limit=200, start_time=None)


# ── /feedback ─────────────────────────────────────────────────────────────────

def test_feedback_summary_requires_admin():
    app, client = _app_and_client()
    _farmer_session(client, "+919000000108")
    resp = client.get("/v2/admin/feedback")
    assert resp.status_code == 403


def test_feedback_summary_empty_system_returns_zeroed_report():
    app, client = _app_and_client()
    store = app.extensions["data_store"]
    _admin_session(client, store)
    resp = client.get("/v2/admin/feedback")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["total_entries"] == 0


def test_render_credentials_do_not_hardcode_personal_service_id(monkeypatch):
    from agro_mirai.api.render_logs import _get_render_credentials

    monkeypatch.delenv("RENDER_SERVICE_ID", raising=False)
    monkeypatch.setenv("RENDER_API_KEY", "k")
    monkeypatch.setenv("RENDER_OWNER_ID", "o")
    _, service_id, _ = _get_render_credentials()
    assert service_id == ""
