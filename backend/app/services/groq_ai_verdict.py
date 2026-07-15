import logging
import json
from typing import Optional, Tuple
from groq import Groq, APIError, APITimeoutError, APIConnectionError, RateLimitError
from app.config import settings

logger = logging.getLogger(__name__)

def validate_ai_verdict(text: str, event_title: str, structured_result: dict) -> bool:
    text_lower = text.lower()
    
    # 1. Must be non-empty and reasonable length
    if not text or len(text.strip()) == 0 or len(text) > 3000:
        logger.warning(f"Validation Failed: length check. Length: {len(text) if text else 0}")
        return False
        
    # 2. Must mention event title (case insensitive)
    if event_title.lower() not in text_lower:
        logger.warning(f"Validation Failed: event title '{event_title.lower()}' not in text")
        return False
        
    # 3. Semantic check of feasibility level based on normalized known categories
    level_lower = structured_result['feasibility_level'].lower()
    
    if level_lower == "not feasible in current form":
        if "not feasible" not in text_lower and "unfeasible" not in text_lower:
            return False
        if "highly feasible" in text_lower or "recommended for approval" in text_lower or "should be approved" in text_lower:
            return False
            
    elif level_lower == "needs significant changes":
        if "significant" not in text_lower and "major" not in text_lower:
            return False
        if "change" not in text_lower and "revision" not in text_lower and "adjustment" not in text_lower:
            return False
        if "highly feasible" in text_lower:
            return False
            
    elif level_lower == "feasible with minor changes":
        if "feasible" not in text_lower:
            return False
        if "minor" not in text_lower and "small" not in text_lower:
            return False
        if "not feasible" in text_lower and "without" not in text_lower:
            return False
            
    elif level_lower == "highly feasible":
        if "feasible" not in text_lower:
            return False
        if "not feasible" in text_lower:
            return False
            
    else:
        # Fallback to strict check for legacy/unknown categories
        if level_lower not in text_lower:
            return False
            
    # 4. Must not claim official approval/rejection
    prohibited_phrases = [
        "officially approved",
        "approved by the system",
        "officially rejected",
        "the event has been authorized",
        "the event is definitively accepted",
        "is officially approved",
        "is officially rejected"
    ]
    if any(phrase in text_lower for phrase in prohibited_phrases):
        logger.warning(f"Validation Failed: prohibited phrase found")
        return False
        
    # 5. Check for altered score: it must contain the exact score.
    score_str = str(structured_result['final_score'])
    if score_str not in text:
        logger.warning(f"Validation Failed: exact score '{score_str}' not in text")
        return False
        
    # 6. Deterministically detectable contradiction of hard rules
    hard_rules = structured_result.get('hard_rule_violations', [])
    if len(hard_rules) > 0:
        if "no hard rule violations" in text_lower or "no rules violated" in text_lower:
            logger.warning(f"Validation Failed: contradiction of hard rules")
            return False
            
    logger.info("Validation Succeeded")
    return True

def generate_ai_verdict(event_title: str, structured_result: dict) -> Tuple[Optional[str], str]:
    if not settings.GROQ_ENABLED:
        return None, "disabled"
        
    if not settings.GROQ_API_KEY:
        return None, "unavailable"
        
    try:
        client = Groq(
            api_key=settings.GROQ_API_KEY,
            timeout=settings.GROQ_TIMEOUT_SECONDS
        )
        
        system_prompt = (
            "You are writing a separate advisory AI Verdict for a university club event.\n"
            "The deterministic Python analysis supplied to you is authoritative.\n"
            "You must not recalculate, modify, contradict, or replace its score, level, component scores, hard rules, or factual inputs.\n"
            "Write a concise professional interpretation covering:\n"
            "1. overall practicality;\n"
            "2. strongest positive factors;\n"
            "3. most important concerns;\n"
            "4. actions required before proceeding;\n"
            "5. what the President should consider.\n"
            "The verdict is advisory only.\n"
            "Do not claim official approval or rejection.\n"
            "Do not invent information.\n"
            "Return PLAIN TEXT ONLY. Do not use Markdown, asterisks, bolding, headings, or special formatting syntax."
        )
        
        data_to_send = {
            "event_title": event_title,
            "final_score": structured_result.get("final_score"),
            "feasibility_level": structured_result.get("feasibility_level"),
            "council_support_score": structured_result.get("council_support_score"),
            "volunteer_score": structured_result.get("volunteer_score"),
            "calendar_score": structured_result.get("calendar_score"),
            "venue_score": structured_result.get("venue_score"),
            "cost_score": structured_result.get("cost_score"),
            "hard_rule_violations": structured_result.get("hard_rule_violations"),
            "positive_factors": structured_result.get("positive_factors"),
            "concerns": structured_result.get("concerns"),
            "missing_requirements": structured_result.get("missing_requirements"),
            "suggestions": structured_result.get("suggestions"),
            "advisory_conclusion": structured_result.get("advisory_conclusion"),
            "rule_version": structured_result.get("rule_version")
        }
        
        user_prompt = f"Deterministic Analysis:\n{json.dumps(data_to_send, indent=2)}\n\nPlease provide the AI Verdict in 1-3 paragraphs."
        
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            model=settings.GROQ_MODEL,
            temperature=0.2,
            max_tokens=500
        )
        
        if not response.choices or not response.choices[0].message.content:
            logger.error("Groq API returned empty response choices")
            return None, "unavailable"
            
        ai_text = response.choices[0].message.content.strip()
        logger.info(f"Groq API raw response length: {len(ai_text)}")
        logger.info(f"Groq API model used: {settings.GROQ_MODEL}")
        logger.info(f"Groq API raw response: {ai_text}")
        
        # Deterministic markdown cleanup
        ai_text = ai_text.replace("**", "").replace("__", "").replace("### ", "").replace("## ", "").replace("# ", "")
        
        if validate_ai_verdict(ai_text, event_title, structured_result):
            logger.info("AI Verdict validated successfully")
            return ai_text, "generated"
        else:
            logger.error("AI Verdict failed validation")
            return None, "invalid_response"
            
    except (APIError, APITimeoutError, APIConnectionError, RateLimitError) as e:
        logger.error(f"Groq API exception: {type(e).__name__} - {str(e)}")
        return None, "unavailable"
    except Exception as e:
        logger.error(f"Groq unknown exception: {type(e).__name__} - {str(e)}")
        return None, "unavailable"
