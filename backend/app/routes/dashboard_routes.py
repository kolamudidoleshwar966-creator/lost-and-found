from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents import image_agent, nlp_agent, orchestrator
from app.database.db import get_db
from app.models.models import AIMatch, FoundItem, LostItem, RecoveryRecord, User
from app.services.auth import get_optional_user
from app.services.item_serializer import serialize_found_item, serialize_lost_item

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard_summary(
    viewer: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    total_lost = db.query(LostItem).count()
    total_found = db.query(FoundItem).count()
    total_matches = db.query(AIMatch).count()
    recovered_count = (
        db.query(RecoveryRecord).filter(RecoveryRecord.status == "recovered").count()
    )

    recent_lost = (
        db.query(LostItem).order_by(LostItem.created_at.desc()).limit(5).all()
    )
    recent_found = (
        db.query(FoundItem).order_by(FoundItem.created_at.desc()).limit(5).all()
    )
    recent_matches = (
        db.query(AIMatch).order_by(AIMatch.updated_at.desc()).limit(6).all()
    )

    cfg = orchestrator.get_or_create_config(db)

    ai_activity = [
        {
            "match_id": m.id,
            "lost_item_name": m.lost_item.item_name,
            "found_item_name": m.found_item.item_name,
            "overall_score": m.overall_score,
            "confidence_level": m.confidence_level,
            "verification_status": m.verification_status,
            "status": m.status,
            "location": m.found_item.location_name,
            "updated_at": m.updated_at,
            "agent_trace": (m.explanation or {}).get("agent_trace", []),
        }
        for m in recent_matches
    ]

    return {
        "stats": {
            "total_lost_items": total_lost,
            "total_found_items": total_found,
            "potential_matches": total_matches,
            "recovered_items": recovered_count,
        },
        "recent_lost_reports": [serialize_lost_item(i, viewer) for i in recent_lost],
        "recent_found_reports": [serialize_found_item(i, viewer) for i in recent_found],
        "ai_matching_activity": ai_activity,
        "agent_status": {
            "orchestrator": "LangGraph StateGraph Multi-Agent Pipeline",
            "image_model": image_agent.active_model_label,
            "nlp_model": nlp_agent.active_model_label,
            "weights": {
                "image": cfg.image_weight,
                "description": cfg.description_weight,
                "location": cfg.location_weight,
                "time": cfg.time_weight,
            },
        },
    }
