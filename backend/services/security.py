import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict
import requests
from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.models import orm

DEMO_SECRET = os.getenv("CIVICNEXUS_DEMO_SECRET", "local-prototype-dev-only")
OTP_PROVIDER_URL = os.getenv("OTP_PROVIDER_URL", "").strip()
OTP_API_KEY = os.getenv("OTP_API_KEY", "").strip()

ALLOWED_UPLOAD_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

ALL_ROLES = [
    "Citizen",
    "Panchayat Admin",
    "Panchayat Official",
    "Government Department / Resolver",
    "NGO / CSR Partner",
    "Charity / Welfare Organization",
    "Community Partner",
    "Public Viewer",
    "Super Admin",
]

OFFICIAL_ROLES = {"Panchayat Admin", "Panchayat Official", "Super Admin"}
ADMIN_ROLES = {"Panchayat Admin", "Super Admin"}
RESOLVER_ROLES = {
    "Panchayat Admin",
    "Panchayat Official",
    "Government Department / Resolver",
    "NGO / CSR Partner",
    "Charity / Welfare Organization",
    "Community Partner",
    "Super Admin",
}

_REQUEST_LOG: dict[str, list[float]] = defaultdict(list)


def rate_limit_guard(request: Request, max_per_minute: int = 240) -> None:
    ip = request.client.host if request.client else "local"
    now = time.time()
    recent = [t for t in _REQUEST_LOG[ip] if now - t < 60.0]
    if len(recent) >= max_per_minute:
        raise HTTPException(status_code=429, detail="Rate limit exceeded. Please pause briefly.")
    recent.append(now)
    _REQUEST_LOG[ip] = recent


def hash_password(raw_password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"pbkdf2_sha256${salt}${dk.hex()}"


def verify_password(raw_password: str, stored_hash: str | None) -> bool:
    if not stored_hash or "$" not in stored_hash:
        return False
    parts = stored_hash.split("$", 2)
    if len(parts) != 3 or parts[0] != "pbkdf2_sha256":
        return False
    _, salt, expected_hex = parts
    dk = hashlib.pbkdf2_hmac("sha256", raw_password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(f"{DEMO_SECRET}:{raw_token}".encode("utf-8")).hexdigest()


def create_user_session(db: Session, user: orm.User, ttl_seconds: int = 7 * 24 * 3600) -> str:
    raw_token = secrets.token_urlsafe(32)
    sess = orm.UserSession(
        token_hash=hash_token(raw_token),
        user_id=user.id,
        role_name=user.role_name,
        panchayat_id=user.panchayat_id,
        expires_at=time.time() + ttl_seconds,
        revoked=False,
    )
    db.add(sess)
    db.commit()
    return raw_token


def dispatch_otp(mobile_number: str, otp_code: str) -> bool:
    """Sends OTP via configured external provider if OTP_PROVIDER_URL is set.
    Returns True if sent via real provider, False if running in dev-only simulated OTP mode.
    """
    if not OTP_PROVIDER_URL:
        return False
    try:
        headers = {"Authorization": f"Bearer {OTP_API_KEY}"} if OTP_API_KEY else {}
        resp = requests.post(
            OTP_PROVIDER_URL,
            json={"mobile_number": mobile_number, "otp": otp_code},
            headers=headers,
            timeout=6,
        )
        return resp.ok
    except Exception:
        return False


def record_audit_log(
    db: Session,
    actor_role: str,
    action: str,
    panchayat_id: str | None = None,
    target_id: str | None = None,
    details: str | None = None,
    actor_user_id: int | None = None,
) -> None:
    db.add(
        orm.AuditLog(
            actor_user_id=actor_user_id,
            actor_role=actor_role,
            panchayat_id=panchayat_id,
            action=action,
            target_id=target_id,
            details=details,
        )
    )


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> orm.User:
    """Strict server-side session verification. Never trusts client-supplied role or panchayat_id headers."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Authentication required (Bearer session token missing).")

    raw_token = authorization.split(" ", 1)[1].strip()
    t_hash = hash_token(raw_token)
    sess = (
        db.query(orm.UserSession)
        .filter(orm.UserSession.token_hash == t_hash, orm.UserSession.revoked == False)  # noqa: E712
        .first()
    )
    if not sess or sess.expires_at < time.time():
        raise HTTPException(status_code=401, detail="Session expired or revoked. Please log in again.")

    user = db.query(orm.User).filter(orm.User.id == sess.user_id, orm.User.is_active == True).first()  # noqa: E712
    if not user:
        raise HTTPException(status_code=401, detail="User account inactive or not found.")
    if user.approval_status != "Approved":
        raise HTTPException(status_code=403, detail=f"Account status is '{user.approval_status}'. Awaiting admin approval.")
    return user


def get_optional_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> orm.User | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        return get_current_user(authorization=authorization, db=db)
    except HTTPException:
        return None


def require_official_user(user: orm.User = Depends(get_current_user)) -> orm.User:
    if user.role_name not in OFFICIAL_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Protected Panchayat action requires Panchayat Official, Panchayat Admin, or Super Admin.",
        )
    return user


def require_admin_user(user: orm.User = Depends(get_current_user)) -> orm.User:
    if user.role_name not in ADMIN_ROLES:
        raise HTTPException(
            status_code=403,
            detail="Administrative action requires Panchayat Admin or Super Admin.",
        )
    return user


def enforce_panchayat_scope(user: orm.User, target_panchayat_id: str | None) -> None:
    if user.role_name == "Super Admin":
        return
    if user.panchayat_id and target_panchayat_id and user.panchayat_id != target_panchayat_id:
        raise HTTPException(
            status_code=403,
            detail=f"Access denied: your account is scoped to '{user.panchayat_id}', not '{target_panchayat_id}'.",
        )


def validate_upload_filename(filename: str) -> str:
    clean = (filename or "").strip()
    if not clean or "." not in clean:
        raise HTTPException(status_code=400, detail="Invalid filename; file extension required.")
    ext = "." + clean.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported upload extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}",
        )
    return clean


def sanitize_issue_for_public(issue: dict) -> dict:
    """Strips private details, sensitive welfare descriptions, and exact personal location for Public Transparency."""
    is_sensitive = bool(issue.get("is_sensitive")) or issue.get("category") in {"Education", "Welfare", "Health"}
    return {
        "issue_id": issue["issue_id"],
        "panchayat_id": issue["panchayat_id"],
        "ward_label": issue["ward_label"],
        "category": issue["category"],
        "description": "Protected community welfare/education case (details restricted for privacy)" if is_sensitive else issue["description"],
        "reported_date": issue["reported_date"],
        "status": issue["status"],
        "priority_score": issue.get("priority_score"),
        "priority_band": issue.get("priority_band"),
        "days_pending": issue.get("days_pending"),
        "data_type": issue.get("data_type", "synthetic"),
    }
