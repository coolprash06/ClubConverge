from app.services.feasibility_engine import FeasibilityResult

def render_verdict(title: str, result: FeasibilityResult) -> str:
    """
    Renders a deterministic, human-readable text block of the feasibility result.
    """
    parts = []
    parts.append(f"Event: {title}")
    parts.append(f"Score: {result.final_score}/100")
    parts.append(f"Level: {result.feasibility_level}")
    parts.append("")
    parts.append("Component Scores:")
    parts.append(f"- Council Support: {result.council_support_score}/25")
    parts.append(f"- Volunteer Coverage: {result.volunteer_score}/25")
    parts.append(f"- Calendar Suitability: {result.calendar_score}/20")
    parts.append(f"- Venue Readiness: {result.venue_score}/15")
    parts.append(f"- Cost Practicality: {result.cost_score}/15")
    parts.append("")
    
    if result.hard_rule_violations:
        parts.append("Hard-Rule Violations:")
        for v in result.hard_rule_violations:
            parts.append(f"- {v}")
        parts.append("")
        
    if result.positive_factors:
        parts.append("Positive Factors:")
        for p in result.positive_factors:
            parts.append(f"- {p}")
        parts.append("")
        
    if result.concerns:
        parts.append("Concerns:")
        for c in result.concerns:
            parts.append(f"- {c}")
        parts.append("")
        
    if result.missing_requirements:
        parts.append("Missing Requirements:")
        for m in result.missing_requirements:
            parts.append(f"- {m}")
        parts.append("")
        
    if result.suggestions:
        parts.append("Suggestions:")
        for s in result.suggestions:
            parts.append(f"- {s}")
        parts.append("")
        
    parts.append("Advisory Conclusion:")
    parts.append(result.advisory_conclusion)
    parts.append("")
    parts.append(f"Rule Version: {result.rule_version}")
    
    return "\n".join(parts)
