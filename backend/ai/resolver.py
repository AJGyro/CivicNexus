# Section 15 & 16: Policy-driven Three-Track Resolver Matching
# Match Score = 0.30*CategoryFit + 0.20*GeographicCoverage + 0.20*PastSuccess + 0.15*ResponseSpeed + 0.10*Capacity + 0.05*Consent

EMERGENCY_KEYWORDS = ["fire", "ambulance", "medical emergency", "live wire", "sparking", "collapse", "flood rescue", "accident"]
STATUTORY_CATEGORIES = {"Drainage", "Roads", "Water", "Sanitation", "Waste", "Street Lighting", "Infrastructure"}
SUPPORT_CATEGORIES = {"Education", "Welfare", "Livelihood", "Health"}


def determine_policy_track(issue: dict) -> str:
    desc = (issue.get("description") or "").lower()
    cat = issue.get("category") or "Other"
    if cat == "Public Safety" or any(kw in desc for kw in EMERGENCY_KEYWORDS):
        return "EMERGENCY"
    if cat in STATUTORY_CATEGORIES:
        return "STATUTORY"
    if cat in SUPPORT_CATEGORIES:
        return "SUPPORT"
    return "STATUTORY"


def match_resolver(issue: dict, organisations: list[dict]) -> dict:
    """Recommends eligible & verified resolvers while strictly preserving Panchayat approval authority."""
    track = determine_policy_track(issue)
    cat = issue.get("category", "Other")

    # Emergency bypasses standard NGO/queue matching and shows emergency services immediately
    if track == "EMERGENCY":
        emerg = [o for o in organisations if o["track"] == "EMERGENCY" and o.get("eligible", True)]
        ranked = []
        for o in emerg:
            ranked.append({
                "organisation_id": o["id"],
                "organisation_name": o["name"],
                "category_type": o["category_type"],
                "track": "EMERGENCY",
                "match_score": 96.0,
                "estimated_response_category": "Immediate (< 2 hours)",
                "scoring_factors": {
                    "category_fit": 100,
                    "geographic_coverage": 95,
                    "previous_success": 95,
                    "response_speed": 99,
                    "available_capacity": 95,
                    "eligibility_authorization": 100,
                },
                "reasons": [
                    "Immediate emergency threat detected",
                    "Emergency track bypasses standard resolver queue",
                    f"Active regional coverage: {o['geographic_coverage']}",
                ],
                "approval_status": "Immediate Emergency Escalation (No NGO Delay)",
                "label_tag": o.get("label_tag", "PROTOTYPE ORGANISATION"),
            })
        return {
            "issue_id": issue["issue_id"],
            "policy_track": "EMERGENCY",
            "policy_note": "Emergency cases bypass normal AI resolver workflow and surface verified emergency contacts immediately.",
            "recommendations": ranked,
            "best_match": ranked[0] if ranked else None,
            "analysis_type": "CIVICNEXUS AI ANALYSIS",
        }

    candidates = []
    for org in organisations:
        if not org.get("eligible", True) or not org.get("consent_verified", True):
            continue
        if org["track"] == "EMERGENCY":
            continue

        expertise = org.get("expertise", [])
        cat_fit = 1.0 if cat in expertise else (0.35 if "Infrastructure" in expertise and cat in STATUTORY_CATEGORIES else 0.15)
        geo_cov = 0.95 if "All Wards" in org["geographic_coverage"] or "Kundrathur" in org["geographic_coverage"] else 0.78
        past_success = float(org.get("past_success", 0.75))
        resp_speed = float(org.get("response_speed", 0.75))
        capacity = float(org.get("capacity", 0.75))
        consent = 1.0 if org.get("consent_verified", True) else 0.0

        # Policy-driven guard: Statutory infrastructure never gets superseded by NGO-first bias
        track_bonus = 0.08 if org["track"] == track else (-0.12 if track == "STATUTORY" and org["track"] == "SUPPORT" else 0.0)

        raw = (
            0.30 * cat_fit
            + 0.20 * geo_cov
            + 0.20 * past_success
            + 0.15 * resp_speed
            + 0.10 * capacity
            + 0.05 * consent
            + track_bonus
        )
        score = round(min(99.0, max(15.0, raw * 100.0)), 1)

        reasons = []
        if cat in expertise:
            reasons.append(f"{cat} expertise verified")
        reasons.append(f"Operates in this region ({org['geographic_coverage']})")
        reasons.append("Relevant policy track" if org["track"] == track else f"Supporting capacity ({org['track']} partner)")
        if past_success >= 0.78:
            reasons.append(f"Successful similar cases ({int(past_success * 100)}% past resolution)")
        if capacity >= 0.70:
            reasons.append("Current capacity available")

        candidates.append({
            "organisation_id": org["id"],
            "organisation_name": org["name"],
            "category_type": org["category_type"],
            "track": org["track"],
            "match_score": score,
            "estimated_response_category": (
                "Statutory (24–72 hours)" if org["track"] == "STATUTORY" else "Support Partner (3–7 days)"
            ),
            "scoring_factors": {
                "category_fit": round(cat_fit * 100),
                "geographic_coverage": round(geo_cov * 100),
                "previous_success": round(past_success * 100),
                "response_speed": round(resp_speed * 100),
                "available_capacity": round(capacity * 100),
                "eligibility_authorization": round(consent * 100),
            },
            "reasons": reasons,
            "approval_status": "Awaiting Panchayat Approval",
            "label_tag": "Official Panchayat Body" if org["track"] == "STATUTORY" else org.get("label_tag", "PROTOTYPE ORGANISATION"),
        })

    candidates.sort(key=lambda c: c["match_score"], reverse=True)
    return {
        "issue_id": issue["issue_id"],
        "policy_track": track,
        "policy_note": (
            "STATUTORY TRACK: Panchayat / Government Department is primary resolver; external partners may assist only upon Panchayat approval."
            if track == "STATUTORY"
            else "SUPPORT TRACK: Welfare/education support matched to eligible NGO/CSR/Community partner; Panchayat remains informed and retains approval."
        ),
        "recommendations": candidates[:5],
        "best_match": candidates[0] if candidates else None,
        "analysis_type": "CIVICNEXUS AI ANALYSIS",
    }

