import pytest
import json
from datetime import date
from app.services.feasibility_engine import FeasibilityInput, analyze_feasibility, clamp

def base_input():
    return FeasibilityInput(
        title="Test Event",
        start_date=date(2025, 3, 1), # Normal date
        end_date=date(2025, 3, 1),
        mode="online",
        scope="intra_university",
        estimated_total_cost=0.0,
        sponsor_funding=0.0,
        sponsor_funding_confirmed=False,
        volunteers_required=0,
        venue_required=False,
        venue_status="not_applicable",
        positive_votes=11,
        negative_votes=0,
        total_vote_responses=11,
        eligible_user_count=11,
        available_volunteers=0,
        unavailable_members=0,
        total_availability_responses=0
    )

# --- Council Support Tests ---

def test_no_votes_gives_zero():
    inp = base_input()
    inp.positive_votes = 0
    inp.negative_votes = 0
    inp.total_vote_responses = 0
    res = analyze_feasibility(inp)
    assert res.council_support_score == 0.0

def test_one_positive_vote_with_low_participation():
    inp = base_input()
    inp.positive_votes = 1
    inp.negative_votes = 0
    inp.total_vote_responses = 1
    res = analyze_feasibility(inp)
    assert res.council_support_score == pytest.approx(25.0 * 1.0 * (1.0 / 11.0), 0.01)

def test_all_11_positive_votes():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.council_support_score == 25.0

def test_mixed_votes():
    inp = base_input()
    inp.positive_votes = 5
    inp.negative_votes = 5
    inp.total_vote_responses = 10
    res = analyze_feasibility(inp)
    assert res.council_support_score == pytest.approx(25.0 * 0.5 * (10 / 11.0), 0.01)

def test_missing_votes_not_negative():
    inp = base_input()
    inp.positive_votes = 5
    inp.negative_votes = 0
    inp.total_vote_responses = 5
    res = analyze_feasibility(inp)
    # participation is 5/11, ratio is 1.0
    assert res.council_support_score == pytest.approx(25.0 * 1.0 * (5.0 / 11.0), 0.01)

def test_participation_affects_score():
    inp1 = base_input()
    inp1.positive_votes = 5
    inp1.negative_votes = 0
    inp1.total_vote_responses = 5
    
    res1 = analyze_feasibility(inp1)
    # If participation wasn't considered, score would be 25.0 since ratio is 1.0.
    # Because participation is 5/11, it lowers the score.
    assert res1.council_support_score < 25.0
    assert res1.council_support_score == pytest.approx(25.0 * 1.0 * (5.0 / 11.0), 0.01)

def test_zero_total_responses():
    inp = base_input()
    inp.positive_votes = 0
    inp.negative_votes = 0
    inp.total_vote_responses = 0
    res = analyze_feasibility(inp)
    assert res.council_support_score == 0.0

# --- Volunteer Tests ---

def test_full_volunteer_coverage():
    inp = base_input()
    inp.volunteers_required = 5
    inp.available_volunteers = 5
    res = analyze_feasibility(inp)
    assert res.volunteer_score == 25.0

def test_partial_coverage():
    inp = base_input()
    inp.volunteers_required = 10
    inp.available_volunteers = 5
    res = analyze_feasibility(inp)
    assert res.volunteer_score == 12.5

def test_overstaffing_capped():
    inp = base_input()
    inp.volunteers_required = 5
    inp.available_volunteers = 10
    res = analyze_feasibility(inp)
    assert res.volunteer_score == 25.0

def test_shortage_calculated_correctly():
    inp = base_input()
    inp.volunteers_required = 10
    inp.available_volunteers = 5
    res = analyze_feasibility(inp)
    assert res.volunteer_shortage == 5

def test_surplus_calculated_correctly():
    inp = base_input()
    inp.volunteers_required = 5
    inp.available_volunteers = 10
    res = analyze_feasibility(inp)
    assert res.volunteer_surplus == 5

