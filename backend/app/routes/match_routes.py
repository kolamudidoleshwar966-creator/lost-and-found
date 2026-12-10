from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.agents import notification_agent, orchestrator, verification_agent
from app.database.db import get_db
from app.models.models import (
    AIMatch,
    RecoveryRecord,
    User,
    VerificationQuestion,
)
from app.schemas.schemas import (
    AIMatchOut,
    VerificationQuestionOut,
    VerificationResponseOut,
    VerificationSubmissionIn,
)
from app.services.auth import get_current_user, get_optional_user
from app.services.item_serializer import serialize_found_item, serialize_lost_item

router = APIRouter(prefix="/api/matches", tags=["AI Matches & Verification"])


def serialize_match(match: AIMatch, viewer: Optional[User], db: Session) -> AIMatchOut:
    is_privileged = bool(
        viewer
        and (
            viewer.role == "admin"
            or viewer.id == match.lost_item.user_id
        )
    )
    questions = (
        [VerificationQuestionOut.model_validate(q) for q in match.questions]
        if is_privileged
        else []
    )

    q_map = {q.id: q.question_text for q in match.questions}
    responses: List[VerificationResponseOut] = []
    if is_privileged:
        for r in match.responses:
            responses.append(
                VerificationResponseOut(
                    id=r.id,
                    match_id=r.match_id,
                    question_id=r.question_id,
                    question_text=q_map.get(r.question_id),
                    user_id=r.user_id,
                    answer_text=r.answer_text,
                    additional_details=r.additional_details,
                    ai_confidence_score=r.ai_confidence_score,
                    ai_assessment=r.ai_assessment,
                    admin_decision=r.admin_decision,
                    admin_notes=r.admin_notes,
                    created_at=r.created_at,
                    reviewed_at=r.reviewed_at,
                )
            )

    return AIMatchOut(
        id=match.id,
        lost_item=serialize_lost_item(match.lost_item, viewer),
        found_item=serialize_found_item(match.found_item, viewer),
        image_similarity=match.image_similarity,
        description_similarity=match.description_similarity,
        location_similarity=match.location_similarity,
        time_similarity=match.time_similarity,
        overall_score=match.overall_score,
        confidence_level=match.confidence_level,
        weights_used=match.weights_used,
        explanation=match.explanation,
        status=match.status,
        verification_status=match.verification_status,
        questions=questions,
        responses=responses,
        created_at=match.created_at,
        updated_at=match.updated_at,
    )


@router.get("", response_model=List[AIMatchOut])
def list_matches(
    filter_by: str = Query(default="all"),
    mine_only: bool = Query(default=False),
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    q = db.query(AIMatch)

    if filter_by == "high":
        q = q.filter(AIMatch.confidence_level == "high")
    elif filter_by == "medium":
        q = q.filter(AIMatch.confidence_level == "medium")
    elif filter_by == "pending_verification":
        q = q.filter(AIMatch.verification_status.in_(["not_started", "pending_user", "pending_admin"]))
    elif filter_by == "verified":
        q = q.filter(AIMatch.verification_status == "verified")
    elif filter_by == "recovered":
        q = q.filter(AIMatch.status == "recovered")

    matches = q.order_by(AIMatch.overall_score.desc()).all()

    if mine_only:
        if not viewer:
            raise HTTPException(status_code=401, detail="Authentication required.")
        matches = [
            m
            for m in matches
            if m.lost_item.user_id == viewer.id or m.found_item.user_id == viewer.id
        ]

    return [serialize_match(m, viewer, db) for m in matches]


@router.get("/{match_id}", response_model=AIMatchOut)
def get_match(
    match_id: int,
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    match = db.query(AIMatch).filter(AIMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="AI Match not found.")
    return serialize_match(match, viewer, db)


@router.post("/{match_id}/verify", response_model=AIMatchOut)
def submit_verification(
    match_id: int,
    payload: VerificationSubmissionIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = db.query(AIMatch).filter(AIMatch.id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="AI Match not found.")

    if current_user.role != "admin" and match.lost_item.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the lost item reporter can submit ownership verification.",
        )

    if match.verification_status == "verified":
        raise HTTPException(status_code=400, detail="This match is already verified.")

    valid_q_ids = {
        q.id
        for q in db.query(VerificationQuestion).filter(VerificationQuestion.match_id == match.id).all()
    }
    for ans in payload.answers:
        if ans.question_id not in valid_q_ids:
            raise HTTPException(
                status_code=400,
                detail=f"Question {ans.question_id} does not belong to this match.",
            )

    result = verification_agent.evaluate_submission(
        db=db,
        match=match,
        lost_item=match.lost_item,
        found_item=match.found_item,
        user_id=current_user.id,
        answers=[a.model_dump() for a in payload.answers],
        additional_details=payload.additional_details or "",
    )

    # Create or update RecoveryRecord in 'requested' state
    recovery = (
        db.query(RecoveryRecord)
        .filter(RecoveryRecord.match_id == match.id)
        .first()
    )
    if not recovery:
        recovery = RecoveryRecord(
            match_id=match.id,
            lost_item_id=match.lost_item_id,
            found_item_id=match.found_item_id,
            claimant_id=current_user.id,
            status="requested",
            notes=f"AI verification alignment: {round(result['average_ai_confidence'] * 100)}%",
        )
        db.add(recovery)

    notification_agent.notify_user(
        db=db,
        user_id=current_user.id,
        title="Ownership Verification Submitted",
        message=(
            f"Your private verification answers for '{match.lost_item.item_name}' "
            "have been logged and queued for administrator review."
        ),
        notification_type="verification_requested",
        related_match_id=match.id,
    )
    notification_agent.notify_admins(
        db=db,
        title="Ownership Verification Pending Review",
        message=(
            f"{current_user.full_name} submitted verification answers for Match #{match.id} "
            f"({match.lost_item.item_name} ↔ {match.found_item.item_name}). "
            f"AI alignment: {round(result['average_ai_confidence'] * 100)}%."
        ),
        notification_type="admin_alert",
        related_match_id=match.id,
    )

    db.commit()
    db.refresh(match)
    return serialize_match(match, current_user, db)


@router.post("/rescan")
def rescan_all_matches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = orchestrator.run_full_scan(db, notify_on_new=False)
    return {"rescanned_matches": count}
