from pydantic import BaseModel, model_validator
from datetime import date, datetime
from typing import List, Optional

class FeasibilityInput(BaseModel):
    # Event information
    title: str
    start_date: date
    end_date: date
    mode: str
    scope: str
    estimated_total_cost: float
    sponsor_funding: float
    sponsor_funding_confirmed: bool
    volunteers_required: int
    venue_required: bool
    venue_status: str
    created_at: Optional[datetime] = None

    # Response information
    positive_votes: int
    negative_votes: int
    total_vote_responses: int
    eligible_user_count: int
    available_volunteers: int
    unavailable_members: int
    total_availability_responses: int

    # Configuration
    maximum_club_contribution: float = 2000.0
    rule_version: str = "1.0"

    @model_validator(mode='after')
    def validate_inputs(self) -> 'FeasibilityInput':
        if self.start_date > self.end_date:
            raise ValueError("end_date cannot be before start_date")
        if (self.end_date - self.start_date).days > 1:
            raise ValueError("Duration longer than two days is not supported")
        if self.estimated_total_cost < 0:
            raise ValueError("estimated_total_cost cannot be negative")
        if self.sponsor_funding < 0:
            raise ValueError("sponsor_funding cannot be negative")
        if self.sponsor_funding > self.estimated_total_cost:
            raise ValueError("sponsor_funding cannot be greater than estimated_total_cost")
        if self.volunteers_required < 0:
            raise ValueError("volunteers_required cannot be negative")
        if self.positive_votes < 0 or self.negative_votes < 0:
            raise ValueError("vote counts cannot be negative")
        if self.positive_votes + self.negative_votes > self.total_vote_responses:
            raise ValueError("Inconsistent vote totals")
        if self.available_volunteers < 0 or self.unavailable_members < 0:
            raise ValueError("availability counts cannot be negative")
        if self.available_volunteers + self.unavailable_members > self.total_availability_responses:
            raise ValueError("Inconsistent availability totals")
        if self.eligible_user_count <= 0:
            raise ValueError("eligible_user_count must be positive")
        if self.mode not in ["online", "offline"]:
            raise ValueError("Unsupported mode")
        if self.scope not in ["intra_university", "inter_university", "public"]:
            raise ValueError("Unsupported scope")
        valid_venue_statuses = [
            "confirmed", "member_can_reserve", "available_not_reserved", 
            "approval_required", "no_venue_identified", "not_applicable"
        ]
        if self.venue_status not in valid_venue_statuses:
            raise ValueError("Unsupported venue status")
        return self

class FeasibilityResult(BaseModel):
    # Metadata
    rule_version: str
    currency: str
    maximum_club_contribution: float

    # Calculated inputs
    duration_days: int
    net_club_cost: float
    positive_vote_ratio: float
    vote_participation_rate: float
    volunteer_coverage_ratio: float
    volunteer_shortage: int
    volunteer_surplus: int

    # Component scores
    council_support_score: float
    volunteer_score: float
    calendar_score: float
    venue_score: float
    cost_score: float

    # Totals
    raw_total_score: float
    final_score: float
    maximum_score: float

    # Classification
    feasibility_level: str
    hard_rule_applied: bool

    # Explanation lists
    hard_rule_violations: List[str]
    positive_factors: List[str]
    concerns: List[str]
    missing_requirements: List[str]
    suggestions: List[str]

    # Conclusion
    advisory_conclusion: str

def clamp(value: float, min_val: float, max_val: float) -> float:
    return max(min_val, min(value, max_val))

def in_period(d: date, start_month: int, start_day: int, end_month: int, end_day: int) -> bool:
    # Wrap-around periods (e.g. Dec-Jan)
    if end_month < start_month:
        if d.month == start_month and d.day >= start_day:
            return True
        if d.month > start_month:
            return True
        if d.month == end_month and d.day <= end_day:
            return True
        if d.month < end_month:
            return True
        return False
    else:
        # Normal periods
        if d.month < start_month or d.month > end_month:
            return False
        if d.month == start_month and d.day < start_day:
            return False
        if d.month == end_month and d.day > end_day:
            return False
        return True

