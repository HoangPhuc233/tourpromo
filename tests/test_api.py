from datetime import date, timedelta

from tests.conftest import ADMIN, INTERNAL

TODAY = date.today()


def make_campaign(client, **kw) -> dict:
    body = {
        "name": "Hè rực rỡ",
        "kind": "voucher",
        "discount_type": "percent",
        "discount_value": 10,
        "starts_on": (TODAY - timedelta(days=1)).isoformat(),
        "ends_on": (TODAY + timedelta(days=30)).isoformat(),
    }
    body.update(kw)
    r = client.post("/admin/campaigns", json=body, headers=ADMIN)
    assert r.status_code == 201, r.text
    return r.json()


def quote_body(code="SALE10", user_id=1, travelers=2, subtotal=4_000_000, days=40) -> dict:
    return {
        "user_id": user_id,
        "tour_id": 1,
        "departure_id": 1,
        "travelers": travelers,
        "subtotal_vnd": subtotal,
        "promo_code": code,
        "departure_date": (TODAY + timedelta(days=days)).isoformat(),
    }


def redeem_body(key="booking-TH000001", booking_id=1, **kw) -> dict:
    b = quote_body(**kw)
    b.pop("departure_id")
    return {**b, "booking_id": booking_id, "idempotency_key": key}


def setup_voucher(client, **voucher) -> dict:
    c = make_campaign(client)
    r = client.post(
        f"/admin/campaigns/{c['id']}/vouchers", json={"code": "sale10", **voucher}, headers=ADMIN
    )
    assert r.status_code == 201
    return c


def test_keys_required(client):
    assert client.post("/internal/quote", json=quote_body()).status_code == 401
    assert client.get("/admin/campaigns").status_code == 401
    assert client.get("/admin/campaigns", headers={"X-Admin-Key": "sai"}).status_code == 401


def test_quote_with_voucher(client):
    setup_voucher(client)
    r = client.post("/internal/quote", json=quote_body(), headers=INTERNAL)
    assert r.json() == {
        "valid": True,
        "discount_vnd": 400_000,
        "reason": None,
        "campaign_name": "Hè rực rỡ",
    }


def test_quote_code_is_case_insensitive(client):
    setup_voucher(client)
    r = client.post("/internal/quote", json=quote_body(code="Sale10"), headers=INTERNAL)
    assert r.json()["valid"]


def test_redeem_updates_budget_and_usage_and_is_idempotent(client):
    c = setup_voucher(client, max_uses=10)
    first = client.post("/internal/redeem", json=redeem_body(), headers=INTERNAL)
    second = client.post("/internal/redeem", json=redeem_body(), headers=INTERNAL)
    assert first.status_code == 200
    assert first.json() == second.json()
    campaigns = client.get("/admin/campaigns", headers=ADMIN).json()
    assert campaigns[0]["spent_vnd"] == 400_000
    vouchers = client.get(f"/admin/campaigns/{c['id']}/vouchers", headers=ADMIN).json()
    assert vouchers[0]["used_count"] == 1


def test_per_user_limit_enforced_on_redeem(client):
    setup_voucher(client)
    client.post("/internal/redeem", json=redeem_body("booking-A0000001"), headers=INTERNAL)
    r = client.post(
        "/internal/redeem", json=redeem_body("booking-A0000002", booking_id=2), headers=INTERNAL
    )
    assert r.status_code == 409
    assert r.json()["detail"] == "Bạn đã dùng hết lượt của mã này"


def test_release_returns_budget_and_usage(client):
    c = setup_voucher(client)
    rid = client.post("/internal/redeem", json=redeem_body(), headers=INTERNAL).json()[
        "redemption_id"
    ]
    assert client.post(f"/internal/redemptions/{rid}/release", headers=INTERNAL).status_code == 204
    assert client.post(f"/internal/redemptions/{rid}/release", headers=INTERNAL).status_code == 204
    assert client.get("/admin/campaigns", headers=ADMIN).json()[0]["spent_vnd"] == 0
    vouchers = client.get(f"/admin/campaigns/{c['id']}/vouchers", headers=ADMIN).json()
    assert vouchers[0]["used_count"] == 0
    # trả mã xong thì người đó dùng lại được
    again = client.post("/internal/redeem", json=redeem_body("booking-B0000001"), headers=INTERNAL)
    assert again.status_code == 200


def test_budget_cap_across_bookings(client):
    c = make_campaign(client, budget_vnd=500_000)
    client.post(
        f"/admin/campaigns/{c['id']}/vouchers",
        json={"code": "SALE10", "per_user_limit": 5},
        headers=ADMIN,
    )
    r1 = client.post("/internal/redeem", json=redeem_body("k-00000001"), headers=INTERNAL).json()
    r2 = client.post(
        "/internal/redeem", json=redeem_body("k-00000002", booking_id=2), headers=INTERNAL
    ).json()
    assert r1["discount_vnd"] == 400_000
    assert r2["discount_vnd"] == 100_000  # chỉ còn 100k ngân sách
    r3 = client.post(
        "/internal/redeem", json=redeem_body("k-00000003", booking_id=3), headers=INTERNAL
    )
    assert r3.status_code == 409


def test_auto_campaign_without_code(client):
    make_campaign(
        client,
        name="Đặt sớm",
        kind="early_bird",
        min_days_before=30,
        discount_type="fixed",
        discount_value=300_000,
    )
    ok = client.post("/internal/quote", json=quote_body(code=None, days=40), headers=INTERNAL)
    late = client.post("/internal/quote", json=quote_body(code=None, days=10), headers=INTERNAL)
    assert ok.json()["discount_vnd"] == 300_000
    assert late.json()["valid"] is False


def test_admin_validation(client):
    r = client.post(
        "/admin/campaigns",
        headers=ADMIN,
        json={
            "name": "x",
            "kind": "group",
            "discount_type": "percent",
            "discount_value": 150,
            "starts_on": TODAY.isoformat(),
            "ends_on": TODAY.isoformat(),
        },
    )
    assert r.status_code == 422
    c = make_campaign(client, kind="group")
    r = client.post(f"/admin/campaigns/{c['id']}/vouchers", json={"code": "X123"}, headers=ADMIN)
    assert r.status_code == 409


def test_pause_campaign_and_audit_log(client):
    c = setup_voucher(client)
    client.patch(f"/admin/campaigns/{c['id']}", json={"is_active": False}, headers=ADMIN)
    r = client.post("/internal/quote", json=quote_body(), headers=INTERNAL)
    assert r.json()["valid"] is False
    log = client.get("/admin/audit", headers=ADMIN).json()
    assert [e["action"] for e in log] == ["update", "create", "create"]
    assert log[0]["actor"] == "lan.marketing"
    assert log[0]["data"]["after"] == {"is_active": "False"}


def test_preview_for_staff(client):
    setup_voucher(client)
    r = client.post("/admin/preview", json=quote_body(subtotal=10_000_000), headers=ADMIN)
    assert r.json()["discount_vnd"] == 1_000_000


def test_actor_name_with_vietnamese_accents(client):
    from urllib.parse import quote

    headers = {**ADMIN, "X-Actor": quote("Lan – Marketing")}
    client.post(
        "/admin/campaigns",
        headers=headers,
        json={
            "name": "x",
            "kind": "group",
            "discount_type": "fixed",
            "discount_value": 1000,
            "starts_on": TODAY.isoformat(),
            "ends_on": TODAY.isoformat(),
        },
    )
    assert client.get("/admin/audit", headers=ADMIN).json()[0]["actor"] == "Lan – Marketing"
