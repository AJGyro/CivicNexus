import secrets
import time
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Header, Request, UploadFile, File, Query
from sqlalchemy.orm import Session

from backend.database.db import get_db, get_database_backend_info
from backend.models import orm
from backend.schemas import schemas
from backend.ingestion.lgd_loader import build_ward_boundaries
from backend.ingestion.egramswaraj_loader import parse_egramswaraj_csv
from backend.ingestion.weather_loader import load_imd_weather_normals
from backend.ingestion.data_gov_loader import fetch_data_gov_resource
from backend.ai.classifier import classify_problem
from backend.ai.priority import calculate_priority
from backend.ai.recurrence import detect_recurring_problems
from backend.ai.prediction import predict_risk
from backend.ai.resolver import match_resolver
from backend.ai.evidence import calculate_evidence_confidence
from backend.ai.reports import generate_village_priority_report
from backend.ai.decision_lab import simulate_decision_lab, PRESET_SCENARIOS
from backend.gis.spatial import generate_hotspots
from backend.services.seed_service import seed_all_data, ensure_governance_extensions
from backend.services.security import (
    ALL_ROLES,
    create_user_session,
    dispatch_otp,
    enforce_panchayat_scope,
    get_current_user,
    get_optional_user,
    hash_password,
    hash_token,
    rate_limit_guard,
    record_audit_log,
    require_admin_user,
    require_official_user,
    sanitize_issue_for_public,
    validate_upload_filename,
    verify_password,
)

router = APIRouter(prefix="/api")


def _serialize_panchayat(p: orm.Panchayat) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "official_lgd_name": p.official_lgd_name,
        "lgd_code": p.lgd_code,
        "census_2011_code": p.census_2011_code,
        "block": p.block,
        "block_lgd_code": p.block_lgd_code,
        "taluk_lgd_code": p.taluk_lgd_code,
        "district": p.district,
        "district_lgd_code": p.district_lgd_code,
        "state": p.state,
        "state_lgd_code": p.state_lgd_code,
        "pincode": p.pincode,
        "center_lat": p.center_lat,
        "center_lng": p.center_lng,
        "population_2011": p.population_2011,
        "population_note": p.population_note,
        "households_2011": p.households_2011,
        "literacy_rate_2011": p.literacy_rate_2011,
        "ward_count": p.ward_count,
        "data_type": p.data_type,
        "source_name": p.source_name,
        "source_url": p.source_url,
        "collection_date": p.collection_date,
        "verification_status": p.verification_status,
    }


def _serialize_issue(issue: orm.Issue, pscore: orm.PriorityScore | None, evidence: orm.IssueEvidence | None = None) -> dict:
    return {
        "issue_id": issue.issue_id,
        "panchayat_id": issue.panchayat_id,
        "ward_id": issue.ward_id,
        "ward_label": issue.ward_label,
        "category": issue.category,
        "ai_classification": issue.ai_classification or issue.category,
        "description": issue.description,
        "language": issue.language,
        "location_text": issue.location_text,
        "latitude": issue.latitude,
        "longitude": issue.longitude,
        "reported_date": issue.reported_date,
        "severity": issue.severity,
        "people_affected": issue.people_affected,
        "vulnerability": issue.vulnerability,
        "safety_risk": issue.safety_risk,
        "recurrence_factor": issue.recurrence_factor,
        "frequency_factor": issue.frequency_factor,
        "days_pending": issue.days_pending,
        "status": issue.status,
        "assigned_resolver": issue.assigned_resolver,
        "resolver_track": issue.resolver_track,
        "is_sensitive": issue.is_sensitive,
        "data_type": issue.data_type,
        "source_name": issue.source_name,
        "verification_status": issue.verification_status,
        "priority_score": pscore.score if pscore else 50.0,
        "priority_band": pscore.band if pscore else "MEDIUM",
        "priority_explanation": pscore.explanation if pscore else {},
        "timeline": issue.timeline or [],
        "evidence": (
            {
                "before_photo_ref": evidence.before_photo_ref,
                "after_photo_ref": evidence.after_photo_ref,
                "ai_confidence_score": evidence.ai_confidence_score,
                "checks_summary": evidence.checks_summary,
                "captured_timestamp": evidence.captured_timestamp,
            }
            if evidence
            else None
        ),
    }


def _serialize_work(w: orm.GovernmentWork) -> dict:
    return {
        "work_id": w.work_id,
        "panchayat_id": w.panchayat_id,
        "work_name": w.work_name,
        "category": w.category,
        "location": w.location,
        "financial_year": w.financial_year,
        "estimated_value_inr": w.estimated_value_inr,
        "funding_source": w.funding_source,
        "status": w.status,
        "lat": w.lat,
        "lng": w.lng,
        "source_name": w.source_name,
        "source_url": w.source_url,
        "source_date": w.source_date,
        "collection_date": w.collection_date,
        "data_type": w.data_type,
        "verification_status": w.verification_status,
    }


def _load_issues_enriched(db: Session, panchayat_id: str | None = None) -> list[dict]:
    q = db.query(orm.Issue)
    if panchayat_id:
        q = q.filter(orm.Issue.panchayat_id == panchayat_id)
    issues = q.order_by(orm.Issue.id.desc()).all()
    scores = {s.issue_id: s for s in db.query(orm.PriorityScore).all()}
    evidences = {e.issue_id: e for e in db.query(orm.IssueEvidence).all()}
    return [_serialize_issue(i, scores.get(i.issue_id), evidences.get(i.issue_id)) for i in issues]


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    return {
        "status": "ok",
        "database": get_database_backend_info(),
        "panchayats_count": db.query(orm.Panchayat).count(),
        "issues_count": db.query(orm.Issue).count(),
        "data_gov_status": fetch_data_gov_resource()["status"],
    }


def _serialize_user(u: orm.User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "display_name": u.display_name,
        "mobile_number": u.mobile_number,
        "role_name": u.role_name,
        "panchayat_id": u.panchayat_id,
        "department_or_org": u.department_or_org,
        "assigned_ward": u.assigned_ward,
        "approval_status": u.approval_status,
        "preferred_language": u.preferred_language,
    }


