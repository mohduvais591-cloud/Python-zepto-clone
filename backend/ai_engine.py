"""Python AI/ML engine for Zepto-Clone using scikit-learn and NumPy.

Provides:
- TF-IDF + character n-gram semantic & typo-tolerant product search
- Hybrid co-purchase + content-based product recommendations
- Natural-language AI Basket Builder with optional budget constraint
- LinearRegression-based 10-minute delivery ETA predictor
"""

import re
from typing import Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression
from sklearn.metrics.pairwise import cosine_similarity

from backend.catalog import enrich_catalog

# Co-purchase affinity pairs (product_id -> related product_ids with weights)
CO_PURCHASE_PAIRS: dict[int, dict[int, float]] = {
    1: {3: 0.95, 2: 0.85, 4: 0.65, 7: 0.45},  # Amul Milk -> Bread, Butter, Banana
    2: {3: 0.98, 1: 0.85, 7: 0.55},           # Amul Butter -> Brown Bread, Milk, Maggi
    3: {2: 0.98, 1: 0.92, 4: 0.60},           # Brown Bread -> Butter, Milk, Banana
    4: {1: 0.75, 5: 0.88, 3: 0.55},           # Banana -> Apple, Milk, Bread
    5: {4: 0.88, 1: 0.60, 8: 0.40},           # Apple -> Banana, Milk
    6: {10: 0.92, 2: 0.50, 7: 0.45},          # Tata Salt -> Aashirvaad Atta
    7: {8: 0.85, 9: 0.82, 2: 0.50},           # Maggi -> Coca Cola, Lays
    8: {9: 0.95, 7: 0.85, 5: 0.35},           # Coca Cola -> Lays Chips, Maggi
    9: {8: 0.95, 7: 0.82},                    # Lays Chips -> Coca Cola, Maggi
    10: {6: 0.92, 2: 0.75, 1: 0.50},          # Aashirvaad Atta -> Tata Salt, Butter
}


