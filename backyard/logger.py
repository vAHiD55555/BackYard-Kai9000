"""
BackYard Unified Structured JSON Logger
Outputs clean, standardized JSON logs for remote dashboard consumption.
"""
import json
import os
from datetime import datetime

class BackYardLogger:
    def __init__(self, log_dir="var", log_file="backyard_events.jsonl"):
        self.log_dir = log_dir
        self.log_file = os.path.join(log_dir, log_file)
        os.makedirs(self.log_dir, exist_ok=True)

    def log(self, level: str, component: str, event: str, data: dict = None):
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level.upper(),
            "component": component,
            "event": event,
            "data": data or {}
        }
        line = json.dumps(entry, ensure_ascii=False)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(f"[{entry['timestamp']}] [{entry['level']}] [{entry['component']}] {event}: {data}")

    def get_recent_logs(self, limit=100):
        if not os.path.exists(self.log_file):
            return []
        with open(self.log_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        return [json.loads(line) for line in lines[-limit:]]
