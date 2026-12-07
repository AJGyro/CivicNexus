from sqlalchemy import Column, Integer, Float, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.sql import func
from backend.database.db import Base


class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(64), unique=True, nullable=False)
    description = Column(Text, nullable=True)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False)
    display_name = Column(String(128), nullable=False)
    mobile_number = Column(String(32), unique=True, index=True, nullable=True)
    email = Column(String(128), nullable=True)
    password_hash = Column(String(256), nullable=True)
    role_name = Column(String(64), nullable=False, default="Citizen")
    panchayat_id = Column(String(64), nullable=True)
    department_or_org = Column(String(128), nullable=True)
    assigned_ward = Column(String(64), nullable=True)
    approval_status = Column(String(32), default="Approved")  # Pending | Approved | Rejected
    preferred_language = Column(String(16), default="en")
    is_active = Column(Boolean, default=True)
    created_at = Column(String(64), nullable=True)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id = Column(Integer, primary_key=True, index=True)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    role_name = Column(String(64), nullable=False)
    panchayat_id = Column(String(64), nullable=True)
    expires_at = Column(Float, nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class OtpChallenge(Base):
    __tablename__ = "otp_challenges"
    id = Column(Integer, primary_key=True, index=True)
    mobile_number = Column(String(32), index=True, nullable=False)
    purpose = Column(String(32), default="login")  # login | register | recover
    otp_hash = Column(String(128), nullable=False)
    expires_at = Column(Float, nullable=False)
    attempts_left = Column(Integer, default=5)
    verified = Column(Boolean, default=False)
    is_dev_simulated = Column(Boolean, default=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    actor_user_id = Column(Integer, nullable=True)
    actor_role = Column(String(64), nullable=False)
    panchayat_id = Column(String(64), nullable=True)
    action = Column(String(128), nullable=False)
    target_id = Column(String(128), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Panchayat(Base):
    __tablename__ = "panchayats"
    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    official_lgd_name = Column(String(128), nullable=True)
    lgd_code = Column(String(32), nullable=True)
    census_2011_code = Column(String(32), nullable=True)
    block = Column(String(128), nullable=False)
    block_lgd_code = Column(String(32), nullable=True)
    taluk_lgd_code = Column(String(32), nullable=True)
    district = Column(String(128), nullable=False)
    district_lgd_code = Column(String(32), nullable=True)
    state = Column(String(128), nullable=False)
    state_lgd_code = Column(String(32), nullable=True)
    pincode = Column(String(16), nullable=True)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    population_2011 = Column(Integer, nullable=True)
    population_note = Column(Text, nullable=True)
    households_2011 = Column(Integer, nullable=True)
    literacy_rate_2011 = Column(Float, nullable=True)
    ward_count = Column(Integer, default=9)
    data_type = Column(String(32), default="official")
    source_name = Column(String(256), nullable=False)
    source_url = Column(String(512), nullable=True)
    collection_date = Column(String(32), nullable=False)
    verification_status = Column(String(64), default="verified_official")


class Village(Base):
    __tablename__ = "villages"
    id = Column(String(64), primary_key=True, index=True)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    name = Column(String(128), nullable=False)
    lgd_code = Column(String(32), nullable=True)
    data_type = Column(String(32), default="official")


class Ward(Base):
    __tablename__ = "wards"
    id = Column(String(64), primary_key=True, index=True)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    ward_number = Column(Integer, nullable=False)
    name = Column(String(128), nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lng = Column(Float, nullable=False)
    boundary_geojson = Column(JSON, nullable=True)
    data_type = Column(String(32), default="prototype_modelled")


class Street(Base):
    __tablename__ = "streets"
    id = Column(String(64), primary_key=True, index=True)
    ward_id = Column(String(64), ForeignKey("wards.id"), index=True)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    name = Column(String(128), nullable=False)
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)


class GovernmentWork(Base):
    __tablename__ = "government_works"
    id = Column(Integer, primary_key=True, index=True)
    work_id = Column(String(64), unique=True, index=True, nullable=False)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    work_name = Column(String(256), nullable=False)
    category = Column(String(64), nullable=False)
    location = Column(String(256), nullable=False)
    financial_year = Column(String(32), nullable=True)
    estimated_value_inr = Column(Float, nullable=True)
    funding_source = Column(String(128), nullable=True)
    status = Column(String(64), nullable=False, default="Unknown")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    source_name = Column(String(256), nullable=False)
    source_url = Column(String(512), nullable=True)
    source_date = Column(String(32), nullable=True)
    collection_date = Column(String(32), nullable=False)
    data_type = Column(String(32), default="official_reference")
    verification_status = Column(String(64), default="portal_reference_template")


class FundRecord(Base):
    __tablename__ = "fund_records"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    financial_year = Column(String(32), nullable=False)
    scheme_name = Column(String(128), nullable=False)
    allocated_inr = Column(Float, nullable=True)
    utilised_inr = Column(Float, nullable=True)
    source_name = Column(String(256), nullable=False)
    verification_status = Column(String(64), default="data_unavailable")


class DevelopmentPlan(Base):
    __tablename__ = "development_plans"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    financial_year = Column(String(32), nullable=False)
    plan_title = Column(String(256), nullable=False)
    focus_sector = Column(String(64), nullable=False)
    source_name = Column(String(256), nullable=False)
    verification_status = Column(String(64), default="portal_reference_template")


class Issue(Base):
    __tablename__ = "issues"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), unique=True, index=True, nullable=False)
    panchayat_id = Column(String(64), ForeignKey("panchayats.id"), index=True)
    ward_id = Column(String(64), ForeignKey("wards.id"), index=True)
    ward_label = Column(String(64), nullable=False)
    category = Column(String(64), index=True, nullable=False)
    ai_classification = Column(String(128), nullable=True)
    description = Column(Text, nullable=False)
    language = Column(String(16), default="en")
    location_text = Column(String(256), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    reported_date = Column(String(32), index=True, nullable=False)
    severity = Column(Float, nullable=False)
    people_affected = Column(Float, nullable=False)
    vulnerability = Column(Float, nullable=False)
    safety_risk = Column(Float, nullable=False)
    recurrence_factor = Column(Float, default=0.3)
    frequency_factor = Column(Float, default=0.3)
    days_pending = Column(Integer, default=1)
    status = Column(String(64), index=True, default="Pending")
    assigned_resolver = Column(String(128), nullable=True)
    resolver_track = Column(String(32), nullable=True)
    reporter_alias = Column(String(64), default="Citizen (Anonymised)")
    consent_given = Column(Boolean, default=True)
    is_sensitive = Column(Boolean, default=False)
    sla_hours = Column(Integer, default=72)
    escalated = Column(Boolean, default=False)
    data_type = Column(String(32), default="synthetic", nullable=False)
    source_name = Column(String(256), default="CIVICNEXUS Synthetic Complaint Dataset")
    verification_status = Column(String(64), default="synthetic")
    timeline = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class IssueLocation(Base):
    __tablename__ = "issue_locations"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), ForeignKey("issues.issue_id"), index=True)
    panchayat_id = Column(String(64), index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    wkt_point = Column(String(128), nullable=False)


class IssueEvidence(Base):
    __tablename__ = "issue_evidence"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), ForeignKey("issues.issue_id"), index=True)
    before_photo_ref = Column(String(256), nullable=True)
    after_photo_ref = Column(String(256), nullable=True)
    image_hash = Column(String(128), nullable=True)
    gps_lat = Column(Float, nullable=True)
    gps_lng = Column(Float, nullable=True)
    captured_timestamp = Column(String(64), nullable=True)
    ai_confidence_score = Column(Float, default=0.0)
    checks_summary = Column(JSON, default=dict)
    data_type = Column(String(32), default="synthetic")