def get_calendar_status(d: date):
    # Academic exam periods: May 20-Jun 10, Nov 20-Dec 10
    if in_period(d, 5, 20, 6, 10) or in_period(d, 11, 20, 12, 10):
        return "exam"
    # Vacation periods: Jun 11-Aug 31, Dec 11-Jan 31
    if in_period(d, 6, 11, 8, 31) or in_period(d, 12, 11, 1, 31):
        return "vacation"
    return "normal"

def analyze_feasibility(input_data: FeasibilityInput) -> FeasibilityResult:
    violations = set()
    positives = set()
    concerns = set()
    missing = set()
    suggestions = set()

    # Derived inputs
    duration_days = (input_data.end_date - input_data.start_date).days + 1

    if input_data.total_vote_responses > 0:
        positive_vote_ratio = input_data.positive_votes / input_data.total_vote_responses
    else:
        positive_vote_ratio = 0.0

    vote_participation_rate = input_data.total_vote_responses / input_data.eligible_user_count

    if input_data.volunteers_required > 0:
        volunteer_coverage_ratio = input_data.available_volunteers / input_data.volunteers_required
    else:
        volunteer_coverage_ratio = 1.0

    volunteer_shortage = max(input_data.volunteers_required - input_data.available_volunteers, 0)
    volunteer_surplus = max(input_data.available_volunteers - input_data.volunteers_required, 0)

    confirmed_funding = input_data.sponsor_funding if input_data.sponsor_funding_confirmed else 0.0
    net_club_cost = max(input_data.estimated_total_cost - confirmed_funding, 0.0)

    # 1. Council Support Score
    council_support_score = clamp(25.0 * positive_vote_ratio * vote_participation_rate, 0.0, 25.0)
    
    if positive_vote_ratio >= 0.5 and vote_participation_rate >= 0.5:
        positives.add("Strong council support with meaningful participation.")
    else:
        if vote_participation_rate < 0.5:
            concerns.add("Low voting participation.")
            if input_data.scope in ["inter_university", "public"]:
                suggestions.add("Gather more council input before final decision for this wider-scope event.")
            else:
                suggestions.add("Gather more council votes.")
        if positive_vote_ratio < 0.5 and input_data.total_vote_responses > 0:
            concerns.add("Mixed or low council support.")

    # 2. Volunteer Score
    volunteer_score = clamp(25.0 * min(volunteer_coverage_ratio, 1.0), 0.0, 25.0)
    if volunteer_coverage_ratio >= 1.0:
        positives.add("Sufficient volunteer coverage.")
    else:
        concerns.add("Volunteer shortage.")
        missing.add("Additional volunteers needed.")
        suggestions.add(f"Recruit at least {volunteer_shortage} additional volunteers.")
        if input_data.scope in ["inter_university", "public"]:
            concerns.add("Volunteer shortage is particularly risky given the wider operational burden of this scope.")

    # 3. Calendar Score
    statuses = set()
    import datetime
    for i in range(duration_days):
        d = input_data.start_date + datetime.timedelta(days=i)
        statuses.add(get_calendar_status(d))
    
    calendar_score = 20.0
    if "exam" in statuses:
        calendar_score = 5.0
        concerns.add("Event overlaps with academic exam period.")
        suggestions.add("Consider rescheduling outside the exam period.")
    elif "vacation" in statuses:
        if input_data.mode == "online":
            calendar_score = min(calendar_score, 12.0)
            concerns.add("Reduced student availability during vacation.")
            suggestions.add("Confirm expected attendance for vacation period.")
        else:
            calendar_score = 0.0
            violations.add("Offline event during vacation period.")
            missing.add("Proposed date or mode must change.")
            suggestions.add("Move outside vacation or convert to an online event.")
    
    if calendar_score == 20.0:
        positives.add("Event is outside exam and vacation periods.")

    # 4. Venue Score
    if input_data.mode == "online":
        venue_score = 15.0
        positives.add("Online event does not require a physical venue.")
    else:
        if not input_data.venue_required:
            venue_score = 0.0
            violations.add("Offline event marked as not requiring a venue.")
            missing.add("Offline events must identify a valid venue requirement.")
        elif input_data.venue_status == "confirmed":
            venue_score = 15.0
            positives.add("Venue is confirmed.")
        elif input_data.venue_status == "member_can_reserve":
            venue_score = 12.0
            concerns.add("Venue still needs reservation.")
            suggestions.add("Confirm venue reservation.")
            if input_data.scope in ["inter_university", "public"]:
                concerns.add("Unconfirmed venue is a higher risk for broader attendance.")
        elif input_data.venue_status == "available_not_reserved":
            venue_score = 9.0
            concerns.add("Venue still needs reservation.")
            suggestions.add("Confirm venue reservation.")
            if input_data.scope in ["inter_university", "public"]:
                concerns.add("Unconfirmed venue is a higher risk for broader attendance.")
        elif input_data.venue_status == "approval_required":
            venue_score = 6.0
            concerns.add("Venue requires approval.")
            missing.add("Venue approval must be obtained.")
            if input_data.scope in ["inter_university", "public"]:
                concerns.add("Unconfirmed venue is a higher risk for broader attendance.")
        elif input_data.venue_status == "no_venue_identified":
            venue_score = 0.0
            violations.add("No venue identified for offline event.")
            missing.add("Suitable venue must be identified.")
        elif input_data.venue_status == "not_applicable":
            venue_score = 0.0
            violations.add("not_applicable is not a valid offline venue status.")
            missing.add("Provide a valid offline venue status.")
        else:
            venue_score = 0.0

    # 5. Cost Score
    cost_score = 15.0 * (1.0 - (net_club_cost / input_data.maximum_club_contribution))
    cost_score = clamp(cost_score, 0.0, 15.0)

    if net_club_cost > input_data.maximum_club_contribution:
        violations.add("Net club cost exceeds maximum contribution limit.")
        missing.add("Cost must be reduced or funding confirmed.")
        suggestions.add("Reduce event cost or obtain confirmed sponsorship.")
    elif net_club_cost == input_data.maximum_club_contribution:
        concerns.add("Cost is exactly at the practical contribution limit.")
    
    if net_club_cost == 0.0:
        positives.add("Low or zero net club cost.")

    if input_data.sponsor_funding > 0:
        if input_data.sponsor_funding_confirmed:
            positives.add("Confirmed sponsorship reduces club cost.")
        else:
            concerns.add("Unconfirmed sponsorship does not reduce net club cost.")
            suggestions.add("Secure sponsorship confirmation.")

    # Totals
    raw_total_score = round(council_support_score + volunteer_score + calendar_score + venue_score + cost_score, 2)
    has_hard_rule = len(violations) > 0
    final_score = raw_total_score
    
    if has_hard_rule:
        final_score = min(raw_total_score, 39.0)
        
    final_score = round(final_score, 2)

    if final_score >= 80:
        feasibility_level = "Highly feasible"
    elif final_score >= 60:
        feasibility_level = "Feasible with minor changes"
    elif final_score >= 40:
        feasibility_level = "Needs significant changes"
    else:
        feasibility_level = "Not feasible in current form"

    advisory_conclusion = (
        f"The event '{input_data.title}' has achieved a final advisory score of {final_score}/100, "
        f"classifying it as '{feasibility_level}'. "
        f"{'Hard-rule violations are present, requiring immediate attention. ' if has_hard_rule else ''}"
        f"Please note that this feasibility score is entirely advisory, and the Club President or Club In-charge retains full discretion over the final decision."
    )

    return FeasibilityResult(
        rule_version=input_data.rule_version,
        currency="AED",
        maximum_club_contribution=input_data.maximum_club_contribution,
        duration_days=duration_days,
        net_club_cost=round(net_club_cost, 2),
        positive_vote_ratio=round(positive_vote_ratio, 4),
        vote_participation_rate=round(vote_participation_rate, 4),
        volunteer_coverage_ratio=round(volunteer_coverage_ratio, 4),
        volunteer_shortage=volunteer_shortage,
        volunteer_surplus=volunteer_surplus,
        council_support_score=round(council_support_score, 2),
        volunteer_score=round(volunteer_score, 2),
        calendar_score=round(calendar_score, 2),
        venue_score=round(venue_score, 2),
        cost_score=round(cost_score, 2),
        raw_total_score=raw_total_score,
        final_score=final_score,
        maximum_score=100.0,
        feasibility_level=feasibility_level,
        hard_rule_applied=has_hard_rule,
        hard_rule_violations=sorted(list(violations)),
        positive_factors=sorted(list(positives)),
        concerns=sorted(list(concerns)),
        missing_requirements=sorted(list(missing)),
        suggestions=sorted(list(suggestions)),
        advisory_conclusion=advisory_conclusion
    )
