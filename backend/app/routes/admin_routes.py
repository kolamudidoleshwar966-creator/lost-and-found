from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents import notification_agent, orchestrator
from app.database.db import get_db
from app.models.models import (
    AIMatch,
    CampusLocation,
    FoundItem,
    LostItem,
    OrchestratorConfig,
    RecoveryRecord,
    User,
    VerificationResponse,
)
from app.routes.match_routes import serialize_match
from app.schemas.schemas import (
    AdminVerificationDecision,
    OrchestratorConfigOut,
    OrchestratorConfigUpdate,
    RecoveryRecordOut,
    RecoveryUpdateIn,
    UserAdminUpdate,
    UserOut,
)
from app.services.auth import require_admin

router = APIRouter(prefix="/api/admin", tags=["Admin Panel"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    category_lost = (
        db.query(LostItem.category, func.count(LostItem.id))
        .group_by(LostItem.category)
        .all()
    )
    category_found = (
        db.query(FoundItem.category, func.count(FoundItem.id))
        .group_by(FoundItem.category)
        .all()
    )
    location_counts = (
        db.query(LostItem.location_name, func.count(LostItem.id))
        .group_by(LostItem.location_name)
        .all()
    )
    confidence_counts = (
        db.query(AIMatch.confidence_level, func.count(AIMatch.id))
        .group_by(AIMatch.confidence_level)
        .all()
    )

    return {
        "totals": {
            "users": db.query(User).count(),
            "lost_items": db.query(LostItem).count(),
            "found_items": db.query(FoundItem).count(),
            "ai_matches": db.query(AIMatch).count(),
            "pending_verifications": db.query(AIMatch)
            .filter(AIMatch.verification_status == "pending_admin")
            .count(),
            "verified_matches": db.query(AIMatch)
            .filter(AIMatch.verification_status == "verified")
            .count(),
            "recovered_items": db.query(RecoveryRecord)
            .filter(RecoveryRecord.status == "recovered")
            .count(),
            "campus_locations": db.query(CampusLocation).count(),
        },
        "categories": {
            "lost": {k: v for k, v in category_lost},
            "found": {k: v for k, v in category_found},
        },
        "top_locations": [
            {"location": k, "count": v}
            for k, v in sorted(location_counts, key=lambda x: x[1], reverse=True)
        ],
        "match_confidence": {k: v for k, v in confidence_counts},
    }


@router.get("/users", response_model=List[UserOut])
def list_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    payload: UserAdminUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own admin account.")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user


@router.get("/verifications")
def list_verifications(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    matches = (
        db.query(AIMatch)
        .filter(
            (AIMatch.verification_status != "not_started")
            | (AIMatch.confidence_level.in_(["high", "medium"]))
        )
        .order_by(AIMatch.updated_at.desc())
        .all()
    )
    results = []
    for m in matches:
        serialized = serialize_match(m, admin, db)
        results.append(
            {
                "match": serialized,
                "confidential_found_details": m.found_item.private_details,
                "confidential_lost_details": m.lost_item.identifying_details,
                "claimant_contact": m.lost_item.contact_info or m.lost_item.owner.email,
                "finder_email": m.found_item.finder.email if m.found_item.finder else None,
            }
        )
    return results


@router.post("/matches/{match_id}/decision")
def decide_verification(
    match_id: int,
    payload: AdminVerificationDecision,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    match = db.query(AIMatch).filter(AIMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found.")

    now = datetime.now(timezone.utc)
    responses = (
        db.query(VerificationResponse)
        .filter(VerificationResponse.match_id == match.id)
        .all()
    )
    for r in responses:
        r.admin_decision = payload.decision
        r.admin_notes = payload.admin_notes
        r.reviewed_by = admin.id
        r.reviewed_at = now

    recovery = (
        db.query(RecoveryRecord)
        .filter(RecoveryRecord.match_id == match.id)
        .first()
    )

    if payload.decision == "approved":
        match.verification_status = "verified"
        match.status = "verified"
        match.lost_item.status = "verified"
        match.found_item.status = "verified"

        if not recovery:
            recovery = RecoveryRecord(
                match_id=match.id,
                lost_item_id=match.lost_item_id,
                found_item_id=match.found_item_id,
                claimant_id=match.lost_item.user_id,
            )
            db.add(recovery)

        recovery.status = "handover_scheduled" if payload.handover_time else "handover_scheduled"
        recovery.approved_by = admin.id
        recovery.handover_location = payload.handover_location or "Campus Security & Lost Property Desk"
        recovery.handover_time = payload.handover_time or "Next business day, 10:00 AM - 4:00 PM"
        recovery.notes = payload.admin_notes

        notification_agent.notify_user(
            db=db,
            user_id=match.lost_item.user_id,
            title="Ownership Verified — Handover Arranged",
            message=(
                f"Your ownership claim for '{match.lost_item.item_name}' was approved! "
                f"Collect it at {recovery.handover_location} ({recovery.handover_time})."
            ),
            notification_type="handover_arranged",
            related_match_id=match.id,
        )
    else:
        match.verification_status = "rejected"
        match.status = "rejected"
        if match.lost_item.status == "verification_pending":
            match.lost_item.status = "open"
        if match.found_item.status == "verification_pending":
            match.found_item.status = "available"
        if recovery:
            recovery.status = "rejected"
            recovery.approved_by = admin.id
            recovery.notes = payload.admin_notes

        notification_agent.notify_user(
            db=db,
            user_id=match.lost_item.user_id,
            title="Ownership Verification Update",
            message=(
                f"Your claim for Match #{match.id} ({match.found_item.item_name}) was not approved. "
                + (f"Admin note: {payload.admin_notes}" if payload.admin_notes else "")
            ),
            notification_type="status_changed",
            related_match_id=match.id,
        )

    db.commit()
    return {"status": "ok", "verification_status": match.verification_status}


@router.get("/recoveries", response_model=List[RecoveryRecordOut])
def list_recoveries(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    records = db.query(RecoveryRecord).order_by(RecoveryRecord.created_at.desc()).all()
    out: List[RecoveryRecordOut] = []
    for rec in records:
        claimant = db.query(User).filter(User.id == rec.claimant_id).first()
        out.append(
            RecoveryRecordOut(
                id=rec.id,
                match_id=rec.match_id,
                lost_item_id=rec.lost_item_id,
                found_item_id=rec.found_item_id,
                claimant_id=rec.claimant_id,
                claimant_name=claimant.full_name if claimant else "Student",
                approved_by=rec.approved_by,
                status=rec.status,
                handover_location=rec.handover_location,
                handover_time=rec.handover_time,
                notes=rec.notes,
                recovered_at=rec.recovered_at,
                created_at=rec.created_at,
            )
        )
    return out


@router.patch("/recoveries/{recovery_id}", response_model=RecoveryRecordOut)
def update_recovery(
    recovery_id: int,
    payload: RecoveryUpdateIn,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rec = db.query(RecoveryRecord).filter(RecoveryRecord.id == recovery_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recovery record not found.")

    rec.status = payload.status
    rec.approved_by = admin.id
    if payload.handover_location is not None:
        rec.handover_location = payload.handover_location
    if payload.handover_time is not None:
        rec.handover_time = payload.handover_time
    if payload.notes is not None:
        rec.notes = payload.notes

    match = db.query(AIMatch).filter(AIMatch.id == rec.match_id).first()
    if payload.status == "recovered":
        rec.recovered_at = datetime.now(timezone.utc)
        if match:
            match.status = "recovered"
            match.verification_status = "verified"
            match.lost_item.status = "recovered"
            match.found_item.status = "recovered"
            notification_agent.notify_user(
                db=db,
                user_id=match.lost_item.user_id,
                title="Item Marked as Recovered",
                message=f"'{match.lost_item.item_name}' has been officially marked as recovered. Case closed!",
                notification_type="status_changed",
                related_match_id=match.id,
            )
    elif payload.status == "handover_scheduled" and match:
        notification_agent.notify_user(
            db=db,
            user_id=match.lost_item.user_id,
            title="Handover Details Updated",
            message=(
                f"Handover for '{match.lost_item.item_name}' scheduled at "
                f"{rec.handover_location or 'Campus Security Desk'} ({rec.handover_time or 'TBD'})."
            ),
            notification_type="handover_arranged",
            related_match_id=match.id,
        )

    db.commit()
    db.refresh(rec)
    claimant = db.query(User).filter(User.id == rec.claimant_id).first()
    return RecoveryRecordOut(
        id=rec.id,
        match_id=rec.match_id,
        lost_item_id=rec.lost_item_id,
        found_item_id=rec.found_item_id,
        claimant_id=rec.claimant_id,
        claimant_name=claimant.full_name if claimant else "Student",
        approved_by=rec.approved_by,
        status=rec.status,
        handover_location=rec.handover_location,
        handover_time=rec.handover_time,
        notes=rec.notes,
        recovered_at=rec.recovered_at,
        created_at=rec.created_at,
    )


@router.get("/config", response_model=OrchestratorConfigOut)
def get_config(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return orchestrator.get_or_create_config(db)


@router.put("/config", response_model=OrchestratorConfigOut)
def update_config(
    payload: OrchestratorConfigUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    total = (
        payload.image_weight
        + payload.description_weight
        + payload.location_weight
        + payload.time_weight
    )
    if total <= 0:
        raise HTTPException(status_code=400, detail="Sum of weights must be greater than 0.")

    cfg = orchestrator.get_or_create_config(db)
    cfg.image_weight = round(payload.image_weight / total, 4)
    cfg.description_weight = round(payload.description_weight / total, 4)
    cfg.location_weight = round(payload.location_weight / total, 4)
    cfg.time_weight = round(payload.time_weight / total, 4)
    cfg.min_match_threshold = payload.min_match_threshold
    cfg.high_confidence_threshold = payload.high_confidence_threshold
    cfg.medium_confidence_threshold = payload.medium_confidence_threshold
    db.commit()
    db.refresh(cfg)

    # Re-evaluate active items with updated weights
    orchestrator.run_full_scan(db, notify_on_new=False)
    return cfg
