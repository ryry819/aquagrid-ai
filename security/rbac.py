"""
AquaGrid AI - Role-Based Access Control (RBAC) Module
Aligned with NIST SP 800-82 AC-2 (Account Management) and AC-6 (Least Privilege).
"""
import hashlib
import hmac
import os
from functools import wraps
from typing import Dict, Set

# Role-to-Permission matrix enforcing separation of duties
ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "VIEWER": {"read:telemetry", "read:tickets"},
    "TECHNICIAN": {"read:telemetry", "read:tickets", "update:tickets"},
    "CONTROL_ENGINEER": {"read:telemetry", "read:tickets", "update:tickets", "actuate:valves", "manage:users"},
}

def hash_password(password: str, salt: bytes | None = None) -> tuple[bytes, bytes]:
    """Generate a salted PBKDF2-HMAC-SHA256 password hash."""
    salt = salt or os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return salt, pwd_hash

def verify_password(password: str, salt: bytes, expected_hash: bytes) -> bool:
    """Constant-time comparison to prevent timing side-channel attacks."""
    _, candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, expected_hash)

def require_permission(permission: str):
    """Decorator enforcing RBAC permissions before executing critical OT/IT actions."""
    def decorator(func):
        @wraps(func)
        def wrapper(operator_role: str, *args, **kwargs):
            allowed = ROLE_PERMISSIONS.get(operator_role, set())
            if permission not in allowed:
                raise PermissionError(
                    f"[NIST SP 800-82 AUDIT] Role '{operator_role}' denied '{permission}'."
                )
            return func(operator_role, *args, **kwargs)
        return wrapper
    return decorator

@require_permission("actuate:valves")
def isolate_pipe_valve(operator_role: str, valve_id: str) -> str:
    """Restricted OT command: only Control Engineers may close distribution valves."""
    return f"Valve {valve_id} safely isolated by {operator_role}."

# Demonstration
if __name__ == "__main__":
    salt, stored_hash = hash_password("AquaGrid!2026")
    assert verify_password("AquaGrid!2026", salt, stored_hash)
    print(isolate_pipe_valve("CONTROL_ENGINEER", "VLV-ZONE-C-04"))
    try:
        isolate_pipe_valve("VIEWER", "VLV-ZONE-C-04")
    except PermissionError as err:
        print(err)