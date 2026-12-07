import json
from datetime import date
from pathlib import Path
from sqlalchemy.orm import Session

from backend.models import orm
from backend.ingestion.lgd_loader import load_lgd_panchayats, build_ward_boundaries
from backend.ingestion.egramswaraj_loader import load_egramswaraj_works
from backend.ingestion.synthetic_generator import generate_synthetic_issues
from backend.ai.classifier import classify_problem
from backend.ai.priority import calculate_priority
from backend.ai.recurrence import detect_recurring_problems
from backend.ai.prediction import predict_risk
from backend.services.security import ALL_ROLES, hash_password

BASE_DIR = Path(__file__).resolve().parent.parent.parent
METADATA_DIR = BASE_DIR / "data" / "metadata"


ORGANISATIONS_SEED = [
    {"id": "org-sanitation", "name": "Panchayat Sanitation & Drainage Wing", "category_type": "Panchayat", "track": "STATUTORY",
     "expertise": ["Drainage", "Sanitation", "Waste"], "geographic_coverage": "All Wards (Kundrathur Block)", "past_success": 0.87, "response_speed": 0.86, "capacity": 0.88, "label_tag": "Official Panchayat Body"},
    {"id": "org-water", "name": "TWAD & Panchayat Water Supply Wing", "category_type": "Government Department", "track": "STATUTORY",
     "expertise": ["Water"], "geographic_coverage": "All Wards (Kundrathur Block)", "past_success": 0.84, "response_speed": 0.82, "capacity": 0.85, "label_tag": "Official Government Dept"},
    {"id": "org-pwd", "name": "Panchayat Engineering & Rural Roads Wing", "category_type": "Government Department", "track": "STATUTORY",
     "expertise": ["Roads", "Infrastructure", "Drainage"], "geographic_coverage": "All Wards (Kundrathur Block)", "past_success": 0.80, "response_speed": 0.75, "capacity": 0.82, "label_tag": "Official Government Dept"},
    {"id": "org-elec", "name": "Panchayat Street Lighting & TANGEDCO Liaison", "category_type": "Panchayat", "track": "STATUTORY",
     "expertise": ["Street Lighting", "Infrastructure"], "geographic_coverage": "All Wards (Kundrathur Block)", "past_success": 0.86, "response_speed": 0.84, "capacity": 0.84, "label_tag": "Official Panchayat Body"},
    {"id": "org-edu-ngo", "name": "Education Support Foundation", "category_type": "NGO", "track": "SUPPORT",
     "expertise": ["Education", "Welfare"], "geographic_coverage": "Kundrathur & Kancheepuram", "past_success": 0.89, "response_speed": 0.86, "capacity": 0.88, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-women-ngo", "name": "Kancheepuram Women & Widow Welfare Trust", "category_type": "Women/Widow Welfare Organisation", "track": "SUPPORT",
     "expertise": ["Welfare", "Livelihood"], "geographic_coverage": "Kancheepuram District", "past_success": 0.85, "response_speed": 0.78, "capacity": 0.82, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-child-ngo", "name": "Child Welfare & Learning Support Collective", "category_type": "Child Welfare Organisation", "track": "SUPPORT",
     "expertise": ["Education", "Health", "Welfare"], "geographic_coverage": "Kundrathur Block", "past_success": 0.84, "response_speed": 0.80, "capacity": 0.78, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-csr-infra", "name": "Chennai Corridor CSR Rural Initiative", "category_type": "CSR Partner", "track": "SUPPORT",
     "expertise": ["Livelihood", "Education", "Infrastructure", "Sanitation"], "geographic_coverage": "Kancheepuram District", "past_success": 0.81, "response_speed": 0.72, "capacity": 0.86, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-community", "name": "Village Youth & Community Volunteers", "category_type": "Community Partner", "track": "SUPPORT",
     "expertise": ["Waste", "Sanitation", "Livelihood"], "geographic_coverage": "All Wards (Local)", "past_success": 0.79, "response_speed": 0.88, "capacity": 0.80, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-charity-aid", "name": "Kancheepuram Grama Seva Charity", "category_type": "Charity", "track": "SUPPORT",
     "expertise": ["Education", "Health", "Welfare"], "geographic_coverage": "Kundrathur & Kancheepuram", "past_success": 0.83, "response_speed": 0.79, "capacity": 0.82, "label_tag": "PROTOTYPE ORGANISATION"},
    {"id": "org-emerg-108", "name": "108 Emergency Ambulance & Trauma Response", "category_type": "Government Department", "track": "EMERGENCY",
     "expertise": ["Health", "Public Safety"], "geographic_coverage": "Tamil Nadu Statewide", "past_success": 0.96, "response_speed": 0.99, "capacity": 0.95, "label_tag": "Verified Emergency Service"},
    {"id": "org-emerg-fire", "name": "Tamil Nadu Fire & Rescue — Kundrathur", "category_type": "Government Department", "track": "EMERGENCY",
     "expertise": ["Public Safety"], "geographic_coverage": "Kundrathur & Kancheepuram", "past_success": 0.95, "response_speed": 0.98, "capacity": 0.95, "label_tag": "Verified Emergency Service"},
]

