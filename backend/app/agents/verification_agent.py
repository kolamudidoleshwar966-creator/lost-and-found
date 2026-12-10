from typing import Any, Dict, List
from sqlalchemy.orm import Session

from app.agents.nlp_agent import nlp_agent
from app.models.models import (
    AIMatch,
    FoundItem,
    LostItem,
    VerificationQuestion,
    VerificationResponse,
)


CATEGORY_QUESTIONS = {
    "electronics": (
        "What lock-screen wallpaper, protective case detail, sticker, or last 4 characters of the serial/engraving identifies this device?",
        "serial_or_brand",
    ),
    "bags & backpacks": (
        "List 2-3 specific items inside the bag/pockets, or describe any keychain, pin, or tag attached to it.",
        "contents",
    ),
    "wallets & id cards": (
        "Name two cards, photos, or specific ID/membership details inside the wallet (no need to share full sensitive numbers).",
        "contents",
    ),
    "keys & access cards": (
        "Describe the exact keychain, fob color, lanyard text, or number of keys on the ring.",
        "identifying_mark",
    ),
    "water bottles & accessories": (
        "Describe any stickers, dents, engraving, or lid style that uniquely marks this item.",
        "identifying_mark",
    ),
}


class OwnershipVerificationAgent:
    """
    Ownership Verification Agent:
    - Generates private verification questions when a potential match is identified.
    - Never reveals confidential found-item details to the claimant.
    - Scores claimant responses against confidential found-item details & lost-item
      private details using semantic NLP + keyword overlap.
    - Routes all cases through administrator verification (never auto-approves solely on score).
    """

    def ensure_questions_for_match(
        self,
        db: Session,
        match: AIMatch,
        lost_item: LostItem,
        found_item: FoundItem,
    ) -> List[VerificationQuestion]:
        existing = (
            db.query(VerificationQuestion)
            .filter(VerificationQuestion.match_id == match.id)
            .all()
        )
        if existing:
            return existing

        cat_key = (found_item.category or "").lower().strip()
        q1_text, q1_cat = CATEGORY_QUESTIONS.get(
            cat_key,
            (
                "Describe a unique physical mark, scratch, engraving, sticker, or hidden detail on this item that isn't visible in public photos.",
                "identifying_mark",
            ),
        )

        questions = [
            VerificationQuestion(
                match_id=match.id,
                question_text=q1_text,
                expected_hint=found_item.private_details or "",
                category=q1_cat,
            ),
            VerificationQuestion(
                match_id=match.id,
                question_text=(
                    "Where exactly were you when you last had the item, and is there any secondary detail (contents, accessory, or pouch) stored with it?"
                ),
                expected_hint=f"{found_item.location_name} {found_item.private_details or ''}",
                category="circumstance",
            ),
        ]
        for q in questions:
            db.add(q)
        db.flush()
        return questions

    def evaluate_submission(
        self,
        db: Session,
        match: AIMatch,
        lost_item: LostItem,
        found_item: FoundItem,
        user_id: int,
        answers: List[Dict[str, Any]],
        additional_details: str = "",
    ) -> Dict[str, Any]:
        reference_secret = " ".join(
            part for part in [
                found_item.private_details or "",
                lost_item.identifying_details or "",
                found_item.description or "",
            ] if part
        ).strip()

        saved_responses: List[VerificationResponse] = []
        scores: List[float] = []

        for ans in answers:
            q_id = ans["question_id"]
            ans_text = ans["answer_text"].strip()
            combined_claim = f"{ans_text} {ans.get('additional_details') or ''} {additional_details or ''}".strip()

            if found_item.private_details:
                comp = nlp_agent.compare(
                    lost_name=lost_item.item_name,
                    lost_category=lost_item.category,
                    lost_desc=combined_claim,
                    lost_emb=None,
                    lost_kw=None,
                    found_name=found_item.item_name,
                    found_category=found_item.category,
                    found_desc=found_item.private_details,
                    found_emb=None,
                    found_kw=None,
                )
                # Direct token match against private details
                claim_tokens = set(nlp_agent.tokenize(combined_claim))
                secret_tokens = set(nlp_agent.tokenize(found_item.private_details))
                overlap = (
                    len(claim_tokens & secret_tokens) / max(1, len(secret_tokens))
                    if secret_tokens
                    else 0.0
                )
                ai_score = round(min(1.0, 0.55 * comp["score"] + 0.45 * min(1.0, overlap * 1.6)), 4)
            else:
                # Compare against general reference if finder left no private notes
                comp = nlp_agent.compare(
                    lost_name=lost_item.item_name,
                    lost_category=lost_item.category,
                    lost_desc=combined_claim,
                    lost_emb=None,
                    lost_kw=None,
                    found_name=found_item.item_name,
                    found_category=found_item.category,
                    found_desc=reference_secret or found_item.description,
                    found_emb=None,
                    found_kw=None,
                )
                ai_score = round(min(1.0, comp["score"]), 4)

            if ai_score >= 0.70:
                assessment = (
                    f"Strong alignment ({round(ai_score * 100)}%) with confidential item details. "
                    "Recommended for Admin approval."
                )
            elif ai_score >= 0.45:
                assessment = (
                    f"Moderate alignment ({round(ai_score * 100)}%). "
                    "Admin manual review required to confirm ownership."
                )
            else:
                assessment = (
                    f"Low alignment ({round(ai_score * 100)}%) with recorded private details. "
                    "Admin manual review required."
                )

            resp = VerificationResponse(
                match_id=match.id,
                question_id=q_id,
                user_id=user_id,
                answer_text=ans_text,
                additional_details=ans.get("additional_details") or additional_details,
                ai_confidence_score=ai_score,
                ai_assessment=assessment,
                admin_decision="pending",
            )
            db.add(resp)
            saved_responses.append(resp)
            scores.append(ai_score)

        avg_score = round(sum(scores) / max(1, len(scores)), 4)
        match.verification_status = "pending_admin"
        match.status = "verification_requested"
        lost_item.status = "verification_pending"
        found_item.status = "verification_pending"
        db.flush()

        return {
            "average_ai_confidence": avg_score,
            "requires_admin_review": True,
            "responses": saved_responses,
        }


verification_agent = OwnershipVerificationAgent()
