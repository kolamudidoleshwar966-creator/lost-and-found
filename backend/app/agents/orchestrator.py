from typing import Any, Dict, List, Optional, TypedDict
from sqlalchemy.orm import Session

from langgraph.graph import END, START, StateGraph

from app.agents.image_agent import image_agent
from app.agents.location_agent import location_agent
from app.agents.nlp_agent import nlp_agent
from app.agents.notification_agent import notification_agent
from app.agents.time_agent import time_agent
from app.agents.verification_agent import verification_agent
from app.models.models import AIMatch, FoundItem, LostItem, OrchestratorConfig


class PairEvaluationState(TypedDict, total=False):
    db: Session
    lost_item: LostItem
    found_item: FoundItem
    config: OrchestratorConfig
    image_result: Dict[str, Any]
    nlp_result: Dict[str, Any]
    location_result: Dict[str, Any]
    time_result: Dict[str, Any]
    overall_score: float
    confidence_level: str
    weights_used: Dict[str, float]
    explanation: Dict[str, Any]
    agent_trace: List[str]


class MultiAgentOrchestrator:
    """
    Central Multi-Agent Orchestrator powered by LangGraph StateGraph.
    Coordinates:
      1. Image Recognition Agent
      2. NLP Description Matching Agent
      3. Location Matching Agent
      4. Time Matching Agent
      5. Score Fusion & Ranking
      6. Ownership Verification Agent & Notification Agent
    """

    def __init__(self) -> None:
        self._graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(PairEvaluationState)

        def image_node(state: PairEvaluationState) -> Dict[str, Any]:
            lost = state["lost_item"]
            found = state["found_item"]
            res = image_agent.compare(
                lost.image_embedding,
                lost.image_features,
                found.image_embedding,
                found.image_features,
                lost.image_path,
                found.image_path,
            )
            trace = list(state.get("agent_trace", []))
            trace.append(f"ImageAgent: {round(res['score'] * 100, 1)}% ({res['model_used']})")
            return {"image_result": res, "agent_trace": trace}

        def nlp_node(state: PairEvaluationState) -> Dict[str, Any]:
            lost = state["lost_item"]
            found = state["found_item"]
            res = nlp_agent.compare(
                lost.item_name,
                lost.category,
                lost.description,
                lost.text_embedding,
                lost.extracted_keywords,
                found.item_name,
                found.category,
                found.description,
                found.text_embedding,
                found.extracted_keywords,
            )
            trace = list(state.get("agent_trace", []))
            trace.append(f"NLPAgent: {round(res['score'] * 100, 1)}% ({res['model_used']})")
            return {"nlp_result": res, "agent_trace": trace}

        def location_node(state: PairEvaluationState) -> Dict[str, Any]:
            lost = state["lost_item"]
            found = state["found_item"]
            res = location_agent.compare(
                state["db"],
                lost.location_name,
                lost.location_id,
                found.location_name,
                found.location_id,
            )
            trace = list(state.get("agent_trace", []))
            trace.append(f"LocationAgent: {round(res['score'] * 100, 1)}% ({res['relationship']})")
            return {"location_result": res, "agent_trace": trace}

        def time_node(state: PairEvaluationState) -> Dict[str, Any]:
            lost = state["lost_item"]
            found = state["found_item"]
            res = time_agent.compare(
                lost.lost_datetime,
                found.found_datetime,
                lost.date_lost,
                lost.time_lost,
                found.date_found,
                found.time_found,
            )
            trace = list(state.get("agent_trace", []))
            trace.append(f"TimeAgent: {round(res['score'] * 100, 1)}% ({res['reason']})")
            return {"time_result": res, "agent_trace": trace}

        def fusion_node(state: PairEvaluationState) -> Dict[str, Any]:
            cfg = state["config"]
            img_r = state["image_result"]
            nlp_r = state["nlp_result"]
            loc_r = state["location_result"]
            time_r = state["time_result"]

            w_img = float(cfg.image_weight)
            w_desc = float(cfg.description_weight)
            w_loc = float(cfg.location_weight)
            w_time = float(cfg.time_weight)

            # Re-normalize remaining modalities if one or both reports lack an image
            if not img_r.get("has_both_images"):
                w_img = 0.0

            total_w = w_img + w_desc + w_loc + w_time
            if total_w <= 1e-9:
                w_img, w_desc, w_loc, w_time = 0.0, 0.5, 0.25, 0.25
                total_w = 1.0

            nw_img = round(w_img / total_w, 4)
            nw_desc = round(w_desc / total_w, 4)
            nw_loc = round(w_loc / total_w, 4)
            nw_time = round(w_time / total_w, 4)

            overall = (
                nw_img * float(img_r["score"])
                + nw_desc * float(nlp_r["score"])
                + nw_loc * float(loc_r["score"])
                + nw_time * float(time_r["score"])
            )

            # Penalize incompatible categories if description similarity is low
            if not nlp_r.get("category_match") and nlp_r.get("score", 0.0) < 0.45:
                overall *= 0.72

            overall = round(max(0.0, min(1.0, overall)), 4)

            if overall >= cfg.high_confidence_threshold:
                confidence = "high"
            elif overall >= cfg.medium_confidence_threshold:
                confidence = "medium"
            else:
                confidence = "low"

            trace = list(state.get("agent_trace", []))
            trace.append(f"OrchestratorFusion: {round(overall * 100, 1)}% [{confidence.upper()}]")

            explanation = {
                "image_reason": img_r.get("reason"),
                "image_model": img_r.get("model_used"),
                "shared_visual_colors": img_r.get("shared_colors", []),
                "nlp_reason": nlp_r.get("reason"),
                "nlp_model": nlp_r.get("model_used"),
                "shared_brands": nlp_r.get("shared_brands", []),
                "shared_colors": nlp_r.get("shared_colors", []),
                "shared_attributes": nlp_r.get("shared_attributes", []),
                "shared_keywords": nlp_r.get("shared_keywords", []),
                "category_match": nlp_r.get("category_match", False),
                "location_reason": loc_r.get("reason"),
                "distance_meters": loc_r.get("distance_meters"),
                "time_reason": time_r.get("reason"),
                "delta_hours": time_r.get("delta_hours"),
                "causality_ok": time_r.get("causality_ok", True),
                "agent_trace": trace,
                "orchestrator_engine": "LangGraph StateGraph Multi-Agent Pipeline",
            }

            return {
                "overall_score": overall,
                "confidence_level": confidence,
                "weights_used": {
                    "image": nw_img,
                    "description": nw_desc,
                    "location": nw_loc,
                    "time": nw_time,
                },
                "explanation": explanation,
                "agent_trace": trace,
            }

        builder.add_node("image_agent", image_node)
        builder.add_node("nlp_agent", nlp_node)
        builder.add_node("location_agent", location_node)
        builder.add_node("time_agent", time_node)
        builder.add_node("fusion", fusion_node)

        builder.add_edge(START, "image_agent")
        builder.add_edge("image_agent", "nlp_agent")
        builder.add_edge("nlp_agent", "location_agent")
        builder.add_edge("location_agent", "time_agent")
        builder.add_edge("time_agent", "fusion")
        builder.add_edge("fusion", END)

        return builder.compile()

    @staticmethod
    def get_or_create_config(db: Session) -> OrchestratorConfig:
        cfg = db.query(OrchestratorConfig).first()
        if not cfg:
            cfg = OrchestratorConfig(
                image_weight=0.40,
                description_weight=0.30,
                location_weight=0.15,
                time_weight=0.15,
                min_match_threshold=0.46,
                high_confidence_threshold=0.70,
                medium_confidence_threshold=0.48,
            )
            db.add(cfg)
            db.commit()
            db.refresh(cfg)
        return cfg

    def evaluate_pair(
        self,
        db: Session,
        lost_item: LostItem,
        found_item: FoundItem,
        config: Optional[OrchestratorConfig] = None,
        notify_on_new: bool = True,
    ) -> Optional[AIMatch]:
        cfg = config or self.get_or_create_config(db)

        result = self._graph.invoke(
            {
                "db": db,
                "lost_item": lost_item,
                "found_item": found_item,
                "config": cfg,
                "agent_trace": [],
            }
        )

        overall = result["overall_score"]
        existing = (
            db.query(AIMatch)
            .filter(
                AIMatch.lost_item_id == lost_item.id,
                AIMatch.found_item_id == found_item.id,
            )
            .first()
        )

        if overall < cfg.min_match_threshold and not existing:
            return None

        is_new = existing is None
        match = existing or AIMatch(
            lost_item_id=lost_item.id,
            found_item_id=found_item.id,
            status="pending",
            verification_status="not_started",
        )

        match.image_similarity = float(result["image_result"]["score"])
        match.description_similarity = float(result["nlp_result"]["score"])
        match.location_similarity = float(result["location_result"]["score"])
        match.time_similarity = float(result["time_result"]["score"])
        match.overall_score = float(overall)
        match.confidence_level = result["confidence_level"]
        match.weights_used = result["weights_used"]
        match.explanation = result["explanation"]

        if is_new:
            db.add(match)
        db.flush()

        # Generate private ownership verification questions for the match
        verification_agent.ensure_questions_for_match(db, match, lost_item, found_item)

        if is_new and notify_on_new:
            if lost_item.status == "open":
                lost_item.status = "matched"
            if found_item.status == "available":
                found_item.status = "matched"

            pct = round(overall * 100)
            notification_agent.notify_user(
                db=db,
                user_id=lost_item.user_id,
                title=f"Potential AI Match Found ({pct}% est.)",
                message=(
                    f"Our multi-agent detective found a {result['confidence_level']}-confidence "
                    f"candidate for '{lost_item.item_name}' near {found_item.location_name}. "
                    "Note: similarity is an AI estimate, not proof of ownership. Complete private verification to claim."
                ),
                notification_type="match_found",
                related_match_id=match.id,
                related_item_type="lost",
                related_item_id=lost_item.id,
            )

        return match

    def run_for_lost_item(
        self, db: Session, lost_item: LostItem, notify_on_new: bool = True
    ) -> List[AIMatch]:
        cfg = self.get_or_create_config(db)
        candidates = (
            db.query(FoundItem)
            .filter(FoundItem.status.in_(["available", "matched"]))
            .all()
        )
        matches: List[AIMatch] = []
        for found in candidates:
            if found.user_id == lost_item.user_id:
                continue
            m = self.evaluate_pair(db, lost_item, found, cfg, notify_on_new=notify_on_new)
            if m:
                matches.append(m)
        db.commit()
        matches.sort(key=lambda x: x.overall_score, reverse=True)
        return matches

    def run_for_found_item(
        self, db: Session, found_item: FoundItem, notify_on_new: bool = True
    ) -> List[AIMatch]:
        cfg = self.get_or_create_config(db)
        candidates = (
            db.query(LostItem)
            .filter(LostItem.status.in_(["open", "matched"]))
            .all()
        )
        matches: List[AIMatch] = []
        for lost in candidates:
            if lost.user_id == found_item.user_id:
                continue
            m = self.evaluate_pair(db, lost, found_item, cfg, notify_on_new=notify_on_new)
            if m:
                matches.append(m)
        db.commit()
        matches.sort(key=lambda x: x.overall_score, reverse=True)
        return matches

    def run_full_scan(self, db: Session, notify_on_new: bool = False) -> int:
        cfg = self.get_or_create_config(db)
        lost_items = (
            db.query(LostItem)
            .filter(LostItem.status.in_(["open", "matched"]))
            .all()
        )
        found_items = (
            db.query(FoundItem)
            .filter(FoundItem.status.in_(["available", "matched"]))
            .all()
        )
        count = 0
        for lost in lost_items:
            for found in found_items:
                if lost.user_id == found.user_id:
                    continue
                m = self.evaluate_pair(db, lost, found, cfg, notify_on_new=notify_on_new)
                if m:
                    count += 1
        db.commit()
        return count


orchestrator = MultiAgentOrchestrator()