EMERGENCY_CONTACTS_SEED = [
    {"category": "Ambulance", "name": "National / State Emergency Ambulance", "number": "108", "scope": "Tamil Nadu 24x7 Verified Emergency", "verified": True, "notes": "Bypasses AI resolver queue immediately."},
    {"category": "Police", "name": "Emergency Police Control Room", "number": "112 / 100", "scope": "Kundrathur Police Jurisdiction", "verified": True, "notes": "Immediate dispatch for safety threats."},
    {"category": "Fire", "name": "Fire & Rescue Services", "number": "101", "scope": "Kundrathur / Sriperumbudur Station", "verified": True, "notes": "Fire, live-wire, and rescue emergencies."},
    {"category": "Welfare Contacts", "name": "Women Helpline & Childline", "number": "181 / 1098", "scope": "National Statutory Helplines", "verified": True, "notes": "Protected confidential response."},
    {"category": "Hospital", "name": "Kundrathur Government Primary Health Centre", "number": "Reference Portal (See TN Health Directory)", "scope": "Kundrathur Block", "verified": True, "notes": "Verify local extension via District Health Portal."},
    {"category": "Panchayat Office", "name": "Moulivakkam / Salamangalam Gram Panchayat Office", "number": "Official Block Directory (Kundrathur Code 6484)", "scope": "Moulivakkam & Salamangalam", "verified": True, "notes": "Mon–Sat 10:00 AM – 5:00 PM."},
    {"category": "Government Departments", "name": "Block Development Office (BDO), Kundrathur", "number": "https://kancheepuram.nic.in/", "scope": "Kancheepuram District Rural Development", "verified": True, "notes": "Official District Portal Contact Directory."},
]

INITIATIVES_SEED = [
    {"id": "INIT-01", "panchayat_id": "gp-moulivakkam", "title": "Government School Sanitation & Handwash Upgrade", "sector": "Sanitation Support",
     "description": "Renovate drinking water taps and handwash stations at Government School precinct (Ward 4).", "ward_label": "Ward 4",
     "estimated_budget_inr": 185000, "funding_status": "Partner Required", "support_partner": None},
    {"id": "INIT-02", "panchayat_id": "gp-moulivakkam", "title": "First-Gen Student Digital & Textbook Kit Support", "sector": "Education Support",
     "description": "Provide textbooks, exam prep kits, and evening study room lighting for 35 school students.", "ward_label": "Ward 4",
     "estimated_budget_inr": 65000, "funding_status": "Funded", "support_partner": "Education Support Foundation"},
    {"id": "INIT-03", "panchayat_id": "gp-salamangalam", "title": "Women SHG Tailoring & Digital Livelihood Unit", "sector": "Livelihood Support",
     "description": "Equip local women self-help group centre in Salamangalam Colony with sewing & billing training.", "ward_label": "Ward 3",
     "estimated_budget_inr": 140000, "funding_status": "Funding Required", "support_partner": "Kancheepuram Women & Widow Welfare Trust"},
    {"id": "INIT-04", "panchayat_id": "gp-salamangalam", "title": "Sirumathur Pedestrian Culvert & Pathway Repair", "sector": "Community Infrastructure",
     "description": "Strengthen 250m school access pathway linking Sirumathur habitation to main bus stop.", "ward_label": "Ward 5",
     "estimated_budget_inr": 240000, "funding_status": "Approval Pending", "support_partner": None},
]