@router.post("/auth/register")
def register_user(payload: schemas.RegisterRequest, db: Session = Depends(get_db)):
    if payload.role_name not in ALL_ROLES:
        raise HTTPException(status_code=400, detail="Unsupported role.")
    if payload.role_name == "Super Admin":
        raise HTTPException(status_code=403, detail="Super Admin accounts cannot be self-registered.")

    clean_mobile = payload.mobile_number.strip()
    if db.query(orm.User).filter(orm.User.mobile_number == clean_mobile).first():
        raise HTTPException(status_code=400, detail="Mobile number already registered.")

    requires_approval = payload.role_name not in {"Citizen", "Public Viewer"}
    approval_status = "Pending" if requires_approval else "Approved"
    uname = f"user_{clean_mobile[-6:]}_{secrets.token_hex(2)}"

    user = orm.User(
        username=uname,
        display_name=payload.display_name.strip(),
        mobile_number=clean_mobile,
        password_hash=hash_password(payload.password),
        role_name=payload.role_name,
        panchayat_id=payload.panchayat_id,
        department_or_org=payload.department_or_org,
        assigned_ward=payload.assigned_ward,
        approval_status=approval_status,
        preferred_language=payload.preferred_language,
        is_active=True,
        created_at=date.today().isoformat(),
    )
    db.add(user)
    db.flush()
    record_audit_log(
        db,
        actor_role=payload.role_name,
        action="USER_REGISTERED",
        panchayat_id=payload.panchayat_id,
        target_id=str(user.id),
        details=f"Registered {payload.role_name} ({approval_status})",
        actor_user_id=user.id,
    )
    db.commit()
    return {
        "user": _serialize_user(user),
        "message": "Account created and awaiting Panchayat/Super Admin approval." if requires_approval else "Registration successful.",
    }


@router.post("/auth/request-otp")
def request_otp(payload: schemas.OtpRequest, db: Session = Depends(get_db)):
    clean_mobile = payload.mobile_number.strip()
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    sent_real = dispatch_otp(clean_mobile, otp_code)

    db.add(orm.OtpChallenge(
        mobile_number=clean_mobile,
        purpose=payload.purpose,
        otp_hash=hash_token(otp_code),
        expires_at=time.time() + 600.0,
        attempts_left=5,
        verified=False,
        is_dev_simulated=not sent_real,
    ))
    db.commit()

    resp = {
        "mobile_number": clean_mobile,
        "purpose": payload.purpose,
        "expires_in_seconds": 600,
        "dev_simulated_otp": not sent_real,
        "message": "OTP dispatched via configured provider." if sent_real else "DEVELOPMENT ONLY: No SMS provider configured; simulated OTP generated.",
    }
    if not sent_real:
        resp["dev_otp_code"] = otp_code
    return resp


