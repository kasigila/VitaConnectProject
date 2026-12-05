# Tests for the assessment logic. I kept these plain on purpose, each
# test is one case I actually care about and the name says what it is.
# If the triage rules change, these are the tests that should complain.

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from assessment import assess


def test_mild_short_symptoms_are_self_care():
    result = assess(["runny nose", "mild sore throat"], severity="mild", duration_days=1)
    assert result["triage_level"] == "self-care"


def test_moderate_symptoms_are_routine():
    result = assess(["headache", "tiredness"], severity="moderate", duration_days=1)
    assert result["triage_level"] == "routine"


def test_severe_symptoms_are_urgent():
    result = assess(["vomiting", "stomach pain"], severity="severe", duration_days=1)
    assert result["triage_level"] == "urgent"


def test_red_flag_goes_straight_to_emergency():
    result = assess(["chest pain"], severity="mild", duration_days=0)
    assert result["triage_level"] == "emergency"
    assert "chest pain" in result["red_flags_found"]


def test_difficulty_breathing_is_emergency_even_if_mild():
    # This is the case I care about most. Someone downplaying how they
    # feel should not talk the system out of taking it seriously.
    result = assess(["difficulty breathing"], severity="mild", duration_days=0)
    assert result["triage_level"] == "emergency"


def test_long_duration_moves_mild_case_up():
    result = assess(["cough"], severity="mild", duration_days=8)
    assert result["triage_level"] == "routine"


def test_low_oxygen_in_vitals_escalates_to_emergency():
    result = assess(
        ["tiredness"],
        severity="mild",
        duration_days=0,
        vitals={"blood_oxygen": 87, "systolic_bp": 120, "diastolic_bp": 80},
    )
    assert result["triage_level"] == "emergency"
    assert result["vitals_alerts"]


def test_high_blood_pressure_moves_level_up_one_step():
    result = assess(
        ["headache"],
        severity="mild",
        duration_days=0,
        vitals={"blood_oxygen": 98, "systolic_bp": 155, "diastolic_bp": 95},
    )
    assert result["triage_level"] == "routine"


def test_normal_vitals_do_not_change_anything():
    result = assess(
        ["runny nose"],
        severity="mild",
        duration_days=1,
        vitals={"blood_oxygen": 98, "blood_glucose": 95, "systolic_bp": 120, "diastolic_bp": 80},
    )
    assert result["triage_level"] == "self-care"
    assert result["vitals_alerts"] == []


def test_no_symptoms_does_not_say_self_care():
    # Safety check. With nothing to go on, the answer should point to
    # a person, not to staying home.
    result = assess([], severity="mild", duration_days=0)
    assert result["triage_level"] == "routine"


def test_senior_with_moderate_symptoms_is_escalated():
    result = assess(["dizziness"], severity="moderate", duration_days=1, age_group="senior")
    assert result["triage_level"] == "urgent"


def test_every_result_has_next_steps_and_disclaimer():
    result = assess(["headache"], severity="mild", duration_days=0)
    assert result["next_steps"]
    assert "not medical advice" in result["disclaimer"]
