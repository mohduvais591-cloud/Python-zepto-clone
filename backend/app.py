import os
import sys
from pathlib import Path

from flask import Flask, jsonify

# Allow running directly as `python backend/app.py` from repo root
_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from backend.routes import create_web_blueprint

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "zepto-clone-ai-dev-secret")

products = [
    {"id": 1, "name": "Amul Milk", "price": 68},
    {"id": 2, "name": "Amul Butter", "price": 58},
    {"id": 3, "name": "Brown Bread", "price": 45},
    {"id": 4, "name": "Banana", "price": 50},
    {"id": 5, "name": "Apple", "price": 120},
    {"id": 6, "name": "Tata Salt", "price": 28},
    {"id": 7, "name": "Maggi Noodles", "price": 14},
    {"id": 8, "name": "Coca Cola", "price": 40},
    {"id": 9, "name": "Lays Chips", "price": 20},
    {"id": 10, "name": "Aashirvaad Atta", "price": 250}
]
@app.route('/products')
def get_products():
  return jsonify(products)

@app.route('/products/<product_id>')
def get_product(product_id):
   try:
       product_id = int(product_id)
   except ValueError:
       return jsonify({"error": "Invalid product id"}), 400
   for product in products:
       if product['id']==product_id:
          return product
   return jsonify({"error": "Product not found"}), 404

app.register_blueprint(create_web_blueprint(products))

if __name__ == "__main__":
    app.run(debug=True)