def test_zero_volunteers_required():
    inp = base_input()
    inp.volunteers_required = 0
    inp.available_volunteers = 0
    res = analyze_feasibility(inp)
    assert res.volunteer_score == 25.0

def test_non_responses_not_unavailable():
    inp = base_input()
    inp.volunteers_required = 5
    inp.available_volunteers = 5
    inp.unavailable_members = 0
    inp.total_availability_responses = 5
    # Even though 6 didn't respond, we don't treat them as unavailable to lower the score
    res = analyze_feasibility(inp)
    assert res.volunteer_score == 25.0

# --- Calendar Tests ---

def test_normal_date_gives_20():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.calendar_score == 20.0

def test_may_june_exam():
    inp = base_input()
    inp.start_date = date(2025, 5, 25)
    inp.end_date = date(2025, 5, 25)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 5.0

def test_nov_dec_exam():
    inp = base_input()
    inp.start_date = date(2025, 12, 1)
    inp.end_date = date(2025, 12, 1)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 5.0

def test_online_summer_vacation():
    inp = base_input()
    inp.start_date = date(2025, 7, 1)
    inp.end_date = date(2025, 7, 1)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 12.0
    assert not res.hard_rule_applied

def test_offline_summer_vacation():
    inp = base_input()
    inp.start_date = date(2025, 7, 1)
    inp.end_date = date(2025, 7, 1)
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "confirmed"
    res = analyze_feasibility(inp)
    assert res.calendar_score == 0.0
    assert res.hard_rule_applied

def test_online_dec_jan_vacation():
    inp = base_input()
    inp.start_date = date(2025, 1, 10)
    inp.end_date = date(2025, 1, 10)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 12.0

def test_offline_jan_vacation():
    inp = base_input()
    inp.start_date = date(2025, 1, 10)
    inp.end_date = date(2025, 1, 10)
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "confirmed"
    res = analyze_feasibility(inp)
    assert res.calendar_score == 0.0
    assert res.hard_rule_applied

def test_two_day_overlap_exam():
    inp = base_input()
    inp.start_date = date(2025, 5, 19)
    inp.end_date = date(2025, 5, 20)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 5.0

def test_two_day_overlap_vacation():
    inp = base_input()
    inp.start_date = date(2025, 8, 31)
    inp.end_date = date(2025, 9, 1) # Aug 31 is vacation, Sept 1 is normal
    res = analyze_feasibility(inp)
    assert res.calendar_score == 12.0 # online vacation is 12, normal is 20, 12 is restrictive

def test_normal_year_boundary():
    inp = base_input()
    inp.start_date = date(2025, 12, 31)
    inp.end_date = date(2026, 1, 1)
    res = analyze_feasibility(inp)
    assert res.calendar_score == 12.0 # It's vacation

# --- Venue Tests ---

def test_online_venue_score():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.venue_score == 15.0

def test_offline_confirmed():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "confirmed"
    res = analyze_feasibility(inp)
    assert res.venue_score == 15.0

def test_member_can_reserve():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "member_can_reserve"
    res = analyze_feasibility(inp)
    assert res.venue_score == 12.0

def test_available_not_reserved():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "available_not_reserved"
    res = analyze_feasibility(inp)
    assert res.venue_score == 9.0

def test_approval_required():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "approval_required"
    res = analyze_feasibility(inp)
    assert res.venue_score == 6.0

def test_no_venue_identified():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "no_venue_identified"
    res = analyze_feasibility(inp)
    assert res.venue_score == 0.0
    assert res.hard_rule_applied

def test_offline_not_applicable():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "not_applicable"
    res = analyze_feasibility(inp)
    assert res.venue_score == 0.0
    assert res.hard_rule_applied

def test_offline_venue_required_false():
    inp = base_input()
    inp.mode = "offline"
    inp.venue_required = False
    inp.venue_status = "not_applicable"
    res = analyze_feasibility(inp)
    assert res.venue_score == 0.0
    assert res.hard_rule_applied

