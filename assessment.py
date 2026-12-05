# This is the symptom side of VitaConnect.
# The device file handles vitals, but most people do not have a device at
# home, they just know they feel unwell. So this file takes the symptoms
# someone describes and works out how quickly they should be seen.
#
# Quick honesty note before anyone asks: this is not a trained AI model.
# It is rule-based triage logic, the same basic idea real triage protocols
# use. A nurse at a front desk follows a flowchart, and this is basically
# that flowchart written in Python. A trained model is a future step,
# and it is listed that way in the README on purpose.

# If any of these show up, I do not want the system doing any more
# thinking. These go straight to emergency, no scoring, no debate.
RED_FLAG_SYMPTOMS = [
    "chest pain",
    "difficulty breathing",
    "shortness of breath",
    "high fever",
    "confusion",
    "severe bleeding",
    "unconscious",
    "seizure",
    "severe allergic reaction",
    "signs of stroke",
]

# The levels, in order, so I can move a result up a step when the
# vitals or the person's age group make me more cautious.
TRIAGE_LEVELS = ["self-care", "routine", "urgent", "emergency"]

# What I tell the person at each level. When I am unsure I would rather
# point someone towards care than reassure them, so these lean careful.
NEXT_STEPS = {
    "emergency": [
        "Call emergency services or go to the nearest emergency department now.",
        "Do not drive yourself if you can avoid it, ask someone to take you or call an ambulance.",
        "If someone is with you, tell them what you are feeling so they can help.",
    ],
    "urgent": [
        "See a clinician today, at an urgent care clinic or your regular doctor if they can fit you in.",
        "If things get worse while you wait, treat it as an emergency.",
        "A telemedicine call can be a good first step if you cannot get there in person.",
    ],
    "routine": [
        "Book a regular appointment with a clinician in the next few days.",
        "Keep note of when symptoms change, that history helps at the appointment.",
        "If new symptoms appear or these get worse, move up to urgent care.",
    ],
    "self-care": [
        "Rest, drink fluids, and keep an eye on how you feel over the next day or two.",
        "Over the counter remedies from a pharmacist can help with mild symptoms, ask the pharmacist what suits you.",
        "If it is not improving after a few days, or it gets worse, book an appointment instead.",
    ],
}


def _clean(symptoms):
    # People type symptoms in all kinds of ways, so I lower case
    # everything and trim spaces before comparing anything.
    return [str(s).strip().lower() for s in symptoms if str(s).strip()]


def _move_up(level, steps=1):
    # Small helper so the escalation code below reads like the sentence
    # in my head: take the level and move it up one step.
    index = TRIAGE_LEVELS.index(level)
    index = min(index + steps, len(TRIAGE_LEVELS) - 1)
    return TRIAGE_LEVELS[index]


def check_vitals(vitals):
    # This reuses the same thresholds as diagnose() in device.py.
    # I did not invent new numbers here, keeping one set of thresholds
    # in the whole project is easier to explain and easier to check.
    # Returns a list of alerts and how many levels to escalate by.
    alerts = []
    escalate_by = 0

    if not vitals:
        return alerts, escalate_by

    oxygen = vitals.get("blood_oxygen")
    if oxygen is not None and oxygen < 90:
        alerts.append(f"Blood oxygen is {oxygen}%, which is below the 90% threshold used in this prototype.")
        escalate_by = max(escalate_by, 3)  # low oxygen is serious, straight to the top

    temp = vitals.get("temperature_c")
    if temp is not None and temp >= 39:
        alerts.append(f"Temperature is {temp} C, which counts as a high fever here.")
        escalate_by = max(escalate_by, 3)
    elif temp is not None and temp >= 38:
        alerts.append(f"Temperature is {temp} C, a fever, so I am being more careful.")
        escalate_by = max(escalate_by, 1)

    systolic = vitals.get("systolic_bp")
    diastolic = vitals.get("diastolic_bp")
    if systolic is not None and diastolic is not None:
        if systolic > 140 or diastolic > 90:
            alerts.append(f"Blood pressure is {systolic}/{diastolic}, above the 140/90 threshold used here.")
            escalate_by = max(escalate_by, 1)
        elif systolic < 90 or diastolic < 60:
            alerts.append(f"Blood pressure is {systolic}/{diastolic}, below the 90/60 threshold used here.")
            escalate_by = max(escalate_by, 1)

    glucose = vitals.get("blood_glucose")
    if glucose is not None and glucose > 140:
        alerts.append(f"Blood glucose is {glucose} mg/dL, above the 140 threshold used here.")
        escalate_by = max(escalate_by, 1)

    return alerts, escalate_by