BOUNTIES_SEED = [
    {"id": "BNT-01", "panchayat_id": "gp-moulivakkam", "title": "Pre-Monsoon School Approach Drain Silt Clearing", "sector": "Drainage", "ward_label": "Ward 3", "status": "Active", "reward_credits": 250, "estimated_support_inr": 25000, "partner_name": "Chennai Corridor CSR Rural Initiative", "before_after_uploaded": False, "verified": False},
    {"id": "BNT-02", "panchayat_id": "gp-moulivakkam", "title": "Ward 6 Twin-Bin Waste Awareness Drive", "sector": "Waste", "ward_label": "Ward 6", "status": "Funding Required", "reward_credits": 150, "estimated_support_inr": 18000, "partner_name": None, "before_after_uploaded": False, "verified": False},
    {"id": "BNT-03", "panchayat_id": "gp-salamangalam", "title": "Salamangalam Tank Bund Clean-Up & Tree Guarding", "sector": "Sanitation", "ward_label": "Ward 1", "status": "Completed", "reward_credits": 200, "estimated_support_inr": 20000, "partner_name": "Village Youth & Community Volunteers", "before_after_uploaded": True, "verified": True},
]


def seed_all_data(db: Session, force_reset: bool = False) -> dict:
    if force_reset:
        for model in [
            orm.Verification, orm.ResolverAssignment, orm.IssueEvidence, orm.PriorityScore,
            orm.IssueLocation, orm.IssueCluster, orm.Prediction, orm.Issue,
            orm.PanchayatAction, orm.FundingOffer, orm.BountyApplication, orm.RewardLedger,
            orm.Bounty, orm.Initiative, orm.GovernmentWork, orm.FundRecord, orm.DevelopmentPlan,
            orm.Street, orm.Ward, orm.Village, orm.Panchayat, orm.ResolverOrganisation,
            orm.DataSource, orm.EmergencyContact, orm.User, orm.Role,
        ]:
            db.query(model).delete()
        db.commit()

    if db.query(orm.Panchayat).count() > 0:
        return {"status": "already_seeded", "issues": db.query(orm.Issue).count()}

    today = date.today().isoformat()

    # Roles & Demo Users
    for r_name in ["Citizen", "Panchayat Officer", "NGO/CSR Partner", "Administrator"]:
        db.add(orm.Role(name=r_name, description=f"{r_name} access tier"))
    db.add(orm.User(username="admin_demo", display_name="Panchayat Administrator (Demo)", role_name="Administrator", panchayat_id="gp-moulivakkam"))
    db.add(orm.User(username="officer_demo", display_name="Kundrathur Panchayat Officer (Demo)", role_name="Panchayat Officer", panchayat_id="gp-moulivakkam"))
    db.add(orm.User(username="citizen_demo", display_name="Village Citizen (Demo)", role_name="Citizen", panchayat_id="gp-moulivakkam"))

    # Data Sources Metadata
    with open(METADATA_DIR / "data_sources.json", "r", encoding="utf-8") as f:
        sources = json.load(f)
    for src in sources:
        db.add(orm.DataSource(**src))

    # Official LGD Panchayats + Wards + Villages
    panchayats = load_lgd_panchayats()
    all_wards_by_gp: dict[str, list[dict]] = {}
    for gp in panchayats:
        gp_fields = {k: v for k, v in gp.items() if k not in ("constituent_habitations", "ward_count_note")}
        db.add(orm.Panchayat(**gp_fields))
        for idx, hab in enumerate(gp.get("constituent_habitations", []), start=1):
            db.add(orm.Village(id=f"{gp['id']}-v{idx}", panchayat_id=gp["id"], name=hab, lgd_code=gp.get("census_2011_code")))
        wards = build_ward_boundaries(gp)
        all_wards_by_gp[gp["id"]] = wards
        for w in wards:
            db.add(orm.Ward(**w))

    # Government Works (eGramSwaraj / Tender Reference Seed)
    works = load_egramswaraj_works()
    works_by_gp: dict[str, list[dict]] = {}
    for wk in works:
        db.add(orm.GovernmentWork(**wk))
        works_by_gp.setdefault(wk["panchayat_id"], []).append(wk)

    # Fund Records (marked data_unavailable where live treasury figures are not open)
    for gp in panchayats:
        db.add(orm.FundRecord(
            panchayat_id=gp["id"],
            financial_year="2025-2026",
            scheme_name="15th Finance Commission / GPDP",
            allocated_inr=None,
            utilised_inr=None,
            source_name="eGramSwaraj Public Portal (Live Treasury Sync Pending)",
            verification_status="data_unavailable",
        ))
        db.add(orm.DevelopmentPlan(
            panchayat_id=gp["id"],
            financial_year="2025-2026",
            plan_title=f"{gp['name']} Gram Panchayat Development Plan (GPDP)",
            focus_sector="PAI Theme 8 — Good Governance & Sanitation",
            source_name="eGramSwaraj GPDP Reference",
            verification_status="portal_reference_template",
        ))

    # Organisations & Contacts & Initiatives & Bounties
    for o in ORGANISATIONS_SEED:
        db.add(orm.ResolverOrganisation(**o))
    for ec in EMERGENCY_CONTACTS_SEED:
        db.add(orm.EmergencyContact(**ec))
    for init in INITIATIVES_SEED:
        db.add(orm.Initiative(**init))
    for b in BOUNTIES_SEED:
        db.add(orm.Bounty(**b))

    # 380 Synthetic Complaints + AI Classification + Priority + Clusters + Predictions
    raw_issues = generate_synthetic_issues(total_per_panchayat=190, seed_val=2026)

    # Precompute category-ward counts to set recurrence/frequency signals cleanly
    cat_ward_counts: dict[tuple[str, str, str], int] = {}
    for it in raw_issues:
        key = (it["panchayat_id"], it["category"], it["ward_label"])
        cat_ward_counts[key] = cat_ward_counts.get(key, 0) + 1

    enriched_by_gp: dict[str, list[dict]] = {}
    for it in raw_issues:
        clf = classify_problem(it["description"], it["category"])
        cnt = cat_ward_counts[(it["panchayat_id"], it["category"], it["ward_label"])]
        rec_factor = min(1.0, cnt / 10.0)
        freq_factor = min(1.0, cnt / 12.0)

        prio = calculate_priority(
            severity=it["severity"],
            people_affected=it["people_affected"],
            vulnerability=it["vulnerability"],
            safety_risk=it["safety_risk"],
            recurrence=rec_factor,
            days_pending=it["days_pending"],
            frequency=freq_factor,
        )

        timeline = [
            {"stage": "Submitted", "date": it["reported_date"], "note": "Synthetic prototype grievance logged"},
            {"stage": "AI Analysed", "date": it["reported_date"], "note": f"Classified as {clf['ai_classification']}"},
            {"stage": "Prioritised", "date": it["reported_date"], "note": f"Priority Score: {prio['score']} ({prio['band']})"},
        ]
        if it["status"] in {"In Progress", "Resolved"}:
            timeline.append({"stage": "Assigned", "date": it["reported_date"], "note": "Routed with Panchayat approval"})
            timeline.append({"stage": "In Progress", "date": it["reported_date"], "note": "Field work initiated"})
        if it["status"] == "Resolved":
            timeline.append({"stage": "Verification", "date": it["reported_date"], "note": "Before/After evidence scored"})
            timeline.append({"stage": "Resolved", "date": it["reported_date"], "note": "Verified by Panchayat official"})

        issue_obj = orm.Issue(
            issue_id=it["issue_id"],
            panchayat_id=it["panchayat_id"],
            ward_id=it["ward_id"],
            ward_label=it["ward_label"],
            category=it["category"],
            ai_classification=clf["ai_classification"],
            description=it["description"],
            language=it["language"],
            location_text=it["location_text"],
            latitude=it["latitude"],
            longitude=it["longitude"],
            reported_date=it["reported_date"],
            severity=it["severity"],
            people_affected=it["people_affected"],
            vulnerability=it["vulnerability"],
            safety_risk=it["safety_risk"],
            recurrence_factor=rec_factor,
            frequency_factor=freq_factor,
            days_pending=it["days_pending"],
            status=it["status"],
            is_sensitive=it["is_sensitive"],
            data_type="synthetic",
            source_name="CIVICNEXUS Synthetic Complaint Dataset",
            verification_status="synthetic",
            timeline=timeline,
        )
        db.add(issue_obj)
        db.add(orm.IssueLocation(
            issue_id=it["issue_id"],
            panchayat_id=it["panchayat_id"],
            latitude=it["latitude"],
            longitude=it["longitude"],
            wkt_point=f"POINT({it['longitude']} {it['latitude']})",
        ))
        db.add(orm.PriorityScore(
            issue_id=it["issue_id"],
            score=prio["score"],
            band=prio["band"],
            explanation=prio["explanation"],
        ))
        if it["status"] in {"In Progress", "Resolved"}:
            db.add(orm.IssueEvidence(
                issue_id=it["issue_id"],
                before_photo_ref=f"{it['issue_id']}_before.jpg",
                after_photo_ref=f"{it['issue_id']}_after.jpg" if it["status"] == "Resolved" else None,
                gps_lat=it["latitude"],
                gps_lng=it["longitude"],
                captured_timestamp=f"{it['reported_date']}T10:30:00",
                ai_confidence_score=91.0 if it["status"] == "Resolved" else 48.0,
                checks_summary={"before_after": it["status"] == "Resolved", "gps": True, "timestamp": True},
                data_type="synthetic",
            ))

        enriched_by_gp.setdefault(it["panchayat_id"], []).append({
            **it,
            "priority_score": prio["score"],
            "priority_band": prio["band"],
        })

    # DBSCAN Recurring Clusters & Predictive Risk per Panchayat
    all_clusters = []
    for gp in panchayats:
        gp_issues = enriched_by_gp.get(gp["id"], [])
        clusters = detect_recurring_problems(gp_issues, eps_meters=160.0, min_samples=3)
        for idx, cl in enumerate(clusters, start=1):
            cid = f"{gp['id'][-4:].upper()}-CL-{idx:02d}"
            cl["cluster_id"] = cid
            db.add(orm.IssueCluster(
                cluster_id=cid,
                panchayat_id=gp["id"],
                ward_label=cl["ward_label"],
                category=cl["category"],
                report_count=cl["report_count"],
                avg_priority_score=cl["avg_priority_score"],
                recurrence_level=cl["recurrence_level"],
                centroid_lat=cl["centroid_lat"],
                centroid_lng=cl["centroid_lng"],
                radius_meters=cl["radius_meters"],
                first_reported=cl["first_reported"],
                last_reported=cl["last_reported"],
                recommended_action=cl["recommended_action"],
            ))
            all_clusters.append(cl)

        preds = predict_risk(gp["id"], gp_issues, clusters)
        for pr in preds:
            db.add(orm.Prediction(
                prediction_id=pr["prediction_id"],
                panchayat_id=gp["id"],
                ward_label=pr["ward_label"],
                category=pr["category"],
                estimated_risk=pr["estimated_risk"],
                confidence_pct=pr["confidence_pct"],
                expected_period=pr["expected_period"],
                reason=pr["reason"],
                weather_factor=pr["weather_factor"],
                historical_series=pr["historical_series"],
                forecast_series=pr["forecast_series"],
            ))

    db.commit()
    return {
        "status": "seeded",
        "panchayats": len(panchayats),
        "issues": len(raw_issues),
        "clusters": len(all_clusters),
        "seeded_on": today,
    }