# --- Cost Tests ---

def test_zero_net_cost():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.cost_score == 15.0

def test_aed_1000_net_cost():
    inp = base_input()
    inp.estimated_total_cost = 1000.0
    res = analyze_feasibility(inp)
    assert res.cost_score == 7.5

def test_aed_2000_net_cost():
    inp = base_input()
    inp.estimated_total_cost = 2000.0
    res = analyze_feasibility(inp)
    assert res.cost_score == 0.0
    assert not res.hard_rule_applied

def test_more_than_2000():
    inp = base_input()
    inp.estimated_total_cost = 2001.0
    res = analyze_feasibility(inp)
    assert res.cost_score == 0.0
    assert res.hard_rule_applied

def test_confirmed_funding_reduces_net_cost():
    inp = base_input()
    inp.estimated_total_cost = 2500.0
    inp.sponsor_funding = 1500.0
    inp.sponsor_funding_confirmed = True
    res = analyze_feasibility(inp)
    assert res.net_club_cost == 1000.0
    assert res.cost_score == 7.5
    assert not res.hard_rule_applied

def test_unconfirmed_funding_does_not_reduce():
    inp = base_input()
    inp.estimated_total_cost = 2500.0
    inp.sponsor_funding = 1500.0
    inp.sponsor_funding_confirmed = False
    res = analyze_feasibility(inp)
    assert res.net_club_cost == 2500.0
    assert res.cost_score == 0.0
    assert res.hard_rule_applied

def test_cost_score_clamped():
    inp = base_input()
    inp.estimated_total_cost = 3000.0
    res = analyze_feasibility(inp)
    assert res.cost_score == 0.0

def test_net_cost_not_negative():
    inp = base_input()
    inp.estimated_total_cost = 1000.0
    inp.sponsor_funding = 1000.0
    inp.sponsor_funding_confirmed = True
    res = analyze_feasibility(inp)
    assert res.net_club_cost == 0.0

# --- Final Result Tests ---

def test_component_scores_total_correctly():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.raw_total_score == res.council_support_score + res.volunteer_score + res.calendar_score + res.venue_score + res.cost_score

def test_no_hard_violations_not_capped():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.raw_total_score == 100.0
    assert res.final_score == 100.0

def test_hard_violation_capped():
    inp = base_input()
    inp.estimated_total_cost = 3000.0
    res = analyze_feasibility(inp)
    # Raw score should be 25 + 25 + 20 + 15 + 0 = 85
    assert res.raw_total_score == 85.0
    assert res.final_score == 39.0

def test_hard_rule_report_has_positives():
    inp = base_input()
    inp.estimated_total_cost = 3000.0
    res = analyze_feasibility(inp)
    assert len(res.positive_factors) > 0

def test_highly_feasible():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.feasibility_level == "Highly feasible"

def test_feasible_minor_changes():
    inp = base_input()
    inp.positive_votes = 11
    inp.total_vote_responses = 11
    inp.start_date = date(2025, 7, 1) # Vacation, online -> 12 points
    inp.end_date = date(2025, 7, 1)
    inp.estimated_total_cost = 1000.0 # 7.5 points
    res = analyze_feasibility(inp)
    # Total: 25 + 25 + 12 + 15 + 7.5 = 84.5 -> Highly Feasible. Let's lower it.
    inp.positive_votes = 5
    inp.total_vote_responses = 10 # 25 * 0.5 * 10/11 = 11.36
    res2 = analyze_feasibility(inp)
    # Total: 11.36 + 25 + 12 + 15 + 7.5 = 70.86
    assert res2.feasibility_level == "Feasible with minor changes"