def assess(symptoms, severity="mild", duration_days=0, age_group="adult", vitals=None):
    """
    Work out a triage level from symptoms, and vitals if we have them.

    symptoms: list of strings, like ["headache", "fever"]
    severity: "mild", "moderate", or "severe" (how bad it feels overall)
    duration_days: how many days this has been going on
    age_group: "child", "adult", or "senior"
    vitals: optional dict, same shape the device sends

    Returns a dict with the triage level, the reasons, and next steps.
    """
    symptoms = _clean(symptoms or [])
    severity = str(severity or "mild").strip().lower()
    if severity not in ("mild", "moderate", "severe"):
        severity = "mild"
    try:
        duration_days = int(duration_days)
    except (TypeError, ValueError):
        duration_days = 0
    age_group = str(age_group or "adult").strip().lower()

    reasons = []

    # No symptoms at all is not a self-care answer. I do not know enough
    # to reassure anyone, so the safe answer is a routine appointment.
    if not symptoms:
        return {
            "triage_level": "routine",
            "explanation": "No symptoms were provided, so there is not enough information to suggest self-care. A routine conversation with a clinician is the safer step.",
            "reasons": ["No symptoms provided"],
            "red_flags_found": [],
            "vitals_alerts": [],
            "next_steps": NEXT_STEPS["routine"],
            "disclaimer": "Prototype only. This is not medical advice and it does not replace a clinician.",
        }

    # Red flags first, always. If one is in the list we are done here.
    red_flags_found = [s for s in symptoms if s in RED_FLAG_SYMPTOMS]
    if red_flags_found:
        reasons.append("Red flag symptom reported: " + ", ".join(red_flags_found) + ".")
        return {
            "triage_level": "emergency",
            "explanation": "You reported a red flag symptom (" + ", ".join(red_flags_found) + "). In triage, that kind of symptom is treated as an emergency until a professional has checked it in person.",
            "reasons": reasons,
            "red_flags_found": red_flags_found,
            "vitals_alerts": [],
            "next_steps": NEXT_STEPS["emergency"],
            "disclaimer": "Prototype only. This is not medical advice and it does not replace a clinician.",
        }

    # No red flags, so now I build the level up from the basics.
    # I think of it as starting calm and adding worry where it is earned.
    if severity == "severe":
        level = "urgent"
        reasons.append("Overall severity was reported as severe.")
    elif severity == "moderate":
        level = "routine"
        reasons.append("Overall severity was reported as moderate.")
    else:
        level = "self-care"
        reasons.append("Overall severity was reported as mild.")

    # Things that drag on deserve a look even when each day feels mild.
    if duration_days >= 7:
        level = _move_up(level)
        reasons.append(f"Symptoms have lasted {duration_days} days, which is long enough to get checked.")
    elif duration_days >= 3 and level == "self-care":
        level = _move_up(level)
        reasons.append(f"Symptoms have lasted {duration_days} days without clearing up.")

    # A long list of symptoms at once is worth more attention too.
    if len(symptoms) >= 4 and severity != "mild":
        level = _move_up(level)
        reasons.append("Several symptoms were reported together.")

    # I am more careful with young children and older adults, the same
    # symptoms can mean more in those groups.
    if age_group in ("child", "senior") and severity in ("moderate", "severe"):
        level = _move_up(level)
        reasons.append(f"Age group is {age_group}, so I am escalating one level to be safe.")

    # Last step, the vitals get a say. A reading from a device can push
    # the level up even when the symptoms sounded mild.
    vitals_alerts, escalate_by = check_vitals(vitals)
    if vitals_alerts:
        reasons.extend(vitals_alerts)
        if escalate_by:
            level = _move_up(level, escalate_by)

    explanation = "Based on what was reported, this lands at " + level + ". Main reasons: " + " ".join(reasons)

    return {
        "triage_level": level,
        "explanation": explanation,
        "reasons": reasons,
        "red_flags_found": [],
        "vitals_alerts": vitals_alerts,
        "next_steps": NEXT_STEPS[level],
        "disclaimer": "Prototype only. This is not medical advice and it does not replace a clinician.",
    }
