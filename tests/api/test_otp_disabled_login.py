"""OTP_VERIFICATION_REQUIRED=0 (the new default): /v2/auth/request-otp
alone finds-or-creates the farmer and logs them in, no code issued or
checked, no second call to /verify-otp needed. See
_request_otp_disabled() in agro_mirai/api/routes/auth_v2.py.

The legacy always-OTP path still has its own full coverage in
test_v2_auth_integration.py (set OTP_VERIFICATION_REQUIRED=True there);
this file is the disabled path's equivalent.
"""
from __future__ import annotations

from agro_mirai.api.app import create_app
from agro_mirai.auth.otp import otp_store
from agro_mirai.persistence.sqlite_store import SQLiteDataStore


def _app():
    store = SQLiteDataStore(":memory:")
    return create_app({"TESTING": True, "DATA_STORE": store, "API_KEY": "x", "FARMER_ID": "y"})


def _request_otp(client, phone, name="Farmer", preferred_language="en"):
    return client.post(
        "/v2/auth/request-otp",
        json={"phone": phone, "name": name, "preferred_language": preferred_language},
    )


def test_disabled_by_default():
    app = _app()
    assert app.config["OTP_VERIFICATION_REQUIRED"] is False


def test_new_phone_is_created_and_logged_in_by_request_otp_alone():
    app = _app()
    store = app.extensions["data_store"]
    client = app.test_client()

    resp = _request_otp(client, "+919555500001", name="Nina")
    assert resp.status_code == 200
    body = resp.get_json()

    assert body["otp_sent"] is False
    assert body["is_new_farmer"] is True
    assert body["name"] == "Nina"
    assert body["phone"] == "+919555500001"
    assert isinstance(body["session_token"], str) and body["session_token"]
    assert "password_hash" not in body

    created = store.get_farmer_by_phone("+919555500001")
    assert created is not None
    assert created.role == "farmer"


def test_request_otp_issues_no_pending_code_when_disabled():
    """The otp_store (and the admin OTP-lookup backup path reading
    Render's logs) stay untouched -- infrastructure kept, not removed,
    just unused while disabled."""
    client = _app().test_client()
    _request_otp(client, "+919555500002", name="Omar")
    assert "+919555500002" not in otp_store._pending


def test_request_otp_logs_an_existing_farmer_in_directly():
    app = _app()
    client = app.test_client()

    first = _request_otp(client, "+919555500003", name="Priya")
    assert first.get_json()["is_new_farmer"] is True
    client.post("/v2/auth/logout")

    second = _request_otp(client, "+919555500003")
    assert second.status_code == 200
    body = second.get_json()
    assert body["is_new_farmer"] is False
    assert body["name"] == "Priya"
    assert isinstance(body["session_token"], str) and body["session_token"]


def test_session_from_request_otp_grants_real_access():
    app = _app()
    client = app.test_client()
    _request_otp(client, "+919555500004", name="Quinn")

    me = client.get("/v2/farmers/me")
    assert me.status_code == 200
    assert me.get_json()["name"] == "Quinn"


def test_session_token_from_request_otp_works_as_a_bearer_token():
    app = _app()
    client = app.test_client()
    resp = _request_otp(client, "+919555500005", name="Rae")
    token = resp.get_json()["session_token"]

    fresh = app.test_client()
    me = fresh.get("/v2/farmers/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.get_json()["name"] == "Rae"


def test_new_phone_still_requires_a_name():
    client = _app().test_client()
    resp = client.post("/v2/auth/request-otp", json={"phone": "+919555500006", "name": ""})
    assert resp.status_code == 400


def test_rejects_invalid_phone():
    client = _app().test_client()
    resp = _request_otp(client, "abc", name="Farmer")
    assert resp.status_code == 400


def test_rejects_unsupported_language_for_new_phone():
    client = _app().test_client()
    resp = client.post(
        "/v2/auth/request-otp",
        json={"phone": "+919555500007", "name": "Sam", "preferred_language": "ta"},
    )
    assert resp.status_code == 400


def test_phone_normalization_still_applies():
    app = _app()
    store = app.extensions["data_store"]
    client = app.test_client()

    resp = _request_otp(client, "9555500008", name="Tess")
    assert resp.status_code == 200
    assert resp.get_json()["phone"] == "+919555500008"
    assert store.get_farmer_by_phone("+919555500008") is not None


def test_repeated_calls_for_the_same_new_phone_create_only_one_farmer():
    """No OTP step means no "unverified request" concept any more --
    calling request-otp itself is now the create/login action, so this
    documents that each call is its own login rather than a dry run."""
    app = _app()
    store = app.extensions["data_store"]
    client = app.test_client()

    _request_otp(client, "+919555500009", name="Uma")
    _request_otp(client, "+919555500009", name="Uma")
    farmers = [f for f in store.list_all_farmers() if f.phone == "+919555500009"]
    assert len(farmers) == 1


def test_verify_otp_endpoint_is_not_removed_and_still_401s_an_unknown_code():
    """Disabling OTP means the infra stays intact, unreachable via the
    normal signup flow but not deleted."""
    client = _app().test_client()
    resp = client.post("/v2/auth/verify-otp", json={"phone": "+919555500010", "otp": "123456"})
    assert resp.status_code == 401
