from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


# --- Auth & User Schemas ---
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="student", pattern="^(student|staff)$")
    student_id: Optional[str] = Field(default=None, max_length=50)
    department: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=40)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: str
    student_id: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    student_id: Optional[str] = Field(default=None, max_length=50)
    department: Optional[str] = Field(default=None, max_length=100)
    phone: Optional[str] = Field(default=None, max_length=40)


class UserAdminUpdate(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(student|staff|admin)$")
    is_active: Optional[bool] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Campus Location Schemas ---
class CampusLocationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    building_code: Optional[str] = Field(default=None, max_length=30)
    zone: str = Field(default="Central Campus", max_length=80)
    latitude: float
    longitude: float
    nearby_locations: List[str] = Field(default_factory=list)
    description: Optional[str] = Field(default=None, max_length=255)


class CampusLocationOut(CampusLocationCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Lost & Found Item Schemas ---
class LostItemPublicOut(BaseModel):
    id: int
    user_id: int
    reporter_name: str
    item_name: str
    category: str
    description: str
    image_path: Optional[str] = None
    date_lost: str
    time_lost: str
    location_name: str
    status: str
    extracted_keywords: Optional[Dict[str, Any]] = None
    image_features: Optional[Dict[str, Any]] = None
    created_at: datetime
    # Private fields only populated for owner or admin
    identifying_details: Optional[str] = None
    contact_info: Optional[str] = None


class FoundItemPublicOut(BaseModel):
    id: int
    user_id: int
    reporter_name: str
    item_name: str
    category: str
    description: str
    image_path: Optional[str] = None
    date_found: str
    time_found: str
    location_name: str
    status: str
    extracted_keywords: Optional[Dict[str, Any]] = None
    image_features: Optional[Dict[str, Any]] = None
    created_at: datetime
    # Confidential details only populated for finder or admin
    private_details: Optional[str] = None


# --- AI Match & Verification Schemas ---
class VerificationQuestionOut(BaseModel):
    id: int
    match_id: int
    question_text: str
    category: str
    created_at: datetime

    model_config = {"from_attributes": True}


class VerificationAnswerIn(BaseModel):
    question_id: int
    answer_text: str = Field(..., min_length=1, max_length=1000)
    additional_details: Optional[str] = Field(default=None, max_length=1000)


class VerificationSubmissionIn(BaseModel):
    answers: List[VerificationAnswerIn]
    additional_details: Optional[str] = Field(default=None, max_length=1500)


class VerificationResponseOut(BaseModel):
    id: int
    match_id: int
    question_id: int
    question_text: Optional[str] = None
    user_id: int
    answer_text: str
    additional_details: Optional[str] = None
    ai_confidence_score: float
    ai_assessment: Optional[str] = None
    admin_decision: str
    admin_notes: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None


class AIMatchOut(BaseModel):
    id: int
    lost_item: LostItemPublicOut
    found_item: FoundItemPublicOut
    image_similarity: float
    description_similarity: float
    location_similarity: float
    time_similarity: float
    overall_score: float
    confidence_level: str
    weights_used: Dict[str, float]
    explanation: Dict[str, Any]
    status: str
    verification_status: str
    disclaimer: str = (
        "AI-generated similarity estimate only — not proof of ownership. "
        "Private ownership verification is required before recovery."
    )
    questions: List[VerificationQuestionOut] = Field(default_factory=list)
    responses: List[VerificationResponseOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class AdminVerificationDecision(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected)$")
    admin_notes: Optional[str] = Field(default=None, max_length=1000)
    handover_location: Optional[str] = Field(default="Campus Security & Lost Property Desk", max_length=140)
    handover_time: Optional[str] = Field(default=None, max_length=80)


class RecoveryUpdateIn(BaseModel):
    status: str = Field(..., pattern="^(handover_scheduled|recovered|rejected)$")
    handover_location: Optional[str] = Field(default=None, max_length=140)
    handover_time: Optional[str] = Field(default=None, max_length=80)
    notes: Optional[str] = Field(default=None, max_length=1000)


class RecoveryRecordOut(BaseModel):
    id: int
    match_id: int
    lost_item_id: int
    found_item_id: int
    claimant_id: int
    claimant_name: Optional[str] = None
    approved_by: Optional[int] = None
    status: str
    handover_location: Optional[str] = None
    handover_time: Optional[str] = None
    notes: Optional[str] = None
    recovered_at: Optional[datetime] = None
    created_at: datetime


# --- Notification Schemas ---
class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    notification_type: str
    related_match_id: Optional[int] = None
    related_item_type: Optional[str] = None
    related_item_id: Optional[int] = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Orchestrator Config Schemas ---
class OrchestratorConfigUpdate(BaseModel):
    image_weight: float = Field(..., ge=0.0, le=1.0)
    description_weight: float = Field(..., ge=0.0, le=1.0)
    location_weight: float = Field(..., ge=0.0, le=1.0)
    time_weight: float = Field(..., ge=0.0, le=1.0)
    min_match_threshold: float = Field(default=0.35, ge=0.1, le=0.95)
    high_confidence_threshold: float = Field(default=0.70, ge=0.3, le=0.99)
    medium_confidence_threshold: float = Field(default=0.48, ge=0.2, le=0.95)


class OrchestratorConfigOut(OrchestratorConfigUpdate):
    id: int
    updated_at: datetime

    model_config = {"from_attributes": True}