class IssueCluster(Base):
    __tablename__ = "issue_clusters"
    id = Column(Integer, primary_key=True, index=True)
    cluster_id = Column(String(64), unique=True, index=True)
    panchayat_id = Column(String(64), index=True)
    ward_label = Column(String(64), nullable=False)
    category = Column(String(64), nullable=False)
    report_count = Column(Integer, nullable=False)
    avg_priority_score = Column(Float, nullable=False)
    recurrence_level = Column(String(32), nullable=False)
    centroid_lat = Column(Float, nullable=False)
    centroid_lng = Column(Float, nullable=False)
    radius_meters = Column(Float, default=120.0)
    first_reported = Column(String(32), nullable=False)
    last_reported = Column(String(32), nullable=False)
    recommended_action = Column(Text, nullable=False)
    analysis_type = Column(String(64), default="CIVICNEXUS AI ANALYSIS")


class PriorityScore(Base):
    __tablename__ = "priority_scores"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), ForeignKey("issues.issue_id"), unique=True, index=True)
    score = Column(Float, nullable=False, index=True)
    band = Column(String(32), nullable=False)
    explanation = Column(JSON, nullable=False)
    analysis_type = Column(String(64), default="CIVICNEXUS AI ANALYSIS")


class Prediction(Base):
    __tablename__ = "predictions"
    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(String(64), unique=True, index=True)
    panchayat_id = Column(String(64), index=True)
    ward_label = Column(String(64), nullable=False)
    category = Column(String(64), nullable=False)
    estimated_risk = Column(String(32), nullable=False)
    confidence_pct = Column(Float, nullable=False)
    expected_period = Column(String(64), default="Next 30 days")
    reason = Column(Text, nullable=False)
    weather_factor = Column(String(128), nullable=True)
    historical_series = Column(JSON, default=list)
    forecast_series = Column(JSON, default=list)
    analysis_type = Column(String(64), default="CIVICNEXUS AI ANALYSIS")


