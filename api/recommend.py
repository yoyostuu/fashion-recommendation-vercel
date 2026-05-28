"""Vercel API route that returns product recommendations."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler

from api._recommender import recommend_products


class handler(BaseHTTPRequestHandler):
    """Handle POST requests for recommendations."""

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            request_data = json.loads(body) if body else {}

            product_name = request_data.get("product_name", "")
            top_n = int(request_data.get("top_n", 5))
            top_n = max(5, min(top_n, 10))

            payload = recommend_products(product_name=product_name, top_n=top_n)
            self.send_response(200)
        except Exception as exc:
            payload = {"error": str(exc)}
            self.send_response(400)

        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(payload, default=str).encode("utf-8"))
