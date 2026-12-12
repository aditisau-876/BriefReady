"""Quick post-deployment smoke test for a running BriefReady API.

Usage:
    python smoke_test.py https://your-briefready-api.onrender.com
"""
from __future__ import annotations

import sys
import httpx


def main() -> int:
    base_url = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
    timeout = httpx.Timeout(45.0, connect=15.0)
    with httpx.Client(base_url=base_url, timeout=timeout) as client:
        health = client.get("/health")
        health.raise_for_status()
        health_data = health.json()
        print("Health:", health_data)
        if not health_data.get("ml_model_available"):
            print("ERROR: bundled ML model is not available")
            return 1

        sample = (
            "I need a website for my bakery with 5 pages. "
            "I prefer a minimalist design. Please deliver by Friday."
        )
        response = client.post("/api/analyze", json={
            "text": sample,
            "project_type": "website",
            "mode": "ml",
        })
        response.raise_for_status()
        result = response.json()
        print("Analysis mode:", result.get("mode"))
        print("Extracted items:", len(result.get("items", [])))
        print("Readiness:", result.get("readiness", {}))

        for item in result.get("items", []):
            quote = item.get("evidence", {}).get("quote", "")
            if quote and quote not in sample:
                print("ERROR: evidence quote is not a literal source substring:", quote)
                return 1
        print("Smoke test passed.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
