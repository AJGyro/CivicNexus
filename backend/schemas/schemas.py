from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class PanchayatCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=128)
    lgd_code: Optional[str] = None
    block: str = Field(..., min_length=2, max_length=128)
    district: str = Field(..., min_length=2, max_length=128)
    state: str = Field(default="Tamil Nadu", max_length=128)
    center_lat: float = Field(..., ge=-90, le=90)
    center_lng: float = Field(..., ge=-180, le=180)
    population_2011: Optional[int] = Field(default=None, ge=0)
    ward_count: int = Field(default=9, ge=1, le=50)


class IssueCreate(BaseModel):
    panchayat_id: str = Field(default="gp-moulivakkam", min_length=2, max_length=64)
    ward_label: str = Field(default="Ward 3", max_length=64)
    category: Optional[str] = Field(default="Auto", max_length=64)
    description: str = Field(..., min_length=5, max_length=1200)
    location_text: str = Field(default="Near Government School", max_length=256)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    language: str = Field(default="en", max_length=16)
    people_affected: Optional[float] = Field(default=0.75, ge=0, le=1)
    vulnerability: Optional[float] = Field(default=0.70, ge=0, le=1)
    consent_given: bool = True
    is_sensitive: bool = False
    photo_name: Optional[str] = None


class ResolverMatchRequest(BaseModel):
    issue_id: str


class ApprovalRequest(BaseModel):
    issue_id: str
    organisation_id: str
    decision: str = Field(default="Approve", pattern="^(Approve|Modify|Reject|Reassign)$")
    override_reason: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = None


class EvidenceSubmitRequest(BaseModel):
    issue_id: str
    before_photo_ref: str = Field(default="before_site_photo.jpg", max_length=256)
    after_photo_ref: Optional[str] = Field(default=None, max_length=256)
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    captured_timestamp: Optional[str] = None


class EvidenceAnalyseRequest(BaseModel):
    issue_id: str
    has_before: bool = True
    has_after: bool = True
    has_gps: bool = True
    has_timestamp: bool = True
    duplicate_hash_detected: bool = False
    before_filename: Optional[str] = None
    after_filename: Optional[str] = None


class VerificationRequest(BaseModel):
    issue_id: str
    approved: bool = True
    official_name: str = Field(default="Panchayat Secretary (Demo)", max_length=128)
    remarks: Optional[str] = None


class InitiativeInterestRequest(BaseModel):
    initiative_id: str
    organisation_name: str = Field(..., min_length=2, max_length=128)
    offer_type: str = Field(default="Support Offer", max_length=64)
    notes: Optional[str] = None


class BountyCreateRequest(BaseModel):
    panchayat_id: str = "gp-moulivakkam"
    title: str = Field(..., min_length=3, max_length=200)
    sector: str = Field(default="Infrastructure", max_length=64)
    ward_label: str = Field(default="Ward 3", max_length=64)
    estimated_support_inr: Optional[float] = Field(default=None, ge=0)


class BountyApplyRequest(BaseModel):
    bounty_id: str
    applicant_name: str = Field(..., min_length=2, max_length=128)
    skill_note: Optional[str] = None


class LoginRequest(BaseModel):
    role: str = Field(default="Citizen")
    panchayat_id: str = "gp-moulivakkam"


class RegisterRequest(BaseModel):
    display_name: str = Field(..., min_length=2, max_length=128)
    mobile_number: str = Field(..., min_length=8, max_length=20)
    password: str = Field(..., min_length=6, max_length=128)
    role_name: str = Field(default="Citizen")
    panchayat_id: str = Field(default="gp-moulivakkam")
    department_or_org: Optional[str] = Field(default=None, max_length=128)
    assigned_ward: Optional[str] = Field(default=None, max_length=64)
    preferred_language: str = Field(default="en", pattern="^(en|ta|hi)$")


class PasswordLoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=128)
    password: str = Field(..., min_length=4, max_length=128)


class OtpRequest(BaseModel):
    mobile_number: str = Field(..., min_length=8, max_length=20)
    purpose: str = Field(default="login", pattern="^(login|register|recover)$")


class OtpVerifyRequest(BaseModel):
    mobile_number: str = Field(..., min_length=8, max_length=20)
    otp_code: str = Field(..., min_length=4, max_length=8)


class PasswordRecoverRequest(BaseModel):
    mobile_number: str = Field(..., min_length=8, max_length=20)
    otp_code: str = Field(..., min_length=4, max_length=8)
    new_password: str = Field(..., min_length=6, max_length=128)


class UserApprovalRequest(BaseModel):
    decision: str = Field(..., pattern="^(Approved|Rejected)$")
    notes: Optional[str] = None


class GramSabhaCreateRequest(BaseModel):
    panchayat_id: str = "gp-moulivakkam"
    title: str = Field(..., min_length=3, max_length=200)
    meeting_date: str = Field(..., min_length=8, max_length=32)
    venue: str = Field(..., min_length=2, max_length=200)
    agenda: str = Field(..., min_length=5, max_length=2000)
    minutes_summary: Optional[str] = None


class GpdpSuggestionCreateRequest(BaseModel):
    panchayat_id: str = "gp-moulivakkam"
    ward_label: str = "Ward 3"
    sector: str = "Drainage"
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(..., min_length=5, max_length=2000)


class AnnouncementCreateRequest(BaseModel):
    panchayat_id: str = "gp-moulivakkam"
    title: str = Field(..., min_length=3, max_length=200)
    category: str = Field(default="Notice", max_length=64)
    body: str = Field(..., min_length=5, max_length=2000)


class WorkFeedbackCreateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=500)


class DecisionLabSimulateRequest(BaseModel):
    panchayat_id: str = "gp-moulivakkam"
    category: str = "Drainage"
    ward_label: str = "Ward 3"
    budget_inr: float = Field(..., gt=0, le=50000000)
    workforce_count: int = Field(..., ge=1, le=500)
    implementation_days: int = Field(..., ge=1, le=365)

