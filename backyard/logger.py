"""
BackYard Unified Structured Logger
Uses SQLite database for persistent audit trail.
"""
from backyard.core.database import db

class BackYardLogger:
    def __init__(self, log_dir="var", log_file="backyard_events.jsonl"):
        # Kept for backward compatibility, but now uses DB
        pass
    
    def log(self, level: str, component: str, event: str, data: dict = None):
        db.log_event(level, event, component, data)
    
    def get_recent_logs(self, limit=100):
        return db.get_recent_events(limit)