@router.post("/auth/verify-otp")
def verify_otp_login(payload: schemas.OtpVerifyRequest, db: Session = Depends(get_db)):
    clean_mobile = payload.mobile_number.strip()
    challenge = (
        db.query(orm.OtpChallenge)
        .filter(orm.OtpChallenge.mobile_number == clean_mobile, orm.OtpChallenge.verified == False)  # noqa: E712
        .order_by(orm.OtpChallenge.id.desc())
        .first()
    )
    if not challenge or challenge.expires_at < time.time():
        raise HTTPException(status_code=400, detail="OTP expired or not requested.")
    if challenge.attempts_left <= 0:
        raise HTTPException(status_code=429, detail="Maximum OTP attempts exceeded.")
    if challenge.otp_hash != hash_token(payload.otp_code.strip()):
        challenge.attempts_left -= 1
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid OTP code.")

    challenge.verified = True
    user = db.query(orm.User).filter(orm.User.mobile_number == clean_mobile).first()
    if not user:
        raise HTTPException(status_code=404, detail="No registered user found for this mobile number.")
    if user.approval_status != "Approved":
        db.commit()
        raise HTTPException(status_code=403, detail=f"Account status is '{user.approval_status}'. Admin approval required.")

    token = create_user_session(db, user)
    record_audit_log(db, actor_role=user.role_name, action="OTP_LOGIN", panchayat_id=user.panchayat_id, target_id=str(user.id), actor_user_id=user.id)
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/auth/login-password")
def password_login(payload: schemas.PasswordLoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    user = (
        db.query(orm.User)
        .filter((orm.User.mobile_number == ident) | (orm.User.username == ident))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    if user.approval_status != "Approved":
        raise HTTPException(status_code=403, detail=f"Account status is '{user.approval_status}'. Admin approval required.")

    token = create_user_session(db, user)
    record_audit_log(db, actor_role=user.role_name, action="PASSWORD_LOGIN", panchayat_id=user.panchayat_id, target_id=str(user.id), actor_user_id=user.id)
    db.commit()
    return {"access_token": token, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/auth/recover-password")
def recover_password(payload: schemas.PasswordRecoverRequest, db: Session = Depends(get_db)):
    clean_mobile = payload.mobile_number.strip()
    challenge = (
        db.query(orm.OtpChallenge)
        .filter(orm.OtpChallenge.mobile_number == clean_mobile, orm.OtpChallenge.purpose == "recover", orm.OtpChallenge.verified == False)  # noqa: E712
        .order_by(orm.OtpChallenge.id.desc())
        .first()
    )
    if not challenge or challenge.expires_at < time.time() or challenge.otp_hash != hash_token(payload.otp_code.strip()):
        raise HTTPException(status_code=400, detail="Invalid or expired recovery OTP.")

    user = db.query(orm.User).filter(orm.User.mobile_number == clean_mobile).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    challenge.verified = True
    user.password_hash = hash_password(payload.new_password)
    record_audit_log(db, actor_role=user.role_name, action="PASSWORD_RECOVERED", panchayat_id=user.panchayat_id, target_id=str(user.id), actor_user_id=user.id)
    db.commit()
    return {"status": "password_updated"}


@router.post("/auth/logout")
def logout_session(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if authorization and authorization.lower().startswith("bearer "):
        t_hash = hash_token(authorization.split(" ", 1)[1].strip())
        sess = db.query(orm.UserSession).filter(orm.UserSession.token_hash == t_hash).first()
        if sess:
            sess.revoked = True
            db.commit()
    return {"status": "logged_out"}


@router.get("/auth/me")
def get_me(user: orm.User = Depends(get_current_user)):
    return _serialize_user(user)


@router.post("/auth/login")
def demo_login(req: schemas.LoginRequest, db: Session = Depends(get_db)):
    """Issues a real server-backed session token for a pre-seeded demo persona."""
    user = (
        db.query(orm.User)
        .filter(orm.User.role_name == req.role, orm.User.approval_status == "Approved")
        .first()
    )
    if not user:
        user = db.query(orm.User).filter(orm.User.role_name == "Citizen").first()
    token = create_user_session(db, user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user),
        "note": "Server-backed prototype session token.",
    }


@router.get("/admin/users")
def list_admin_users(user: orm.User = Depends(require_admin_user), db: Session = Depends(get_db)):
    q = db.query(orm.User)
    if user.role_name != "Super Admin" and user.panchayat_id:
        q = q.filter(orm.User.panchayat_id == user.panchayat_id)
    return [_serialize_user(u) for u in q.order_by(orm.User.id.desc()).all()]


@router.post("/admin/users/{user_id}/approve")
def approve_user_account(
    user_id: int,
    payload: schemas.UserApprovalRequest,
    admin: orm.User = Depends(require_admin_user),
    db: Session = Depends(get_db),
):
    target = db.query(orm.User).filter(orm.User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    enforce_panchayat_scope(admin, target.panchayat_id)
    target.approval_status = payload.decision
    record_audit_log(
        db,
        actor_role=admin.role_name,
        action=f"ACCOUNT_{payload.decision.upper()}",
        panchayat_id=target.panchayat_id,
        target_id=str(target.id),
        details=payload.notes or f"{target.role_name} account set to {payload.decision}",
        actor_user_id=admin.id,
    )
    db.commit()
    return _serialize_user(target)


@router.get("/admin/audit-logs")
def get_audit_logs(admin: orm.User = Depends(require_admin_user), db: Session = Depends(get_db)):
    q = db.query(orm.AuditLog)
    if admin.role_name != "Super Admin" and admin.panchayat_id:
        q = q.filter(orm.AuditLog.panchayat_id == admin.panchayat_id)
    rows = q.order_by(orm.AuditLog.id.desc()).limit(100).all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "actor_role": r.actor_role,
            "panchayat_id": r.panchayat_id,
            "action": r.action,
            "target_id": r.target_id,
            "details": r.details,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


@router.get("/panchayats")
def list_panchayats(db: Session = Depends(get_db)):
    rows = db.query(orm.Panchayat).all()
    return [_serialize_panchayat(p) for p in rows]


@router.post("/panchayats")
def add_panchayat(payload: schemas.PanchayatCreate, db: Session = Depends(get_db), user: orm.User = Depends(require_official_user)):
    slug = "gp-" + payload.name.lower().replace(" ", "-")
    if db.query(orm.Panchayat).filter(orm.Panchayat.id == slug).first():
        raise HTTPException(status_code=400, detail="Panchayat already exists")
    gp_dict = {
        "id": slug,
        "name": payload.name,
        "official_lgd_name": payload.name,
        "lgd_code": payload.lgd_code or "Pending LGD Sync",
        "block": payload.block,
        "district": payload.district,
        "state": payload.state,
        "center_lat": payload.center_lat,
        "center_lng": payload.center_lng,
        "population_2011": payload.population_2011,
        "ward_count": payload.ward_count,
        "data_type": "official_user_added",
        "source_name": "Panchayat Admin Registration",
        "collection_date": date.today().isoformat(),
        "verification_status": "admin_registered",
    }
    gp = orm.Panchayat(**gp_dict)
    db.add(gp)
    for w in build_ward_boundaries(gp_dict):
        db.add(orm.Ward(**w))
    db.commit()
    return _serialize_panchayat(gp)


@router.get("/panchayats/{panchayat_id}")
def get_panchayat(panchayat_id: str, db: Session = Depends(get_db)):
    gp = db.query(orm.Panchayat).filter(orm.Panchayat.id == panchayat_id).first()
    if not gp:
        raise HTTPException(status_code=404, detail="Panchayat not found")
    villages = db.query(orm.Village).filter(orm.Village.panchayat_id == panchayat_id).all()
    data = _serialize_panchayat(gp)
    data["constituent_habitations"] = [v.name for v in villages]
    return data


@router.get("/wards")
def list_wards(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    wards = db.query(orm.Ward).filter(orm.Ward.panchayat_id == panchayat_id).order_by(orm.Ward.ward_number).all()
    return [
        {
            "id": w.id,
            "panchayat_id": w.panchayat_id,
            "ward_number": w.ward_number,
            "name": w.name,
            "center_lat": w.center_lat,
            "center_lng": w.center_lng,
            "boundary_geojson": w.boundary_geojson,
            "data_type": w.data_type,
        }
        for w in wards
    ]


@router.get("/works")
def list_works(panchayat_id: str | None = None, status: str | None = None, category: str | None = None, db: Session = Depends(get_db)):
    q = db.query(orm.GovernmentWork)
    if panchayat_id:
        q = q.filter(orm.GovernmentWork.panchayat_id == panchayat_id)
    if status and status != "All":
        q = q.filter(orm.GovernmentWork.status == status)
    if category and category != "All":
        q = q.filter(orm.GovernmentWork.category == category)
    return [_serialize_work(w) for w in q.all()]


@router.get("/works/{work_id}")
def get_work(work_id: str, db: Session = Depends(get_db)):
    w = db.query(orm.GovernmentWork).filter(orm.GovernmentWork.work_id == work_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Work not found")
    return _serialize_work(w)


@router.post("/works/import-csv")
async def import_egramswaraj_csv(
    panchayat_id: str = "gp-moulivakkam",
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: orm.User = Depends(require_official_user),
):
    enforce_panchayat_scope(user, panchayat_id)
    raw = await file.read()
    text = raw.decode("utf-8", errors="ignore")
    records = parse_egramswaraj_csv(text, panchayat_id=panchayat_id)
    added = 0
    for rec in records:
        if not db.query(orm.GovernmentWork).filter(orm.GovernmentWork.work_id == rec["work_id"]).first():
            db.add(orm.GovernmentWork(**rec))
            added += 1
    db.commit()
    return {"imported": added, "total_parsed": len(records)}


@router.get("/issues")
def list_issues(
    panchayat_id: str = Query(default="gp-moulivakkam"),
    category: str | None = None,
    ward: str | None = None,
    status: str | None = None,
    band: str | None = None,
    public_view: bool = False,
    db: Session = Depends(get_db),
):
    items = _load_issues_enriched(db, panchayat_id=panchayat_id)
    if category and category != "All":
        items = [i for i in items if i["category"] == category]
    if ward and ward != "All":
        items = [i for i in items if i["ward_label"] == ward]
    if status and status != "All":
        items = [i for i in items if i["status"] == status]
    if band and band != "All":
        items = [i for i in items if i["priority_band"] == band]
    if public_view:
        return [sanitize_issue_for_public(i) for i in items]
    return items


@router.get("/issues/{issue_id}")
def get_issue(issue_id: str, db: Session = Depends(get_db)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    pscore = db.query(orm.PriorityScore).filter(orm.PriorityScore.issue_id == issue_id).first()
    ev = db.query(orm.IssueEvidence).filter(orm.IssueEvidence.issue_id == issue_id).first()
    return _serialize_issue(issue, pscore, ev)


@router.post("/issues")
def create_issue(payload: schemas.IssueCreate, request: Request, db: Session = Depends(get_db)):
    rate_limit_guard(request)
    gp = db.query(orm.Panchayat).filter(orm.Panchayat.id == payload.panchayat_id).first()
    if not gp:
        raise HTTPException(status_code=404, detail="Panchayat not found")

    ward_num = int("".join(ch for ch in payload.ward_label if ch.isdigit()) or "3")
    ward = db.query(orm.Ward).filter(orm.Ward.panchayat_id == payload.panchayat_id, orm.Ward.ward_number == ward_num).first()
    if not ward:
        ward = db.query(orm.Ward).filter(orm.Ward.panchayat_id == payload.panchayat_id).first()

    lat = payload.latitude if payload.latitude is not None else (ward.center_lat if ward else gp.center_lat)
    lng = payload.longitude if payload.longitude is not None else (ward.center_lng if ward else gp.center_lng)

    clf = classify_problem(payload.description, payload.category)

    existing_same = (
        db.query(orm.Issue)
        .filter(orm.Issue.panchayat_id == payload.panchayat_id, orm.Issue.category == clf["category"], orm.Issue.ward_label == payload.ward_label)
        .count()
    )
    rec_factor = min(1.0, (existing_same + 1) / 8.0)
    freq_factor = min(1.0, (existing_same + 1) / 10.0)

    prio = calculate_priority(
        severity=clf["estimated_severity"],
        people_affected=payload.people_affected or 0.75,
        vulnerability=payload.vulnerability or 0.70,
        safety_risk=clf["estimated_safety_risk"],
        recurrence=rec_factor,
        days_pending=1,
        frequency=freq_factor,
    )

    next_num = db.query(orm.Issue).count() + 1
    issue_id = f"CNX-{next_num:04d}"
    today = date.today().isoformat()

    if payload.photo_name:
        validate_upload_filename(payload.photo_name)

    timeline = [
        {"stage": "Submitted", "date": today, "note": "Citizen report received"},
        {"stage": "AI Analysed", "date": today, "note": f"Classified: {clf['ai_classification']} ({clf['classifier_method']})"},
        {"stage": "Prioritised", "date": today, "note": f"Priority Score: {prio['score']}/100 ({prio['band']})"},
    ]

    issue = orm.Issue(
        issue_id=issue_id,
        panchayat_id=payload.panchayat_id,
        ward_id=ward.id if ward else f"{payload.panchayat_id}-w{ward_num}",
        ward_label=payload.ward_label,
        category=clf["category"],
        ai_classification=clf["ai_classification"],
        description=payload.description.strip(),
        language=clf["detected_language"],
        location_text=payload.location_text,
        latitude=lat,
        longitude=lng,
        reported_date=today,
        severity=clf["estimated_severity"],
        people_affected=payload.people_affected or 0.75,
        vulnerability=payload.vulnerability or 0.70,
        safety_risk=clf["estimated_safety_risk"],
        recurrence_factor=rec_factor,
        frequency_factor=freq_factor,
        days_pending=1,
        status="Pending",
        consent_given=payload.consent_given,
        is_sensitive=payload.is_sensitive or clf["category"] in {"Education", "Welfare", "Health"},
        data_type="synthetic",
        source_name="Citizen Intake (Prototype Session)",
        verification_status="synthetic",
        timeline=timeline,
    )
    db.add(issue)
    db.add(orm.IssueLocation(issue_id=issue_id, panchayat_id=payload.panchayat_id, latitude=lat, longitude=lng, wkt_point=f"POINT({lng} {lat})"))
    pscore = orm.PriorityScore(issue_id=issue_id, score=prio["score"], band=prio["band"], explanation=prio["explanation"])
    db.add(pscore)

    if payload.photo_name:
        db.add(orm.IssueEvidence(
            issue_id=issue_id,
            before_photo_ref=payload.photo_name,
            gps_lat=lat,
            gps_lng=lng,
            captured_timestamp=f"{today}T10:00:00",
            ai_confidence_score=45.0,
            checks_summary={"before_after": False, "gps": True, "timestamp": True},
        ))

    db.commit()

    # Run resolver preview
    orgs = [
        {
            "id": o.id, "name": o.name, "category_type": o.category_type, "track": o.track,
            "expertise": o.expertise, "geographic_coverage": o.geographic_coverage,
            "past_success": o.past_success, "response_speed": o.response_speed,
            "capacity": o.capacity, "consent_verified": o.consent_verified, "eligible": o.eligible, "label_tag": o.label_tag,
        }
        for o in db.query(orm.ResolverOrganisation).all()
    ]
    issue_dict = _serialize_issue(issue, pscore)
    resolver_preview = match_resolver(issue_dict, orgs)

    return {
        "issue": issue_dict,
        "classification": clf,
        "priority": prio,
        "related_reports_detected": existing_same + 1,
        "resolver_preview": resolver_preview,
    }


@router.get("/priority")
def get_priority_queue(panchayat_id: str = Query(default="gp-moulivakkam"), include_resolved: bool = False, db: Session = Depends(get_db)):
    items = _load_issues_enriched(db, panchayat_id=panchayat_id)
    if not include_resolved:
        items = [i for i in items if i["status"] != "Resolved"]
    items.sort(key=lambda x: float(x["priority_score"]), reverse=True)
    return {
        "panchayat_id": panchayat_id,
        "formula": "Priority Score = 100 x (0.25 Severity + 0.20 PeopleAffected + 0.15 Vulnerability + 0.15 SafetyRisk + 0.10 Recurrence + 0.10 DaysPending + 0.05 Frequency)",
        "disclaimer": "This is a CIVICNEXUS prototype scoring model and is not an official government priority classification.",
        "items": items,
    }


@router.get("/recurring-problems")
def get_recurring_problems(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    items = _load_issues_enriched(db, panchayat_id=panchayat_id)
    clusters = detect_recurring_problems(items, eps_meters=160.0, min_samples=3)
    return {
        "panchayat_id": panchayat_id,
        "method": "DBSCAN Haversine Clustering (eps=160m, min_samples=3) + Category & Time Window",
        "clusters": clusters,
    }


@router.get("/hotspots")
def get_hotspots(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    gp = db.query(orm.Panchayat).filter(orm.Panchayat.id == panchayat_id).first()
    if not gp:
        raise HTTPException(status_code=404, detail="Panchayat not found")
    wards = db.query(orm.Ward).filter(orm.Ward.panchayat_id == panchayat_id).order_by(orm.Ward.ward_number).all()
    wards_list = [
        {"id": w.id, "ward_number": w.ward_number, "name": w.name, "center_lat": w.center_lat, "center_lng": w.center_lng, "boundary_geojson": w.boundary_geojson}
        for w in wards
    ]
    items = _load_issues_enriched(db, panchayat_id=panchayat_id)
    clusters = detect_recurring_problems(items, eps_meters=160.0, min_samples=3)
    works = [_serialize_work(w) for w in db.query(orm.GovernmentWork).filter(orm.GovernmentWork.panchayat_id == panchayat_id).all()]
    return generate_hotspots(_serialize_panchayat(gp), wards_list, items, clusters, works)


@router.get("/predictions")
def get_predictions(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    items = _load_issues_enriched(db, panchayat_id=panchayat_id)
    clusters = detect_recurring_problems(items, eps_meters=160.0, min_samples=3)
    preds = predict_risk(panchayat_id, items, clusters)
    imd = load_imd_weather_normals()
    return {
        "panchayat_id": panchayat_id,
        "weather_baseline": imd,
        "predictions": preds,
    }


@router.get("/resolvers")
def list_resolvers(db: Session = Depends(get_db)):
    rows = db.query(orm.ResolverOrganisation).all()
    return [
        {
            "id": o.id, "name": o.name, "category_type": o.category_type, "track": o.track,
            "expertise": o.expertise, "geographic_coverage": o.geographic_coverage,
            "past_success": o.past_success, "response_speed": o.response_speed,
            "capacity": o.capacity, "consent_verified": o.consent_verified, "eligible": o.eligible, "label_tag": o.label_tag,
        }
        for o in rows
    ]


@router.post("/resolver-match")
def run_resolver_match(payload: schemas.ResolverMatchRequest, db: Session = Depends(get_db)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == payload.issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    pscore = db.query(orm.PriorityScore).filter(orm.PriorityScore.issue_id == payload.issue_id).first()
    orgs = list_resolvers(db)
    return match_resolver(_serialize_issue(issue, pscore), orgs)


@router.post("/resolver-approve")
def approve_resolver(payload: schemas.ApprovalRequest, db: Session = Depends(get_db), user: orm.User = Depends(require_official_user)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == payload.issue_id).first()
    org = db.query(orm.ResolverOrganisation).filter(orm.ResolverOrganisation.id == payload.organisation_id).first()
    if not issue or not org:
        raise HTTPException(status_code=404, detail="Issue or Resolver Organisation not found")
    enforce_panchayat_scope(user, issue.panchayat_id)

    today = date.today().isoformat()
    if payload.decision in {"Approve", "Modify", "Reassign"}:
        issue.assigned_resolver = org.name
        issue.resolver_track = org.track
        issue.status = "In Progress"
        reason_txt = f" (Reason: {payload.override_reason})" if payload.override_reason else ""
        issue.timeline = (issue.timeline or []) + [
            {"stage": "Assigned", "date": today, "note": f"Panchayat {payload.decision}d {org.name} ({org.track} track){reason_txt}"},
            {"stage": "In Progress", "date": today, "note": "Field action initiated"},
        ]
        status_msg = payload.decision
    else:
        status_msg = "Rejected"
        issue.timeline = (issue.timeline or []) + [
            {"stage": "Review", "date": today, "note": f"Recommendation for {org.name} rejected by Panchayat ({payload.override_reason or 'No reason specified'})"},
        ]

    db.add(orm.ResolverAssignment(
        issue_id=issue.issue_id,
        organisation_id=org.id,
        organisation_name=org.name,
        track=org.track,
        match_score=90.0,
        approval_status=status_msg,
        approved_by=user.display_name,
        override_reason=payload.override_reason,
    ))
    record_audit_log(
        db,
        actor_role=user.role_name,
        action=f"RESOLVER_{status_msg.upper()}",
        panchayat_id=issue.panchayat_id,
        target_id=issue.issue_id,
        details=f"Assigned: {org.name} | Reason: {payload.override_reason or payload.notes or 'Standard AI match'}",
        actor_user_id=user.id,
    )
    db.commit()
    return {"status": status_msg, "issue_id": issue.issue_id, "assigned_resolver": issue.assigned_resolver, "issue_status": issue.status}


@router.post("/evidence")
def submit_evidence(payload: schemas.EvidenceSubmitRequest, db: Session = Depends(get_db)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == payload.issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    validate_upload_filename(payload.before_photo_ref)
    if payload.after_photo_ref:
        validate_upload_filename(payload.after_photo_ref)

    analysis = calculate_evidence_confidence(
        {"issue_id": issue.issue_id, "latitude": issue.latitude, "longitude": issue.longitude},
        has_before=bool(payload.before_photo_ref),
        has_after=bool(payload.after_photo_ref),
        has_gps=True,
        has_timestamp=True,
        before_filename=payload.before_photo_ref,
        after_filename=payload.after_photo_ref,
        gps_lat=payload.gps_lat,
        gps_lng=payload.gps_lng,
    )

    ev = db.query(orm.IssueEvidence).filter(orm.IssueEvidence.issue_id == issue.issue_id).first()
    today = date.today().isoformat()
    if ev:
        ev.before_photo_ref = payload.before_photo_ref
        ev.after_photo_ref = payload.after_photo_ref
        ev.ai_confidence_score = analysis["evidence_confidence"]
        ev.checks_summary = analysis["checks"]
        ev.captured_timestamp = payload.captured_timestamp or f"{today}T14:20:00"
    else:
        ev = orm.IssueEvidence(
            issue_id=issue.issue_id,
            before_photo_ref=payload.before_photo_ref,
            after_photo_ref=payload.after_photo_ref,
            image_hash=analysis["image_hash"],
            gps_lat=payload.gps_lat or issue.latitude,
            gps_lng=payload.gps_lng or issue.longitude,
            captured_timestamp=payload.captured_timestamp or f"{today}T14:20:00",
            ai_confidence_score=analysis["evidence_confidence"],
            checks_summary=analysis["checks"],
            data_type="synthetic",
        )
        db.add(ev)

    issue.status = "Under Review"
    issue.timeline = (issue.timeline or []) + [
        {"stage": "Verification", "date": today, "note": f"Before/after evidence submitted (AI Confidence: {analysis['evidence_confidence']}%)"},
    ]
    db.commit()
    return analysis


@router.post("/evidence/analyse")
def analyse_evidence(payload: schemas.EvidenceAnalyseRequest, db: Session = Depends(get_db)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == payload.issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    return calculate_evidence_confidence(
        {"issue_id": issue.issue_id, "latitude": issue.latitude, "longitude": issue.longitude},
        has_before=payload.has_before,
        has_after=payload.has_after,
        has_gps=payload.has_gps,
        has_timestamp=payload.has_timestamp,
        duplicate_hash_detected=payload.duplicate_hash_detected,
        before_filename=payload.before_filename,
        after_filename=payload.after_filename,
    )


@router.post("/verification")
def verify_resolution(payload: schemas.VerificationRequest, db: Session = Depends(get_db), user: orm.User = Depends(require_official_user)):
    issue = db.query(orm.Issue).filter(orm.Issue.issue_id == payload.issue_id).first()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    enforce_panchayat_scope(user, issue.panchayat_id)
    ev = db.query(orm.IssueEvidence).filter(orm.IssueEvidence.issue_id == payload.issue_id).first()
    conf = ev.ai_confidence_score if ev else 91.0

    today = date.today().isoformat()
    if payload.approved:
        issue.status = "Resolved"
        issue.days_pending = 0
        issue.timeline = (issue.timeline or []) + [
            {"stage": "Resolved", "date": today, "note": f"Verified by {payload.official_name}"},
        ]
    else:
        issue.status = "In Progress"
        issue.timeline = (issue.timeline or []) + [
            {"stage": "Re-opened", "date": today, "note": f"Verification returned for rework by {payload.official_name}"},
        ]

    db.add(orm.Verification(
        issue_id=issue.issue_id,
        ai_confidence=conf,
        verified_by_official=payload.approved,
        official_name=payload.official_name,
        remarks=payload.remarks or "Official review completed",
    ))
    db.add(orm.PanchayatAction(
        panchayat_id=issue.panchayat_id,
        issue_id=issue.issue_id,
        action_type="Resolution Verified" if payload.approved else "Rework Requested",
        actor_role=user.role_name,
        notes=payload.remarks,
    ))
    record_audit_log(
        db,
        actor_role=user.role_name,
        action="ISSUE_VERIFIED" if payload.approved else "ISSUE_REWORK",
        panchayat_id=issue.panchayat_id,
        target_id=issue.issue_id,
        actor_user_id=user.id,
    )
    db.commit()
    return {"issue_id": issue.issue_id, "status": issue.status, "verified": payload.approved, "ai_confidence": conf}


@router.get("/dashboard")
def get_dashboard(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    gp = db.query(orm.Panchayat).filter(orm.Panchayat.id == panchayat_id).first()
    if not gp:
        raise HTTPException(status_code=404, detail="Panchayat not found")

    works = [_serialize_work(w) for w in db.query(orm.GovernmentWork).filter(orm.GovernmentWork.panchayat_id == panchayat_id).all()]
    issues = _load_issues_enriched(db, panchayat_id=panchayat_id)
    clusters = detect_recurring_problems(issues, eps_meters=160.0, min_samples=3)
    preds = predict_risk(panchayat_id, issues, clusters)
    imd = load_imd_weather_normals()

    open_issues = sum(1 for i in issues if i["status"] != "Resolved")
    resolved_issues = sum(1 for i in issues if i["status"] == "Resolved")
    high_priority = sum(1 for i in issues if i["priority_band"] in {"HIGH", "CRITICAL"} and i["status"] != "Resolved")
    work_values = [float(w["estimated_value_inr"]) for w in works if w["estimated_value_inr"] is not None]
    total_work_value = sum(work_values) if work_values else None

    # Average resolution days for synthetic resolved data
    resolved_list = [i for i in issues if i["status"] == "Resolved"]
    avg_res_days = round(sum(max(3, (hash(i["issue_id"]) % 9) + 2) for i in resolved_list) / len(resolved_list), 1) if resolved_list else None

    # Category counts & Work category counts
    cat_counts: dict[str, int] = {}
    for i in issues:
        cat_counts[i["category"]] = cat_counts.get(i["category"], 0) + 1
    cat_dist = [{"name": k, "value": v} for k, v in sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)]

    work_cat_counts: dict[str, int] = {}
    for w in works:
        work_cat_counts[w["category"]] = work_cat_counts.get(w["category"], 0) + 1
    dev_activity = [
        {"category": k, "count": v, "percentage": round((v / len(works)) * 100, 1) if works else 0}
        for k, v in sorted(work_cat_counts.items(), key=lambda x: x[1], reverse=True)
    ]

    # Monthly trend combining synthetic reports + real IMD rainfall
    month_order = ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    rain_map = {m["month"]: m["rainfall_mm"] for m in imd["monthly_normals"]}
    monthly_series = []
    for m in month_order:
        m_num = {"Jun": "06", "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11"}[m]
        m_items = [i for i in issues if i["reported_date"][5:7] == m_num]
        monthly_series.append({
            "month": m,
            "Drainage": sum(1 for i in m_items if i["category"] == "Drainage"),
            "Water": sum(1 for i in m_items if i["category"] == "Water"),
            "Roads": sum(1 for i in m_items if i["category"] == "Roads"),
            "Total": len(m_items),
            "IMD_Rainfall_mm": rain_map.get(m, 0),
        })

    ward_counts = []
    for wn in range(1, (gp.ward_count or 9) + 1):
        lbl = f"Ward {wn}"
        w_items = [i for i in issues if i["ward_label"] == lbl]
        ward_counts.append({"ward": lbl, "count": len(w_items)})

    return {
        "panchayat": _serialize_panchayat(gp),
        "kpis": {
            "population_2011": gp.population_2011,
            "wards": gp.ward_count,
            "government_works": len(works),
            "total_work_value_inr": total_work_value,
            "open_issues": open_issues,
            "resolved_issues": resolved_issues,
            "high_priority": high_priority,
            "recurring_problems": len(clusters),
            "risk_hotspots": sum(1 for c in clusters if c["recurrence_level"] in {"HIGH", "MEDIUM"}),
            "avg_resolution_days_synthetic": avg_res_days,
        },
        "category_distribution": cat_dist,
        "development_activity": dev_activity,
        "monthly_trends": monthly_series,
        "ward_distribution": ward_counts,
        "top_clusters": clusters[:4],
        "top_predictions": preds[:3],
        "ai_insights": [
            {
                "title": "Monsoon & Drainage Correlation",
                "text": f"Drainage clusters in {clusters[0]['ward_label'] if clusters else 'Ward 3'} overlap with IMD Northeast Monsoon peak (Oct 300.3mm / Nov 373.6mm).",
                "badge": "CIVICNEXUS AI ANALYSIS",
            },
            {
                "title": "Development Activity Alignment",
                "text": (
                    f"{dev_activity[0]['category']} accounts for {dev_activity[0]['percentage']}% of tracked works; "
                    f"review overlap with {cat_dist[0]['name'] if cat_dist else 'Drainage'} citizen issues."
                    if dev_activity
                    else "Official works baseline awaiting upload."
                ),
                "badge": "CIVICNEXUS ANALYSIS",
            },
        ],
    }


@router.get("/reports/village-priority")
def get_village_priority_report(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    gp = db.query(orm.Panchayat).filter(orm.Panchayat.id == panchayat_id).first()
    if not gp:
        raise HTTPException(status_code=404, detail="Panchayat not found")
    sources = [
        {
            "id": s.id, "source_name": s.source_name, "source_type": s.source_type,
            "reference_url": s.reference_url, "collection_date": s.collection_date,
            "data_categories": s.data_categories, "verification_status": s.verification_status, "notes": s.notes,
        }
        for s in db.query(orm.DataSource).all()
    ]
    works = [_serialize_work(w) for w in db.query(orm.GovernmentWork).filter(orm.GovernmentWork.panchayat_id == panchayat_id).all()]
    issues = _load_issues_enriched(db, panchayat_id=panchayat_id)
    clusters = detect_recurring_problems(issues, eps_meters=160.0, min_samples=3)
    preds = predict_risk(panchayat_id, issues, clusters)
    wards = db.query(orm.Ward).filter(orm.Ward.panchayat_id == panchayat_id).all()
    wards_list = [{"id": w.id, "ward_number": w.ward_number, "name": w.name, "center_lat": w.center_lat, "center_lng": w.center_lng, "boundary_geojson": w.boundary_geojson} for w in wards]
    gis = generate_hotspots(_serialize_panchayat(gp), wards_list, issues, clusters, works)
    return generate_village_priority_report(_serialize_panchayat(gp), sources, works, issues, clusters, gis["hotspots"], preds)


@router.get("/data-sources")
def get_data_sources(db: Session = Depends(get_db)):
    rows = db.query(orm.DataSource).all()
    return [
        {
            "id": s.id, "source_name": s.source_name, "source_type": s.source_type,
            "reference_url": s.reference_url, "collection_date": s.collection_date,
            "data_categories": s.data_categories, "verification_status": s.verification_status, "notes": s.notes,
        }
        for s in rows
    ]


@router.get("/emergency-contacts")
def get_emergency_contacts(db: Session = Depends(get_db)):
    rows = db.query(orm.EmergencyContact).all()
    return [
        {"id": c.id, "category": c.category, "name": c.name, "number": c.number, "scope": c.scope, "verified": c.verified, "notes": c.notes}
        for c in rows
    ]


@router.get("/initiatives")
def list_initiatives(panchayat_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(orm.Initiative)
    if panchayat_id:
        q = q.filter(orm.Initiative.panchayat_id == panchayat_id)
    rows = q.all()
    offers = db.query(orm.FundingOffer).all()
    return [
        {
            "id": r.id, "panchayat_id": r.panchayat_id, "title": r.title, "sector": r.sector,
            "description": r.description, "ward_label": r.ward_label, "estimated_budget_inr": r.estimated_budget_inr,
            "funding_status": r.funding_status, "support_partner": r.support_partner, "data_type": r.data_type,
            "offers": [{"organisation_name": o.organisation_name, "offer_type": o.offer_type, "status": o.status} for o in offers if o.initiative_id == r.id],
        }
        for r in rows
    ]


@router.post("/initiatives/interest")
def express_initiative_interest(payload: schemas.InitiativeInterestRequest, db: Session = Depends(get_db)):
    init = db.query(orm.Initiative).filter(orm.Initiative.id == payload.initiative_id).first()
    if not init:
        raise HTTPException(status_code=404, detail="Initiative not found")
    db.add(orm.FundingOffer(
        initiative_id=init.id,
        organisation_name=payload.organisation_name,
        offer_type=payload.offer_type,
        notes=payload.notes,
        status="Support Offer Logged (No Financial Transaction)",
    ))
    init.support_partner = payload.organisation_name
    if init.funding_status in {"Partner Required", "Funding Required"}:
        init.funding_status = "Approval Pending"
    db.commit()
    return {"status": "logged", "initiative_id": init.id, "funding_status": init.funding_status}


@router.get("/bounties")
def list_bounties(panchayat_id: str | None = None, db: Session = Depends(get_db)):
    q = db.query(orm.Bounty)
    if panchayat_id:
        q = q.filter(orm.Bounty.panchayat_id == panchayat_id)
    apps = db.query(orm.BountyApplication).all()
    return [
        {
            "id": b.id, "panchayat_id": b.panchayat_id, "title": b.title, "sector": b.sector,
            "ward_label": b.ward_label, "status": b.status, "reward_credits": b.reward_credits,
            "estimated_support_inr": b.estimated_support_inr, "partner_name": b.partner_name,
            "before_after_uploaded": b.before_after_uploaded, "verified": b.verified,
            "applications": [{"applicant_name": a.applicant_name, "skill_note": a.skill_note, "status": a.status} for a in apps if a.bounty_id == b.id],
        }
        for b in q.all()
    ]


@router.post("/bounties")
def create_bounty(payload: schemas.BountyCreateRequest, db: Session = Depends(get_db)):
    bid = f"BNT-{db.query(orm.Bounty).count() + 1:02d}"
    b = orm.Bounty(
        id=bid,
        panchayat_id=payload.panchayat_id,
        title=payload.title,
        sector=payload.sector,
        ward_label=payload.ward_label,
        status="Funding Required",
        estimated_support_inr=payload.estimated_support_inr,
    )
    db.add(b)
    db.commit()
    return {"id": bid, "status": b.status}


@router.post("/bounties/apply")
def apply_bounty(payload: schemas.BountyApplyRequest, db: Session = Depends(get_db)):
    b = db.query(orm.Bounty).filter(orm.Bounty.id == payload.bounty_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Bounty not found")
    db.add(orm.BountyApplication(bounty_id=b.id, applicant_name=payload.applicant_name, skill_note=payload.skill_note))
    db.commit()
    return {"status": "applied", "bounty_id": b.id}


@router.post("/bounties/{bounty_id}/verify")
def verify_bounty(bounty_id: str, db: Session = Depends(get_db), user: orm.User = Depends(require_official_user)):
    b = db.query(orm.Bounty).filter(orm.Bounty.id == bounty_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Bounty not found")
    enforce_panchayat_scope(user, b.panchayat_id)
    b.before_after_uploaded = True
    b.verified = True
    b.status = "Verified"
    db.add(orm.RewardLedger(bounty_id=b.id, recipient="Verified Village Contributor", credits=b.reward_credits, reason=f"Verified completion: {b.title}"))
    db.commit()
    return {"status": "Verified", "bounty_id": b.id}


@router.post("/demo/reset")
def reset_demo_database(user: orm.User = Depends(require_admin_user), db: Session = Depends(get_db)):
    res = seed_all_data(db, force_reset=True)
    ensure_governance_extensions(db)
    return res


# ---------- MERI PANCHAYAT GOVERNANCE & SLA ENDPOINTS ----------

@router.get("/gram-sabha")
def list_gram_sabha(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    rows = db.query(orm.GramSabhaMeeting).filter(orm.GramSabhaMeeting.panchayat_id == panchayat_id).order_by(orm.GramSabhaMeeting.id.desc()).all()
    return [
        {
            "id": r.id, "panchayat_id": r.panchayat_id, "title": r.title,
            "meeting_date": r.meeting_date, "venue": r.venue, "agenda": r.agenda,
            "minutes_summary": r.minutes_summary, "status": r.status, "data_type": r.data_type,
        }
        for r in rows
    ]


@router.post("/gram-sabha")
def create_gram_sabha(payload: schemas.GramSabhaCreateRequest, user: orm.User = Depends(require_official_user), db: Session = Depends(get_db)):
    enforce_panchayat_scope(user, payload.panchayat_id)
    row = orm.GramSabhaMeeting(
        panchayat_id=payload.panchayat_id,
        title=payload.title,
        meeting_date=payload.meeting_date,
        venue=payload.venue,
        agenda=payload.agenda,
        minutes_summary=payload.minutes_summary,
        status="Completed" if payload.minutes_summary else "Scheduled",
        data_type="user_submitted",
    )
    db.add(row)
    record_audit_log(db, actor_role=user.role_name, action="GRAM_SABHA_CREATED", panchayat_id=payload.panchayat_id, details=payload.title, actor_user_id=user.id)
    db.commit()
    return {"id": row.id, "status": row.status}


@router.get("/gpdp-suggestions")
def list_gpdp_suggestions(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    rows = db.query(orm.GpdpSuggestion).filter(orm.GpdpSuggestion.panchayat_id == panchayat_id).order_by(orm.GpdpSuggestion.id.desc()).all()
    return [
        {
            "id": r.id, "panchayat_id": r.panchayat_id, "ward_label": r.ward_label,
            "sector": r.sector, "title": r.title, "description": r.description,
            "status": r.status, "created_at": r.created_at,
        }
        for r in rows
    ]


@router.post("/gpdp-suggestions")
def create_gpdp_suggestion(payload: schemas.GpdpSuggestionCreateRequest, user: orm.User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    row = orm.GpdpSuggestion(
        panchayat_id=payload.panchayat_id,
        ward_label=payload.ward_label,
        sector=payload.sector,
        title=payload.title,
        description=payload.description,
        submitted_by_user_id=user.id if user else None,
        status="Submitted",
        created_at=date.today().isoformat(),
    )
    db.add(row)
    db.commit()
    return {"id": row.id, "status": row.status}


@router.get("/announcements")
def list_announcements(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    rows = db.query(orm.Announcement).filter(orm.Announcement.panchayat_id == panchayat_id).order_by(orm.Announcement.id.desc()).all()
    return [
        {"id": r.id, "panchayat_id": r.panchayat_id, "title": r.title, "category": r.category, "body": r.body, "published_date": r.published_date, "data_type": r.data_type}
        for r in rows
    ]


@router.post("/announcements")
def create_announcement(payload: schemas.AnnouncementCreateRequest, user: orm.User = Depends(require_official_user), db: Session = Depends(get_db)):
    enforce_panchayat_scope(user, payload.panchayat_id)
    row = orm.Announcement(
        panchayat_id=payload.panchayat_id,
        title=payload.title,
        category=payload.category,
        body=payload.body,
        published_date=date.today().isoformat(),
        data_type="user_submitted",
    )
    db.add(row)
    db.commit()
    return {"id": row.id}


@router.get("/assets")
def list_assets(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    rows = db.query(orm.PanchayatAsset).filter(orm.PanchayatAsset.panchayat_id == panchayat_id).all()
    return [
        {"id": r.id, "panchayat_id": r.panchayat_id, "asset_name": r.asset_name, "asset_type": r.asset_type, "ward_label": r.ward_label, "condition": r.condition, "data_type": r.data_type}
        for r in rows
    ]


@router.get("/works/{work_id}/feedback")
def list_work_feedback(work_id: str, db: Session = Depends(get_db)):
    rows = db.query(orm.WorkFeedback).filter(orm.WorkFeedback.work_id == work_id).order_by(orm.WorkFeedback.id.desc()).all()
    return [{"id": r.id, "rating": r.rating, "comment": r.comment, "created_at": r.created_at} for r in rows]


@router.post("/works/{work_id}/feedback")
def submit_work_feedback(work_id: str, payload: schemas.WorkFeedbackCreateRequest, user: orm.User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    wk = db.query(orm.GovernmentWork).filter(orm.GovernmentWork.work_id == work_id).first()
    if not wk:
        raise HTTPException(status_code=404, detail="Work not found.")
    row = orm.WorkFeedback(
        work_id=work_id,
        panchayat_id=wk.panchayat_id,
        user_id=user.id if user else None,
        rating=payload.rating,
        comment=payload.comment,
        created_at=date.today().isoformat(),
    )
    db.add(row)
    db.commit()
    return {"id": row.id, "status": "feedback_recorded"}


@router.get("/sla-summary")
def get_sla_summary(panchayat_id: str = Query(default="gp-moulivakkam"), db: Session = Depends(get_db)):
    issues = db.query(orm.Issue).filter(orm.Issue.panchayat_id == panchayat_id, orm.Issue.status != "Resolved").all()
    overdue = [i for i in issues if (i.days_pending or 0) * 24 > (i.sla_hours or 72)]
    return {
        "panchayat_id": panchayat_id,
        "active_issues": len(issues),
        "overdue_sla_count": len(overdue),
        "overdue_issues": [
            {"issue_id": i.issue_id, "category": i.category, "ward_label": i.ward_label, "days_pending": i.days_pending, "sla_hours": i.sla_hours}
            for i in overdue[:15]
        ],
    }


# ---------- DECISIONLAB ENDPOINTS ----------

@router.get("/decisionlab/scenarios")
def list_decisionlab_scenarios():
    return PRESET_SCENARIOS


@router.get("/decisionlab/scenarios/{scenario_id}")
def get_decisionlab_scenario(scenario_id: str):
    for s in PRESET_SCENARIOS:
        if s["id"] == scenario_id:
            return s
    raise HTTPException(status_code=404, detail="Scenario not found")


@router.post("/decisionlab/simulate")
def run_decisionlab_simulation(payload: schemas.DecisionLabSimulateRequest, db: Session = Depends(get_db)):
    open_cnt = (
        db.query(orm.Issue)
        .filter(orm.Issue.panchayat_id == payload.panchayat_id, orm.Issue.category == payload.category, orm.Issue.status != "Resolved")
        .count()
    )
    return simulate_decision_lab(
        panchayat_id=payload.panchayat_id,
        category=payload.category,
        ward_label=payload.ward_label,
        budget_inr=payload.budget_inr,
        workforce_count=payload.workforce_count,
        implementation_days=payload.implementation_days,
        baseline_open_count=open_cnt,
    )