def ensure_governance_extensions(db: Session) -> None:
    """Non-destructive additive seeding for 9 roles, hashed demo accounts, Charity org, Gram Sabha, Announcements, and Assets."""
    today = date.today().isoformat()

    for r_name in ALL_ROLES:
        if not db.query(orm.Role).filter(orm.Role.name == r_name).first():
            db.add(orm.Role(name=r_name, description=f"{r_name} access tier"))

    # Add Charity org if missing
    if not db.query(orm.ResolverOrganisation).filter(orm.ResolverOrganisation.id == "org-charity-aid").first():
        db.add(orm.ResolverOrganisation(
            id="org-charity-aid",
            name="Kancheepuram Grama Seva Charity",
            category_type="Charity",
            track="SUPPORT",
            expertise=["Education", "Health", "Welfare"],
            geographic_coverage="Kundrathur & Kancheepuram",
            past_success=0.83,
            response_speed=0.79,
            capacity=0.82,
            label_tag="PROTOTYPE ORGANISATION",
        ))

    # Ensure demo accounts have hashed passwords & mobile numbers
    default_pw = hash_password("CivicDemo@2026")
    demo_users = [
        ("superadmin_demo", "Super Admin (Demo)", "9000000001", "Super Admin", "gp-moulivakkam", "State Governance Cell"),
        ("panchayat_admin_demo", "Panchayat Admin — Moulivakkam", "9000000002", "Panchayat Admin", "gp-moulivakkam", "Moulivakkam GP"),
        ("official_demo", "Panchayat Official — Kundrathur", "9000000003", "Panchayat Official", "gp-moulivakkam", "Sanitation & Works"),
        ("dept_demo", "TWAD Water Dept Resolver", "9000000004", "Government Department / Resolver", "gp-moulivakkam", "TWAD & Panchayat Water Supply Wing"),
        ("ngo_demo", "Education Support Foundation", "9000000005", "NGO / CSR Partner", "gp-moulivakkam", "Education Support Foundation"),
        ("citizen_demo", "Meena Kumari (Citizen Demo)", "9000000006", "Citizen", "gp-moulivakkam", None),
        ("salamangalam_admin", "Panchayat Admin — Salamangalam", "9000000007", "Panchayat Admin", "gp-salamangalam", "Salamangalam GP"),
    ]
    for uname, dname, mob, role, gp_id, dept in demo_users:
        existing = db.query(orm.User).filter(orm.User.username == uname).first()
        if not existing:
            db.add(orm.User(
                username=uname,
                display_name=dname,
                mobile_number=mob,
                password_hash=default_pw,
                role_name=role,
                panchayat_id=gp_id,
                department_or_org=dept,
                approval_status="Approved",
                preferred_language="en",
                is_active=True,
                created_at=today,
            ))
        elif not existing.password_hash:
            existing.password_hash = default_pw
            existing.mobile_number = existing.mobile_number or mob
            existing.approval_status = "Approved"

    if db.query(orm.GramSabhaMeeting).count() == 0:
        db.add(orm.GramSabhaMeeting(
            panchayat_id="gp-moulivakkam",
            title="Special Pre-Monsoon Gram Sabha — Drainage & GPDP Review",
            meeting_date="2026-12-15",
            venue="Moulivakkam Panchayat Community Hall",
            agenda="1. Ward 3 school-zone drainage desilting\n2. 15th FC tied-grant works review\n3. Citizen GPDP suggestions",
            minutes_summary="Scheduled — minutes will be published after session.",
            status="Scheduled",
            data_type="synthetic",
        ))
        db.add(orm.GramSabhaMeeting(
            panchayat_id="gp-salamangalam",
            title="Salamangalam Quarterly Gram Sabha & Water Audit",
            meeting_date="2026-11-20",
            venue="Salamangalam Gram Panchayat Office",
            agenda="1. Drinking water valve maintenance\n2. Sirumathur approach road status\n3. Social audit verification",
            minutes_summary="Resolved to prioritize Ward 3 drainage desilting and Sirumathur road patching under MGNREGS convergence.",
            status="Completed",
            data_type="synthetic",
        ))

    if db.query(orm.Announcement).count() == 0:
        db.add(orm.Announcement(
            panchayat_id="gp-moulivakkam",
            title="Northeast Monsoon Storm-Drain Readiness Notice",
            category="Public Advisory",
            body="Residents in Ward 3 and Ward 1 are requested to avoid dumping plastic waste into storm drains and report blockages via CIVICNEXUS.",
            published_date=today,
            data_type="synthetic",
        ))
        db.add(orm.Announcement(
            panchayat_id="gp-salamangalam",
            title="GPDP Citizen Suggestion Window Open (2026-27)",
            category="GPDP Notice",
            body="Citizens of Salamangalam, Nariyambakkam, and Sirumathur may submit priority development suggestions for the upcoming Gram Sabha.",
            published_date=today,
            data_type="synthetic",
        ))

    if db.query(orm.PanchayatAsset).count() == 0:
        for gp_id, name, atype, ward, cond in [
            ("gp-moulivakkam", "Overhead Water Tank (60,000L)", "Water Asset", "Ward 1", "Needs Valve Inspection"),
            ("gp-moulivakkam", "Panchayat Union Primary School", "Education Asset", "Ward 4", "Functional"),
            ("gp-moulivakkam", "Storm Water Main Culvert", "Drainage Asset", "Ward 3", "Needs Desilting"),
            ("gp-salamangalam", "Salamangalam Community Hall", "Public Building", "Ward 2", "Functional"),
            ("gp-salamangalam", "Sirumathur Drinking Water Borewell", "Water Asset", "Ward 5", "Functional"),
        ]:
            db.add(orm.PanchayatAsset(
                panchayat_id=gp_id, asset_name=name, asset_type=atype, ward_label=ward, condition=cond, data_type="synthetic"
            ))

    db.commit()

