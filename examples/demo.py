# A tiny demo I can run without starting the server.
# It feeds three made-up cases through the assessment, one mild, one
# that needs a normal appointment, and one with a red flag, and prints
# what the system says. The outputs in the README came from running
# this file, I did not type them by hand.
#
# Run it from the project root:  python examples/demo.py

import json
import os
import sys

# The demo lives in a subfolder, so I add the project root to the path
# or Python will not find assessment.py. Learned that the usual way.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from assessment import assess
from clinics import find_clinics

CASES = [
    {
        "label": "Case 1: mild cold symptoms, one day in",
        "input": {
            "symptoms": ["runny nose", "mild sore throat"],
            "severity": "mild",
            "duration_days": 1,
            "age_group": "adult",
        },
    },
    {
        "label": "Case 2: cough and tiredness for a couple of days",
        "input": {
            "symptoms": ["cough", "tiredness"],
            "severity": "moderate",
            "duration_days": 2,
            "age_group": "adult",
        },
    },
    {
        "label": "Case 3: chest pain, a red flag",
        "input": {
            "symptoms": ["chest pain", "tiredness"],
            "severity": "moderate",
            "duration_days": 0,
            "age_group": "adult",
        },
    },
]

if __name__ == "__main__":
    for case in CASES:
        result = assess(**case["input"])
        print("=" * 60)
        print(case["label"])
        print("Input:", json.dumps(case["input"]))
        print("Triage level:", result["triage_level"])
        print("Explanation:", result["explanation"])
        print("First next step:", result["next_steps"][0])
        print()

    print("=" * 60)
    print("Clinic lookup: clinics in Downtown that offer telemedicine")
    for clinic in find_clinics(area="Downtown", telemedicine=True):
        print("-", clinic["name"], "|", clinic["type"], "| telemedicine:", clinic["telemedicine"])
