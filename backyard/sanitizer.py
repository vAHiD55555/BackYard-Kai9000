"""
BackYard Input Sanitizer & Noise Filter Gate
Cleans incoming market feeds and signals from noise, anomalies, and malicious payloads.
"""
import re

class SignalSanitizer:
    def __init__(self):
        self.max_price_deviation = 0.20  # 20% max allowed jump from baseline

    def clean_payload(self, raw_data: dict) -> dict:
        """Sanitizes raw input data, removing potential injections and structural noise."""
        if not isinstance(raw_data, dict):
            raise ValueError("Invalid payload format: dictionary expected.")
        
        cleaned = {}
        for key, value in raw_data.items():
            # Basic string sanitization against script/sql injection attempts
            if isinstance(value, str):
                sanitized_val = re.sub(r'[<>\'";]', '', value)
                cleaned[key] = sanitized_val.strip()
            elif isinstance(value, (int, float, bool, list, dict)):
                cleaned[key] = value
            else:
                cleaned[key] = str(value)
        return cleaned

    def validate_market_feed(self, price: float, baseline_price: float) -> bool:
        """Filters out abnormal price spikes or feed dropouts (noise & pollution filter)."""
        if price <= 0 or baseline_price <= 0:
            return False
        deviation = abs(price - baseline_price) / baseline_price
        if deviation > self.max_price_deviation:
            return False  # Abnormal spike/drop detected
        return True