def test_needs_significant_changes():
    inp = base_input()
    inp.positive_votes = 1
    inp.total_vote_responses = 2 # 25 * 0.5 * 2/11 = 2.27
    inp.start_date = date(2025, 5, 25) # exam -> 5
    inp.end_date = date(2025, 5, 25)
    inp.estimated_total_cost = 1500.0 # 15 * 0.25 = 3.75
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "approval_required" # 6
    res = analyze_feasibility(inp)
    # Total: 2.27 + 25 + 5 + 6 + 3.75 = 42.02
    assert res.feasibility_level == "Needs significant changes"

def test_not_feasible():
    inp = base_input()
    inp.estimated_total_cost = 3000.0
    res = analyze_feasibility(inp)
    assert res.feasibility_level == "Not feasible in current form"

def test_output_is_json_serializable():
    inp = base_input()
    res = analyze_feasibility(inp)
    json.dumps(res.model_dump())

def test_explanation_lists_no_duplicates():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert len(res.positive_factors) == len(set(res.positive_factors))

def test_advisory_conclusion():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert "advisory" in res.advisory_conclusion
    assert "approved" not in res.advisory_conclusion.lower()
    assert "rejected" not in res.advisory_conclusion.lower()

def test_metadata_returned():
    inp = base_input()
    res = analyze_feasibility(inp)
    assert res.rule_version == "1.0"
    assert res.currency == "AED"
    assert res.maximum_score == 100.0

# --- Validation Tests ---

def test_end_before_start_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.start_date = date(2025, 3, 2)
        inp.end_date = date(2025, 3, 1)
        inp.validate_inputs()

def test_duration_longer_than_two_days_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.start_date = date(2025, 3, 1)
        inp.end_date = date(2025, 3, 3)
        inp.validate_inputs()

def test_negative_cost_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.estimated_total_cost = -1.0
        inp.validate_inputs()

def test_negative_funding_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.sponsor_funding = -1.0
        inp.validate_inputs()

def test_funding_greater_than_cost_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.estimated_total_cost = 100.0
        inp.sponsor_funding = 200.0
        inp.validate_inputs()

def test_negative_volunteer_requirement_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.volunteers_required = -1
        inp.validate_inputs()

def test_negative_vote_counts_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.positive_votes = -1
        inp.validate_inputs()

def test_inconsistent_vote_totals_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.positive_votes = 5
        inp.negative_votes = 5
        inp.total_vote_responses = 5
        inp.validate_inputs()

def test_inconsistent_availability_totals_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.available_volunteers = 5
        inp.unavailable_members = 5
        inp.total_availability_responses = 5
        inp.validate_inputs()

def test_unsupported_mode_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.mode = "hybrid"
        inp.validate_inputs()

def test_unsupported_scope_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.scope = "global"
        inp.validate_inputs()

def test_unsupported_venue_status_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.venue_status = "maybe"
        inp.validate_inputs()

def test_invalid_eligible_user_count_rejected():
    with pytest.raises(ValueError):
        inp = base_input()
        inp.eligible_user_count = 0
        inp.validate_inputs()

# --- Scope-aware Messages Tests ---

def test_public_event_volunteer_shortage():
    inp = base_input()
    inp.scope = "public"
    inp.volunteers_required = 10
    inp.available_volunteers = 5
    res = analyze_feasibility(inp)
    assert any("wider operational burden" in concern for concern in res.concerns)

def test_inter_university_unconfirmed_venue():
    inp = base_input()
    inp.scope = "inter_university"
    inp.mode = "offline"
    inp.venue_required = True
    inp.venue_status = "approval_required"
    res = analyze_feasibility(inp)
    assert any("higher risk for broader attendance" in concern for concern in res.concerns)

def test_low_participation_suggests_more_input():
    inp = base_input()
    inp.scope = "inter_university"
    inp.positive_votes = 1
    inp.negative_votes = 0
    inp.total_vote_responses = 1
    res = analyze_feasibility(inp)
    assert any("Gather more council input before final decision" in suggestion for suggestion in res.suggestions)

