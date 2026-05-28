"""Vercel API route that returns product catalog and EDA data."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler

from api._recommender import get_catalog_payload


class handler(BaseHTTPRequestHandler):
    """Handle GET requests for catalog data."""

    def do_GET(self):
        payload = get_catalog_payload()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "s-maxage=3600, stale-while-revalidate")
        self.end_headers()
        self.wfile.write(json.dumps(payload, default=str).encode("utf-8"))
