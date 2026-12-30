"""
BackYard Signal Trust & Reputation Bank
Categorizes and scores signal sources based on historical accuracy and cleanliness.
"""
import json
import os

class TrustBank:
    def __init__(self, db_path="backyard/trust_db.json"):
        self.db_path = db_path
        self.sources = self._load_db()

    def _load_db(self) -> dict:
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, "r") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def save_db(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with open(self.db_path, "w") as f:
            json.dump(self.sources, f, indent=2)

    def evaluate_source(self, source_id: str, success: bool, noise_detected: bool) -> float:
        if source_id not in self.sources:
            self.sources[source_id] = {"score": 50.0, "total_signals": 0, "successful": 0, "noise_count": 0}
        
        src = self.sources[source_id]
        src["total_signals"] += 1
        if success:
            src["successful"] += 1
            src["score"] = min(100.0, src["score"] + 2.0)
        if noise_detected:
            src["noise_count"] += 1
            src["score"] = max(0.0, src["score"] - 10.0)
        
        self.save_db()
        return src["score"]

    def is_trusted(self, source_id: str) -> bool:
        if source_id not in self.sources:
            return True  # Default trial trust for new sources
        return self.sources[source_id]["score"] >= 40.0
