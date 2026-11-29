"""Storefront, Cart, Checkout, and AI API routes for Zepto-Clone."""

import os
import uuid
from typing import Any

from flask import (
    Blueprint,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from backend.ai_engine import ZeptoAIEngine
from backend.catalog import CATEGORIES, enrich_catalog, enrich_product

COUPONS: dict[str, dict[str, Any]] = {
    "ZEPTO10": {"type": "percent", "value": 10, "min_order": 50, "label": "10% off"},
    "AI50": {"type": "flat", "value": 25, "min_order": 100, "label": "₹25 off on ₹100+"},
}

LOCATIONS: list[str] = [
    "Koramangala, Bengaluru",
    "Indiranagar, Bengaluru",
    "Bandra West, Mumbai",
    "Connaught Place, New Delhi",
    "Hitech City, Hyderabad",
]


def create_web_blueprint(base_products: list[dict[str, Any]]) -> Blueprint:
    """Create the Blueprint wired to the base products list."""
    bp = Blueprint("web", __name__)
    ai = ZeptoAIEngine(base_products)
    catalog_by_id = {p["id"]: p for p in enrich_catalog(base_products)}

    def _get_cart() -> dict[str, int]:
        cart = session.get("cart", {})
        return {str(k): int(v) for k, v in cart.items() if int(v) > 0}

    def _save_cart(cart: dict[str, int]) -> None:
        session["cart"] = {str(k): int(v) for k, v in cart.items() if int(v) > 0}
        session.modified = True

    def _cart_summary() -> dict[str, Any]:
        cart = _get_cart()
        items: list[dict[str, Any]] = []
        subtotal = 0
        total_qty = 0
        cart_ids: list[int] = []

        for pid_str, qty in cart.items():
            pid = int(pid_str)
            product = catalog_by_id.get(pid)
            if not product:
                continue
            line_total = product["price"] * qty
            subtotal += line_total
            total_qty += qty
            cart_ids.append(pid)
            items.append({**product, "qty": qty, "line_total": line_total})

        delivery_fee = 0 if (subtotal == 0 or subtotal >= 149) else 15
        handling_fee = 0 if subtotal == 0 else 4

        coupon_code = session.get("coupon", "")
        discount = 0
        coupon_info = COUPONS.get(coupon_code)
        if coupon_info and subtotal >= coupon_info["min_order"]:
            if coupon_info["type"] == "percent":
                discount = round(subtotal * coupon_info["value"] / 100)
            else:
                discount = coupon_info["value"]
        else:
            coupon_code = ""

        grand_total = max(0, subtotal + delivery_fee + handling_fee - discount)
        eta = ai.predict_delivery_eta(item_count=max(1, total_qty))
        return {
            "items": items,
            "cart_map": {int(k): v for k, v in cart.items()},
            "total_qty": total_qty,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "handling_fee": handling_fee,
            "discount": discount,
            "coupon_code": coupon_code,
            "grand_total": grand_total,
            "cart_ids": cart_ids,
            "eta_minutes": eta,
            "free_delivery_remaining": max(0, 149 - subtotal) if subtotal > 0 else 149,
        }

    @bp.app_context_processor
    def inject_globals() -> dict[str, Any]:
        summary = _cart_summary()
        return {
            "cart_summary": summary,
            "locations": LOCATIONS,
            "current_location": session.get("location", LOCATIONS[0]),
            "categories": CATEGORIES,
        }

    @bp.route("/")
    def home():
        query = request.args.get("q", "").strip()
        category = request.args.get("category", "All").strip() or "All"
        summary = _cart_summary()

        if query:
            displayed = ai.search_products(query)
        else:
            displayed = enrich_catalog(base_products)

        if category != "All":
            displayed = [p for p in displayed if p["category"] == category]

        recommendations = ai.recommend_products(cart_ids=summary["cart_ids"], limit=4)
        return render_template(
            "index.html",
            products=displayed,
            query=query,
            active_category=category,
            recommendations=recommendations,
        )

    @bp.route("/location", methods=["POST"])
    def set_location():
        loc = request.form.get("location", LOCATIONS[0])
        if loc in LOCATIONS:
            session["location"] = loc
        return redirect(request.referrer or url_for("web.home"))

    @bp.route("/product/<int:product_id>")
    def product_detail(product_id: int):
        product = catalog_by_id.get(product_id)
        if not product:
            return render_template("404.html", message="Product not found"), 404
        summary = _cart_summary()
        recommendations = ai.recommend_products(
            cart_ids=summary["cart_ids"], product_id=product_id, limit=4
        )
        return render_template(
            "product_detail.html",
            product=product,
            recommendations=recommendations,
        )

    @bp.route("/ai-assistant", methods=["GET", "POST"])
    def ai_assistant():
        prompt = ""
        budget = None
        bundle = None

        if request.method == "POST":
            prompt = request.form.get("prompt", "").strip()
            raw_budget = request.form.get("budget", "").strip()
            if raw_budget.isdigit() and int(raw_budget) > 0:
                budget = int(raw_budget)
            if prompt:
                bundle = ai.build_ai_basket(prompt, budget=budget)
            else:
                flash("Please enter what you need (e.g. 'quick breakfast' or 'movie night').", "warning")

        return render_template(
            "ai_assistant.html",
            prompt=prompt,
            budget=budget,
            bundle=bundle,
        )

    @bp.route("/cart")
    def cart_page():
        summary = _cart_summary()
        recommendations = ai.recommend_products(cart_ids=summary["cart_ids"], limit=4)
        return render_template(
            "cart.html",
            recommendations=recommendations,
            coupons=COUPONS,
        )

    @bp.route("/cart/add", methods=["POST"])
    def cart_add():
        pid = request.form.get("product_id", "")
        if pid.isdigit() and int(pid) in catalog_by_id:
            cart = _get_cart()
            cart[pid] = cart.get(pid, 0) + 1
            _save_cart(cart)
        return redirect(request.referrer or url_for("web.home"))

    @bp.route("/cart/update", methods=["POST"])
    def cart_update():
        pid = request.form.get("product_id", "")
        action = request.form.get("action", "")
        if pid.isdigit() and int(pid) in catalog_by_id:
            cart = _get_cart()
            qty = cart.get(pid, 0)
            if action == "inc":
                cart[pid] = qty + 1
            elif action == "dec":
                if qty <= 1:
                    cart.pop(pid, None)
                else:
                    cart[pid] = qty - 1
            elif action == "remove":
                cart.pop(pid, None)
            _save_cart(cart)
        return redirect(request.referrer or url_for("web.cart_page"))

    @bp.route("/cart/add-bundle", methods=["POST"])
    def cart_add_bundle():
        pids = request.form.getlist("product_ids")
        cart = _get_cart()
        added = 0
        for pid in pids:
            if pid.isdigit() and int(pid) in catalog_by_id:
                cart[pid] = cart.get(pid, 0) + 1
                added += 1
        _save_cart(cart)
        if added:
            flash(f"Added {added} AI-picked items to your cart!", "success")
        return redirect(url_for("web.cart_page"))

    @bp.route("/cart/coupon", methods=["POST"])
    def cart_coupon():
        code = request.form.get("coupon_code", "").strip().upper()
        summary = _cart_summary()
        if not code:
            session.pop("coupon", None)
            flash("Coupon removed.", "info")
        elif code not in COUPONS:
            flash("Invalid coupon code. Try ZEPTO10 or AI50.", "warning")
        elif summary["subtotal"] < COUPONS[code]["min_order"]:
            flash(
                f"Coupon {code} requires a minimum order of ₹{COUPONS[code]['min_order']}.",
                "warning",
            )
        else:
            session["coupon"] = code
            flash(f"Coupon {code} applied ({COUPONS[code]['label']})!", "success")
        return redirect(url_for("web.cart_page"))

    @bp.route("/cart/clear", methods=["POST"])
    def cart_clear():
        session.pop("cart", None)
        session.pop("coupon", None)
        return redirect(url_for("web.cart_page"))

    @bp.route("/checkout", methods=["POST"])
    def checkout():
        summary = _cart_summary()
        if not summary["items"]:
            flash("Your cart is empty.", "warning")
            return redirect(url_for("web.home"))

        customer_name = request.form.get("customer_name", "").strip() or "Guest User"
        address = request.form.get("address", "").strip() or session.get("location", LOCATIONS[0])
        payment_method = request.form.get("payment_method", "UPI")

        order = {
            "order_id": f"ZPT-{uuid.uuid4().hex[:6].upper()}",
            "customer_name": customer_name,
            "address": address,
            "payment_method": payment_method,
            "items": summary["items"],
            "subtotal": summary["subtotal"],
            "delivery_fee": summary["delivery_fee"],
            "handling_fee": summary["handling_fee"],
            "discount": summary["discount"],
            "grand_total": summary["grand_total"],
            "eta_minutes": summary["eta_minutes"],
        }
        session["last_order"] = order
        session.pop("cart", None)
        session.pop("coupon", None)
        session.modified = True
        return redirect(url_for("web.order_confirmation"))

    @bp.route("/order-confirmation")
    def order_confirmation():
        order = session.get("last_order")
        if not order:
            return redirect(url_for("web.home"))
        return render_template("order_confirmation.html", order=order)

    # --- JSON API endpoints ---

    @bp.route("/api/search")
    def api_search():
        query = request.args.get("q", "").strip()
        results = ai.search_products(query)
        return jsonify({"query": query, "count": len(results), "results": results})

    @bp.route("/api/recommendations")
    def api_recommendations():
        pid_raw = request.args.get("product_id", "")
        pid = int(pid_raw) if pid_raw.isdigit() else None
        summary = _cart_summary()
        recs = ai.recommend_products(cart_ids=summary["cart_ids"], product_id=pid, limit=4)
        return jsonify({"recommendations": recs})

    @bp.route("/api/ai-basket", methods=["POST"])
    def api_ai_basket():
        payload = request.get_json(silent=True) or {}
        prompt = str(payload.get("prompt", "")).strip()
        budget = payload.get("budget")
        if budget is not None:
            try:
                budget = int(budget)
            except (TypeError, ValueError):
                return jsonify({"error": "Invalid budget"}), 400
        if not prompt:
            return jsonify({"error": "Prompt is required"}), 400
        return jsonify(ai.build_ai_basket(prompt, budget=budget))

    @bp.route("/api/cart")
    def api_cart():
        return jsonify(_cart_summary())

    return bp
