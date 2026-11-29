"""Automated test suite for Zepto-Clone backend, bug fixes, AI engine, and web UI."""

import pytest

from backend.app import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_existing_products_endpoint(client):
    resp = client.get("/products")
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, list)
    assert len(data) == 10
    assert data[0] == {"id": 1, "name": "Amul Milk", "price": 68}


def test_existing_single_product_valid(client):
    resp = client.get("/products/7")
    assert resp.status_code == 200
    assert resp.get_json() == {"id": 7, "name": "Maggi Noodles", "price": 14}


def test_existing_single_product_not_found_bug_fixed(client):
    resp = client.get("/products/999")
    assert resp.status_code == 404
    assert resp.get_json()["error"] == "Product not found"


def test_existing_single_product_invalid_id_bug_fixed(client):
    resp = client.get("/products/abc")
    assert resp.status_code == 400
    assert resp.get_json()["error"] == "Invalid product id"


def test_home_and_category_filter(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Amul Milk" in resp.data

    resp_cat = client.get("/?category=Fruits+%26+Vegetables")
    assert resp_cat.status_code == 200
    assert b"Fruits &amp; Vegetables (2)" in resp_cat.data
    assert b"Banana" in resp_cat.data
    assert b"Apple" in resp_cat.data


def test_product_detail_page(client):
    resp = client.get("/product/3")
    assert resp.status_code == 200
    assert b"Brown Bread" in resp.data
    assert b"Frequently Bought Together" in resp.data

    resp_404 = client.get("/product/999")
    assert resp_404.status_code == 404


def test_ai_search_semantic_and_typo(client):
    resp = client.get("/api/search?q=noodls")
    assert resp.status_code == 200
    results = resp.get_json()["results"]
    assert len(results) >= 1
    assert results[0]["name"] == "Maggi Noodles"


def test_ai_basket_with_budget(client):
    resp = client.post(
        "/api/ai-basket",
        json={"prompt": "movie night snacks", "budget": 65},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["total"] <= 65
    assert len(data["items"]) >= 1
    assert 6 <= data["eta_minutes"] <= 20


def test_cart_coupon_and_checkout_flow(client):
    # Add Amul Milk (68) x2 = 136
    client.post("/cart/add", data={"product_id": "1"})
    client.post("/cart/add", data={"product_id": "1"})

    cart_resp = client.get("/api/cart")
    cart = cart_resp.get_json()
    assert cart["total_qty"] == 2
    assert cart["subtotal"] == 136

    # Apply AI50 coupon (₹25 off on ₹100+)
    client.post("/cart/coupon", data={"coupon_code": "AI50"})
    cart_after_coupon = client.get("/api/cart").get_json()
    assert cart_after_coupon["discount"] == 25

    # Render cart page with items
    cart_page = client.get("/cart")
    assert cart_page.status_code == 200
    assert b"Amul Milk" in cart_page.data
    assert b"Bill Summary" in cart_page.data

    # Render AI assistant page with prompt
    ai_page = client.post("/ai-assistant", data={"prompt": "quick breakfast", "budget": "200"})
    assert ai_page.status_code == 200
    assert b"Curated Basket" in ai_page.data

    # Checkout
    checkout_resp = client.post(
        "/checkout",
        data={
            "customer_name": "Uvais",
            "address": "Koramangala, Bengaluru",
            "payment_method": "UPI",
        },
        follow_redirects=True,
    )
    assert checkout_resp.status_code == 200
    assert b"Order Confirmed!" in checkout_resp.data
    assert b"Uvais" in checkout_resp.data

    # Cart should be empty after checkout
    assert client.get("/api/cart").get_json()["total_qty"] == 0