class ResolverOrganisation(Base):
    __tablename__ = "resolver_organisations"
    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    category_type = Column(String(64), nullable=False)
    track = Column(String(32), nullable=False)  # EMERGENCY | STATUTORY | SUPPORT
    expertise = Column(JSON, nullable=False)
    geographic_coverage = Column(String(128), nullable=False)
    past_success = Column(Float, nullable=False)
    response_speed = Column(Float, nullable=False)
    capacity = Column(Float, nullable=False)
    consent_verified = Column(Boolean, default=True)
    eligible = Column(Boolean, default=True)
    label_tag = Column(String(64), default="PROTOTYPE ORGANISATION")


class ResolverAssignment(Base):
    __tablename__ = "resolver_assignments"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), ForeignKey("issues.issue_id"), index=True)
    organisation_id = Column(String(64), ForeignKey("resolver_organisations.id"))
    organisation_name = Column(String(128), nullable=False)
    track = Column(String(32), nullable=False)
    match_score = Column(Float, nullable=False)
    reasons = Column(JSON, default=list)
    approval_status = Column(String(64), default="Awaiting Panchayat Approval")
    approved_by = Column(String(128), nullable=True)
    override_reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Verification(Base):
    __tablename__ = "verifications"
    id = Column(Integer, primary_key=True, index=True)
    issue_id = Column(String(64), ForeignKey("issues.issue_id"), index=True)
    ai_confidence = Column(Float, nullable=False)
    verified_by_official = Column(Boolean, default=False)
    official_name = Column(String(128), nullable=True)
    remarks = Column(Text, nullable=True)
    verified_at = Column(DateTime(timezone=True), server_default=func.now())


