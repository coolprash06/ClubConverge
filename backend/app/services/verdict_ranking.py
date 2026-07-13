from typing import List, Dict, Any
from app.models.verdict import Verdict
from app.schemas.verdict import RankedVerdictResponse

def rank_verdicts(verdicts: List[Verdict]) -> List[RankedVerdictResponse]:
    valid_items = []
    
    for v in verdicts:
        sr = v.structured_result
        if not isinstance(sr, dict):
            raise ValueError(f"Malformed verdict data for verdict {v.id}: structured_result is not a dictionary.")
            
        required_fields = [
            ("final_score", (float, int)),
            ("positive_vote_ratio", (float, int)),
            ("volunteer_coverage_ratio", (float, int)),
            ("venue_score", (float, int)),
            ("net_club_cost", (float, int)),
            ("duration_days", int)
        ]
        
        for field, type_ in required_fields:
            val = sr.get(field)
            if val is None or not isinstance(val, type_):
                raise ValueError(f"Malformed verdict data for verdict {v.id}: missing or invalid {field}.")

        event = v.event
        
        valid_items.append({
            "verdict": v,
            "event": event,
            "final_score": float(sr["final_score"]),
            "positive_vote_ratio": float(sr["positive_vote_ratio"]),
            "volunteer_coverage_ratio": float(sr["volunteer_coverage_ratio"]),
            "venue_score": float(sr["venue_score"]),
            "net_club_cost": float(sr["net_club_cost"]),
            "duration_days": int(sr["duration_days"]),
            "created_at": event.created_at,
            "title": event.title.lower() if event.title else "",
            "sr": sr
        })
        
    valid_items.sort(key=lambda x: (
        -x["final_score"],
        -x["positive_vote_ratio"],
        -x["volunteer_coverage_ratio"],
        -x["venue_score"],
        x["net_club_cost"],
        x["duration_days"],
        x["created_at"].timestamp() if x["created_at"] else 0,
        x["title"]
    ))
    
    ranked_responses = []
    
    for i, item in enumerate(valid_items):
        v = item["verdict"]
        ev = item["event"]
        sr = item["sr"]
        
        tie_breaker_used = "None"
        if i > 0:
            prev = valid_items[i-1]
            if prev["final_score"] == item["final_score"]:
                if prev["positive_vote_ratio"] != item["positive_vote_ratio"]:
                    tie_breaker_used = "Higher positive-vote ratio"
                elif prev["volunteer_coverage_ratio"] != item["volunteer_coverage_ratio"]:
                    tie_breaker_used = "Better volunteer coverage"
                elif prev["venue_score"] != item["venue_score"]:
                    tie_breaker_used = "Better venue readiness"
                elif prev["net_club_cost"] != item["net_club_cost"]:
                    tie_breaker_used = "Lower net club cost"
                elif prev["duration_days"] != item["duration_days"]:
                    tie_breaker_used = "Shorter duration"
                elif prev["created_at"] != item["created_at"]:
                    tie_breaker_used = "Earlier event creation time"
                elif prev["title"] != item["title"]:
                    tie_breaker_used = "Alphabetical event title"
                else:
                    tie_breaker_used = "None"
        
        ranked_responses.append(RankedVerdictResponse(
            rank=i + 1,
            verdict_id=v.id,
            event_id=ev.id,
            event_title=ev.title,
            event_category=ev.category.value,
            event_mode=ev.mode.value,
            event_scope=ev.scope.value,
            final_score=item["final_score"],
            feasibility_level=sr.get("feasibility_level", ""),
            council_support_score=float(sr.get("council_support_score", 0.0)),
            volunteer_score=float(sr.get("volunteer_score", 0.0)),
            calendar_score=float(sr.get("calendar_score", 0.0)),
            venue_score=float(sr.get("venue_score", 0.0)),
            cost_score=float(sr.get("cost_score", 0.0)),
            positive_vote_ratio=item["positive_vote_ratio"],
            volunteer_coverage_ratio=item["volunteer_coverage_ratio"],
            net_club_cost=item["net_club_cost"],
            duration_days=item["duration_days"],
            positive_factors=sr.get("positive_factors", []),
            concerns=sr.get("concerns", []),
            missing_requirements=sr.get("missing_requirements", []),
            suggestions=sr.get("suggestions", []),
            advisory_conclusion=sr.get("advisory_conclusion", ""),
            ai_verdict=v.ai_verdict,
            ai_verdict_status=v.ai_verdict_status,
            analyzed_by=v.analyzed_by,
            analyzed_by_name=v.analyzer.full_name if v.analyzer else "",
            analyzed_at=v.analyzed_at,
            rule_version=v.rule_version,
            tie_breaker_used=tie_breaker_used
        ))
        
    return ranked_responses
