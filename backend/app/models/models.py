from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.database.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), default="student", nullable=False)  # student, staff, admin
    student_id = Column(String(50), nullable=True)
    department = Column(String(100), nullable=True)
    phone = Column(String(40), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lost_items = relationship("LostItem", back_populates="owner", cascade="all, delete-orphan")
    found_items = relationship("FoundItem", back_populates="finder", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class CampusLocation(Base):
    __tablename__ = "campus_locations"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), unique=True, nullable=False, index=True)
    building_code = Column(String(30), nullable=True)
    zone = Column(String(80), nullable=False, default="Central Campus")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    nearby_locations = Column(JSON, default=list, nullable=False)
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class LostItem(Base):
    __tablename__ = "lost_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_name = Column(String(140), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    image_path = Column(String(255), nullable=True)
    date_lost = Column(String(20), nullable=False)
    time_lost = Column(String(20), nullable=False)
    lost_datetime = Column(DateTime(timezone=True), nullable=True)
    location_name = Column(String(120), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("campus_locations.id"), nullable=True)
    # Private fields - never exposed to public endpoints
    identifying_details = Column(Text, nullable=True)
    contact_info = Column(String(160), nullable=True)
    status = Column(String(40), default="open", nullable=False, index=True)
    # Cached AI representations
    image_embedding = Column(JSON, nullable=True)
    image_features = Column(JSON, nullable=True)
    text_embedding = Column(JSON, nullable=True)
    extracted_keywords = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    owner = relationship("User", back_populates="lost_items")
    location = relationship("CampusLocation")
    matches = relationship("AIMatch", back_populates="lost_item", cascade="all, delete-orphan")


class FoundItem(Base):
    __tablename__ = "found_items"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    item_name = Column(String(140), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False)
    image_path = Column(String(255), nullable=True)
    date_found = Column(String(20), nullable=False)
    time_found = Column(String(20), nullable=False)
    found_datetime = Column(DateTime(timezone=True), nullable=True)
    location_name = Column(String(120), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("campus_locations.id"), nullable=True)
    # Confidential details for private ownership verification only
    private_details = Column(Text, nullable=True)
    status = Column(String(40), default="available", nullable=False, index=True)
    # Cached AI representations
    image_embedding = Column(JSON, nullable=True)
    image_features = Column(JSON, nullable=True)
    text_embedding = Column(JSON, nullable=True)
    extracted_keywords = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    finder = relationship("User", back_populates="found_items")
    location = relationship("CampusLocation")
    matches = relationship("AIMatch", back_populates="found_item", cascade="all, delete-orphan")


class AIMatch(Base):
    __tablename__ = "ai_matches"

    id = Column(Integer, primary_key=True, index=True)
    lost_item_id = Column(Integer, ForeignKey("lost_items.id"), nullable=False, index=True)
    found_item_id = Column(Integer, ForeignKey("found_items.id"), nullable=False, index=True)
    image_similarity = Column(Float, default=0.0, nullable=False)
    description_similarity = Column(Float, default=0.0, nullable=False)
    location_similarity = Column(Float, default=0.0, nullable=False)
    time_similarity = Column(Float, default=0.0, nullable=False)
    overall_score = Column(Float, default=0.0, nullable=False, index=True)
    confidence_level = Column(String(30), default="low", nullable=False)  # high, medium, low
    weights_used = Column(JSON, nullable=False)
    explanation = Column(JSON, nullable=False)
    status = Column(String(40), default="pending", nullable=False, index=True)
    verification_status = Column(String(40), default="not_started", nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lost_item = relationship("LostItem", back_populates="matches")
    found_item = relationship("FoundItem", back_populates="matches")
    questions = relationship("VerificationQuestion", back_populates="match", cascade="all, delete-orphan")
    responses = relationship("VerificationResponse", back_populates="match", cascade="all, delete-orphan")
    recovery_records = relationship("RecoveryRecord", back_populates="match", cascade="all, delete-orphan")


class VerificationQuestion(Base):
    __tablename__ = "verification_questions"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("ai_matches.id"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    expected_hint = Column(Text, nullable=True)  # Strictly confidential
    category = Column(String(60), default="identifying_mark", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    match = relationship("AIMatch", back_populates="questions")
    responses = relationship("VerificationResponse", back_populates="question", cascade="all, delete-orphan")


class VerificationResponse(Base):
    __tablename__ = "verification_responses"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("ai_matches.id"), nullable=False, index=True)
    question_id = Column(Integer, ForeignKey("verification_questions.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    answer_text = Column(Text, nullable=False)
    additional_details = Column(Text, nullable=True)
    ai_confidence_score = Column(Float, default=0.0, nullable=False)
    ai_assessment = Column(Text, nullable=True)
    admin_decision = Column(String(30), default="pending", nullable=False)  # pending, approved, rejected
    admin_notes = Column(Text, nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    match = relationship("AIMatch", back_populates="responses")
    question = relationship("VerificationQuestion", back_populates="responses")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), default="match_found", nullable=False)
    related_match_id = Column(Integer, nullable=True)
    related_item_type = Column(String(20), nullable=True)
    related_item_id = Column(Integer, nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")


class RecoveryRecord(Base):
    __tablename__ = "recovery_records"

    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("ai_matches.id"), nullable=False, index=True)
    lost_item_id = Column(Integer, ForeignKey("lost_items.id"), nullable=False)
    found_item_id = Column(Integer, ForeignKey("found_items.id"), nullable=False)
    claimant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    approved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(String(40), default="requested", nullable=False)  # requested, handover_scheduled, recovered, rejected
    handover_location = Column(String(140), nullable=True)
    handover_time = Column(String(80), nullable=True)
    notes = Column(Text, nullable=True)
    recovered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    match = relationship("AIMatch", back_populates="recovery_records")


class OrchestratorConfig(Base):
    __tablename__ = "orchestrator_configs"

    id = Column(Integer, primary_key=True, index=True)
    image_weight = Column(Float, default=0.40, nullable=False)
    description_weight = Column(Float, default=0.30, nullable=False)
    location_weight = Column(Float, default=0.15, nullable=False)
    time_weight = Column(Float, default=0.15, nullable=False)
    min_match_threshold = Column(Float, default=0.35, nullable=False)
    high_confidence_threshold = Column(Float, default=0.70, nullable=False)
    medium_confidence_threshold = Column(Float, default=0.48, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