class PanchayatAction(Base):
    __tablename__ = "panchayat_actions"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True)
    issue_id = Column(String(64), nullable=True)
    action_type = Column(String(64), nullable=False)
    actor_role = Column(String(64), nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Initiative(Base):
    __tablename__ = "initiatives"
    id = Column(String(64), primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True)
    title = Column(String(200), nullable=False)
    sector = Column(String(64), nullable=False)
    description = Column(Text, nullable=False)
    ward_label = Column(String(64), nullable=False)
    estimated_budget_inr = Column(Float, nullable=True)
    funding_status = Column(String(64), default="Funding Required")
    support_partner = Column(String(128), nullable=True)
    data_type = Column(String(32), default="synthetic")


class FundingOffer(Base):
    __tablename__ = "funding_offers"
    id = Column(Integer, primary_key=True, index=True)
    initiative_id = Column(String(64), ForeignKey("initiatives.id"), index=True)
    organisation_name = Column(String(128), nullable=False)
    offer_type = Column(String(64), nullable=False)
    notes = Column(Text, nullable=True)
    status = Column(String(64), default="Interest Expressed")


class Bounty(Base):
    __tablename__ = "bounties"
    id = Column(String(64), primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True)
    title = Column(String(200), nullable=False)
    sector = Column(String(64), nullable=False)
    ward_label = Column(String(64), nullable=False)
    status = Column(String(64), default="Funding Required")
    reward_credits = Column(Integer, default=100)
    estimated_support_inr = Column(Float, nullable=True)
    partner_name = Column(String(128), nullable=True)
    before_after_uploaded = Column(Boolean, default=False)
    verified = Column(Boolean, default=False)


class Worker(Base):
    __tablename__ = "workers"
    id = Column(String(64), primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    skill = Column(String(64), nullable=False)
    panchayat_id = Column(String(64), nullable=False)


class BountyApplication(Base):
    __tablename__ = "bounty_applications"
    id = Column(Integer, primary_key=True, index=True)
    bounty_id = Column(String(64), ForeignKey("bounties.id"), index=True)
    applicant_name = Column(String(128), nullable=False)
    skill_note = Column(String(256), nullable=True)
    status = Column(String(64), default="Applied")


class Reward(Base):
    __tablename__ = "rewards"
    id = Column(Integer, primary_key=True, index=True)
    participant_name = Column(String(128), nullable=False)
    points = Column(Integer, default=0)


class RewardLedger(Base):
    __tablename__ = "reward_ledger"
    id = Column(Integer, primary_key=True, index=True)
    bounty_id = Column(String(64), nullable=True)
    recipient = Column(String(128), nullable=False)
    credits = Column(Integer, default=0)
    reason = Column(String(256), nullable=False)


class DataSource(Base):
    __tablename__ = "data_sources"
    id = Column(String(64), primary_key=True, index=True)
    source_name = Column(String(200), nullable=False)
    source_type = Column(String(64), nullable=False)
    reference_url = Column(String(512), nullable=False)
    collection_date = Column(String(32), nullable=False)
    data_categories = Column(Text, nullable=False)
    verification_status = Column(String(64), nullable=False)
    notes = Column(Text, nullable=True)


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(64), nullable=False)
    name = Column(String(128), nullable=False)
    number = Column(String(64), nullable=False)
    scope = Column(String(128), nullable=False)
    verified = Column(Boolean, default=True)
    notes = Column(String(256), nullable=True)


class GramSabhaMeeting(Base):
    __tablename__ = "gram_sabha_meetings"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    meeting_date = Column(String(32), nullable=False)
    venue = Column(String(200), nullable=False)
    agenda = Column(Text, nullable=False)
    minutes_summary = Column(Text, nullable=True)
    status = Column(String(32), default="Scheduled")  # Scheduled | Completed
    data_type = Column(String(32), default="synthetic")


class GpdpSuggestion(Base):
    __tablename__ = "gpdp_suggestions"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True, nullable=False)
    ward_label = Column(String(64), nullable=False)
    sector = Column(String(64), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    submitted_by_user_id = Column(Integer, nullable=True)
    status = Column(String(32), default="Submitted")  # Submitted | Under Review | Shortlisted | Deferred
    created_at = Column(String(32), nullable=False)


class Announcement(Base):
    __tablename__ = "announcements"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    category = Column(String(64), default="Notice")
    body = Column(Text, nullable=False)
    published_date = Column(String(32), nullable=False)
    data_type = Column(String(32), default="synthetic")


class PanchayatAsset(Base):
    __tablename__ = "panchayat_assets"
    id = Column(Integer, primary_key=True, index=True)
    panchayat_id = Column(String(64), index=True, nullable=False)
    asset_name = Column(String(200), nullable=False)
    asset_type = Column(String(64), nullable=False)
    ward_label = Column(String(64), nullable=False)
    condition = Column(String(64), default="Functional")
    data_type = Column(String(32), default="synthetic")


class WorkFeedback(Base):
    __tablename__ = "work_feedbacks"
    id = Column(Integer, primary_key=True, index=True)
    work_id = Column(String(64), index=True, nullable=False)
    panchayat_id = Column(String(64), index=True, nullable=False)
    user_id = Column(Integer, nullable=True)
    rating = Column(Integer, nullable=False)  # 1..5
    comment = Column(Text, nullable=True)
    created_at = Column(String(32), nullable=False)