class ZeptoAIEngine:
    """In-memory ML engine trained on the enriched product catalog."""

    def __init__(self, base_products: list[dict[str, Any]]) -> None:
        self.catalog = enrich_catalog(base_products)
        self.id_to_idx = {p["id"]: idx for idx, p in enumerate(self.catalog)}

        corpus = [
            f"{p['name']} {p['category']} {p['description']} {p['tags']}"
            for p in self.catalog
        ]
        self.word_vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        self.char_vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))

        self.word_matrix = self.word_vectorizer.fit_transform(corpus)
        self.char_matrix = self.char_vectorizer.fit_transform(corpus)

        # Content similarity matrix (N x N)
        self.content_sim = cosine_similarity(self.word_matrix)

        # Co-purchase matrix (N x N)
        n = len(self.catalog)
        self.copurchase_matrix = np.zeros((n, n), dtype=float)
        for src_id, targets in CO_PURCHASE_PAIRS.items():
            if src_id not in self.id_to_idx:
                continue
            i = self.id_to_idx[src_id]
            for dst_id, weight in targets.items():
                if dst_id in self.id_to_idx:
                    j = self.id_to_idx[dst_id]
                    self.copurchase_matrix[i, j] = weight

        # Train a lightweight LinearRegression model for delivery ETA (minutes)
        # Features: [distance_km, item_count, is_peak_hour]
        X_train = np.array([
            [0.5, 1, 0], [0.8, 3, 0], [1.2, 5, 0], [1.8, 2, 0], [2.5, 6, 0],
            [0.5, 2, 1], [1.0, 4, 1], [1.5, 6, 1], [2.0, 3, 1], [2.5, 8, 1],
        ])
        y_train = np.array([7, 8, 10, 10, 13, 9, 11, 13, 13, 16], dtype=float)
        self.eta_model = LinearRegression().fit(X_train, y_train)

    def search_products(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        """Rank products for a natural-language or typo-containing query."""
        cleaned = (query or "").strip()
        if not cleaned:
            return [dict(p, score=1.0) for p in self.catalog[:limit]]

        q_word = self.word_vectorizer.transform([cleaned])
        q_char = self.char_vectorizer.transform([cleaned])

        word_scores = cosine_similarity(q_word, self.word_matrix).ravel()
        char_scores = cosine_similarity(q_char, self.char_matrix).ravel()
        combined = 0.65 * word_scores + 0.35 * char_scores

        ranked_indices = np.argsort(combined)[::-1]
        results: list[dict[str, Any]] = []
        for idx in ranked_indices:
            score = float(combined[idx])
            if score < 0.05:
                continue
            item = dict(self.catalog[idx])
            item["score"] = round(score, 3)
            results.append(item)
            if len(results) >= limit:
                break
        return results

    def recommend_products(
        self,
        cart_ids: list[int] | None = None,
        product_id: int | None = None,
        limit: int = 4,
    ) -> list[dict[str, Any]]:
        """Recommend complementary products using hybrid co-purchase + TF-IDF similarity."""
        seed_ids: list[int] = []
        if product_id is not None and product_id in self.id_to_idx:
            seed_ids.append(product_id)
        for cid in cart_ids or []:
            if cid in self.id_to_idx and cid not in seed_ids:
                seed_ids.append(cid)

        exclude = set(seed_ids)
        if not seed_ids:
            # Cold-start popular essentials
            popular_ids = [1, 3, 7, 4]
            recs = []
            for pid in popular_ids[:limit]:
                if pid in self.id_to_idx:
                    item = dict(self.catalog[self.id_to_idx[pid]])
                    item["reason"] = "Trending in 10-min delivery"
                    recs.append(item)
            return recs

        scores = np.zeros(len(self.catalog), dtype=float)
        best_seed_for_idx: dict[int, tuple[int, float]] = {}

        for sid in seed_ids:
            s_idx = self.id_to_idx[sid]
            pair_scores = 0.75 * self.copurchase_matrix[s_idx] + 0.25 * self.content_sim[s_idx]
            scores += pair_scores
            for j, val in enumerate(pair_scores):
                if j not in best_seed_for_idx or val > best_seed_for_idx[j][1]:
                    best_seed_for_idx[j] = (sid, float(val))

        ranked = np.argsort(scores)[::-1]
        recommendations: list[dict[str, Any]] = []
        for idx in ranked:
            product = self.catalog[idx]
            if product["id"] in exclude:
                continue
            if scores[idx] <= 0:
                continue
            seed_id = best_seed_for_idx[idx][0]
            seed_name = self.catalog[self.id_to_idx[seed_id]]["name"]
            item = dict(product)
            item["ai_score"] = round(float(scores[idx]), 3)
            item["reason"] = f"Pairs well with {seed_name}"
            recommendations.append(item)
            if len(recommendations) >= limit:
                break
        return recommendations

    def build_ai_basket(
        self, prompt: str, budget: int | None = None
    ) -> dict[str, Any]:
        """Assemble a curated basket from a natural-language prompt and optional budget."""
        cleaned = (prompt or "").strip()
        if budget is None:
            match = re.search(r"(?:under|below|max|budget|rs\.?|₹)\s*(\d+)", cleaned, re.I)
            if match:
                budget = int(match.group(1))

        candidates = self.search_products(cleaned, limit=len(self.catalog))
        if not candidates:
            candidates = [dict(p, score=0.5) for p in self.catalog[:4]]

        selected: list[dict[str, Any]] = []
        total = 0
        for item in candidates:
            if item["score"] < 0.08 and len(selected) >= 2:
                continue
            if budget is not None and total + item["price"] > budget:
                continue
            selected.append(item)
            total += item["price"]
            if len(selected) >= 4:
                break

        # Ensure at least 1 affordable item if budget was tight
        if not selected and budget is not None:
            affordable = sorted(
                [p for p in self.catalog if p["price"] <= budget],
                key=lambda x: x["price"],
            )
            if affordable:
                selected.append(dict(affordable[0], score=0.5))
                total = affordable[0]["price"]

        return {
            "prompt": cleaned,
            "budget": budget,
            "items": selected,
            "total": total,
            "eta_minutes": self.predict_delivery_eta(item_count=len(selected)),
        }

    def predict_delivery_eta(
        self, distance_km: float = 1.1, item_count: int = 1, is_peak_hour: int = 0
    ) -> int:
        """Predict 10-minute quick-commerce delivery ETA in minutes."""
        features = np.array([[distance_km, max(1, item_count), is_peak_hour]])
        pred = float(self.eta_model.predict(features)[0])
        return max(6, min(20, int(round(pred))))
