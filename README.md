# Zepto-Clone (100% Python AI Quick-Commerce Web App)

A full-stack **Zepto-Clone** quick-commerce grocery delivery website built exclusively with Python libraries (**Flask**, **Jinja2**, **scikit-learn**, and **NumPy**) for an AI Internship project.

## Live Link

- **Local Development URL (when running locally):** http://127.0.0.1:5000
- **Deploy for a Public Live URL:** This repo includes [`render.yaml`](render.yaml) and [`Procfile`](Procfile) (`gunicorn backend.app:app`). Connect `https://github.com/mohduvais591-cloud/Python-zepto-clone` on [Render](https://render.com) (free Web Service) to get a public `https://python-zepto-clone.onrender.com` live link. *(GitHub Pages only hosts static HTML/JS and cannot run Python Flask servers.)*

## Features

- **Preserved Core API**:
  - `GET /products` — returns the original 10-item JSON catalog.
  - `GET /products/<product_id>` — returns a single product JSON (handles non-integer IDs with `400` and missing products with `404`).
- **Python AI/ML Engine (`backend/ai_engine.py`)**:
  - **Smart Semantic & Typo-Tolerant Search**: Hybrid word + character n-gram `TfidfVectorizer` + `cosine_similarity` (`"noodls"` -> Maggi Noodles, `"quick breakfast"` -> Milk/Bread/Butter).
  - **Hybrid Product Recommendations**: Combines co-purchase affinity and TF-IDF content similarity for *"AI Picks For You"* and *"Frequently Bought Together"*.
  - **AI Basket Builder (`/ai-assistant`)**: Natural-language bundle curator with optional budget optimization (e.g., `"movie night snacks under 100"`).
  - **Delivery ETA Predictor**: `LinearRegression` model predicting 10-minute delivery ETAs.
- **Full Storefront UI**:
  - Category filtering, location selector, product detail pages, session-based shopping cart, coupon codes (`ZEPTO10`, `AI50`), checkout, and order confirmation.

## Running Locally

```bash
pip install -r requirements.txt
python backend/app.py
```

Then open `http://127.0.0.1:5000` in your browser.

## Running Tests

```bash
python -m pytest -v
```
