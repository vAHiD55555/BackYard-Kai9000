"""
BackYard Authentication & Authorization
Bearer token validation for Admin, Kai, and Market Adapter roles.
"""
import secrets
from typing import Optional, Literal
from backyard.core.config import config

Role = Literal["admin", "kai", "market"]

TOKEN_ROLES = {
    config.BACKYARD_ADMIN_TOKEN: "admin",
    config.KAI_API_TOKEN: "kai",
    config.MARKET_DATA_TOKEN: "market",
}

PUBLIC_PATHS = {"/healthz"}

def verify_token(auth_header: Optional[str]) -> Optional[Role]:
    """Verify Bearer token and return role. Returns None if invalid/missing."""
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    token = auth_header[7:].strip()
    return TOKEN_ROLES.get(token)

def require_auth(required_roles: list[Role] = None, public_paths: set = None):
    """Decorator for HTTP handlers to require authentication."""
    public = public_paths or PUBLIC_PATHS
    def decorator(handler):
        def wrapper(self, *args, **kwargs):
            if self.path in public:
                return handler(self, *args, **kwargs)
            
            role = verify_token(self.headers.get("Authorization"))
            if not role:
                self.send_json(401, {"error": "Invalid or missing Bearer token"})
                return
            
            if required_roles and role not in required_roles:
                self.send_json(403, {"error": f"Role '{role}' not authorized for this endpoint"})
                return
            
            self.auth_role = role
            return handler(self, *args, **kwargs)
        return wrapper
    return decorator

def generate_token(prefix: str = "byt") -> str:
    """Generate a secure random token."""
    return f"{prefix}_{secrets.token_urlsafe(32)}"
