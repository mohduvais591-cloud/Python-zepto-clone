"""Product metadata and catalog helpers for the Zepto-Clone storefront.

Keeps the core ``products`` list in ``backend/app.py`` untouched while
enriching each item with UI, category, and AI-searchable attributes.
"""

from typing import Any

PRODUCT_META: dict[int, dict[str, Any]] = {
    1: {
        "category": "Dairy & Breakfast",
        "unit": "1 L",
        "mrp": 72,
        "emoji": "🥛",
        "accent": "#E3F2FD",
        "description": "Fresh pasteurized toned milk for daily tea, coffee, cereal, and cooking.",
        "tags": "dairy milk breakfast calcium tea coffee morning drink healthy amul",
    },
    2: {
        "category": "Dairy & Breakfast",
        "unit": "100 g",
        "mrp": 62,
        "emoji": "🧈",
        "accent": "#FFF8E1",
        "description": "Creamy salted pasteurized butter ideal for toast, parathas, and baking.",
        "tags": "dairy butter breakfast bread toast sandwich paratha amul spread",
    },
    3: {
        "category": "Dairy & Breakfast",
        "unit": "400 g",
        "mrp": 50,
        "emoji": "🍞",
        "accent": "#EFEBE9",
        "description": "Soft whole-wheat brown bread loaves rich in dietary fiber for quick breakfasts.",
        "tags": "bakery bread brown whole wheat breakfast toast sandwich healthy",
    },
    4: {
        "category": "Fruits & Vegetables",
        "unit": "6 pcs",
        "mrp": 60,
        "emoji": "🍌",
        "accent": "#FFFDE7",
        "description": "Naturally ripened sweet yellow bananas packed with potassium and energy.",
        "tags": "fruit banana fresh healthy energy smoothie breakfast potassium",
    },
    5: {
        "category": "Fruits & Vegetables",
        "unit": "4 pcs (500 g)",
        "mrp": 140,
        "emoji": "🍎",
        "accent": "#FFEBEE",
        "description": "Crisp, juicy red apples sourced fresh for snacking and salads.",
        "tags": "fruit apple fresh crispy healthy snack salad sweet",
    },
    6: {
        "category": "Staples & Cooking",
        "unit": "1 kg",
        "mrp": 30,
        "emoji": "🧂",
        "accent": "#F3E5F5",
        "description": "Vacuum-evaporated iodized salt for everyday Indian cooking and seasoning.",
        "tags": "staples cooking salt tata iodized kitchen essentials",
    },
    7: {
        "category": "Snacks & Instant",
        "unit": "70 g",
        "mrp": 15,
        "emoji": "🍜",
        "accent": "#FFF3E0",
        "description": "Classic 2-minute masala instant noodles — quick comfort food any time.",
        "tags": "snacks noodles maggi instant quick evening midnight meal masala",
    },
    8: {
        "category": "Snacks & Instant",
        "unit": "750 ml",
        "mrp": 45,
        "emoji": "🥤",
        "accent": "#FCE4EC",
        "description": "Chilled sparkling cola beverage for parties, meals, and movie nights.",
        "tags": "beverage drink cola soda cold party movie night refreshment",
    },
    9: {
        "category": "Snacks & Instant",
        "unit": "50 g",
        "mrp": 20,
        "emoji": "🥔",
        "accent": "#FFF9C4",
        "description": "Crispy classic salted potato chips for tea-time and movie snacking.",
        "tags": "snacks chips lays crispy party movie night crunch evening",
    },
    10: {
        "category": "Staples & Cooking",
        "unit": "5 kg",
        "mrp": 275,
        "emoji": "🌾",
        "accent": "#FBE9E7",
        "description": "100% whole wheat chakki atta for soft, fluffy rotis and parathas.",
        "tags": "staples atta wheat flour roti chapati paratha cooking essentials aashirvaad",
    },
}

CATEGORIES: list[str] = [
    "All",
    "Dairy & Breakfast",
    "Fruits & Vegetables",
    "Snacks & Instant",
    "Staples & Cooking",
]


def enrich_product(product: dict[str, Any]) -> dict[str, Any]:
    """Return a new dict combining base product fields with storefront metadata."""
    meta = PRODUCT_META.get(product["id"], {})
    mrp = meta.get("mrp", product["price"])
    discount_pct = max(0, round((mrp - product["price"]) / mrp * 100)) if mrp > 0 else 0
    return {
        **product,
        "category": meta.get("category", "General"),
        "unit": meta.get("unit", "1 unit"),
        "mrp": mrp,
        "discount_pct": discount_pct,
        "emoji": meta.get("emoji", "🛒"),
        "accent": meta.get("accent", "#F5F5F5"),
        "description": meta.get("description", product["name"]),
        "tags": meta.get("tags", product["name"].lower()),
    }


def enrich_catalog(products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enrich every product in the catalog without mutating the input list."""
    return [enrich_product(p) for p in products]
