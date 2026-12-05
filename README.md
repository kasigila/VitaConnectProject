# VitaConnect

> **Medical disclaimer: VitaConnect is a software prototype built for learning and demonstration. It is not a medical device, it is not medical advice, and it must not be used to diagnose or treat real patients. Anyone with real symptoms, especially any red flag symptom listed below, should contact a qualified clinician or emergency services.**

VitaConnect is the working prototype behind ImaraCare, my remote diagnostics project. The idea is simple: in places where the nearest clinic can be far away, a person describing their symptoms, plus a few basic vital sign readings where a device is available, should be enough for a system to give a sensible first answer to one question. How quickly do I need to be seen, and where can I go?

## The problem

When someone feels unwell far from care, they usually have to guess. Guess too low and a serious problem waits too long. Guess too high and scarce clinic time gets used on something that would have settled at home. VitaConnect explores the middle step: a structured preliminary assessment that sorts a case into emergency, urgent, routine, or self-care, explains its reasoning in plain language, and points the person to a clinic, including telemedicine options where those exist.

## How it works

The flow has four parts, in this order:

1. **Device simulation (`device.py`).** A simulated portable device generates vital sign readings: blood oxygen, blood glucose, systolic and diastolic blood pressure. This file is the original component of the project, built to show how vitals will be read before real hardware is involved.
2. **Vitals thresholds (`device.py`, reused in `assessment.py`).** Readings are checked against fixed thresholds. Blood oxygen below 90 percent is flagged as low. Blood glucose above 140 mg/dL is flagged as high. Systolic above 140 or diastolic above 90 is flagged as high blood pressure, and systolic below 90 or diastolic below 60 is flagged as low blood pressure. These are simplified prototype values chosen for demonstration, not clinical guidance.
3. **Symptom triage (`assessment.py`).** The person describes their symptoms, how severe they feel overall, how many days it has lasted, and their age group. The engine first checks a red flag list (chest pain, difficulty breathing, high fever, confusion, severe bleeding, and similar). Any red flag goes straight to emergency. Otherwise the level is built from severity, duration, age group, and any vitals supplied, and vitals can push the level up. The output is a triage level, the reasons in plain words, and recommended next steps. When the information is thin or points two ways, the logic leans towards advising professional care rather than reassurance.
4. **Clinic and telemedicine lookup (`clinics.py`).** Once the level is known, the directory can be searched by area, and filtered to clinics that offer telemedicine, for cases where a remote consultation is a reasonable first step. The directory ships with clearly labelled sample data only (see Limitations).

A note on the word AI, because I want this README to be accurate: the assessment engine currently uses rule-based triage logic, an expert system style approach modelled on how real triage protocols work. There is no trained machine learning model in this repository yet. Building one, and comparing it honestly against the rules, is listed under Next steps.

## Architecture and file map

```text
VitaConnectProject/
  device.py            Simulated device: generates vitals, applies thresholds, posts to the server
  server.py            Flask server: /diagnosis, /records, /assess, /clinics
  assessment.py        Symptom triage engine (rule-based), with vitals escalation
  clinics.py           Sample clinic directory and search functions
  examples/
    demo.py            Three worked cases you can run without the server
  tests/
    test_assessment.py Triage levels, red flags, vitals escalation, safety defaults
    test_clinics.py    Area and telemedicine filtering
  requirements.txt     Flask, requests, pytest
  LICENSE              MIT
```

Everything is stored in memory. There is no database, so records disappear when the server stops. That is a deliberate prototype choice, not a hidden one.

## Run it

You need Python 3 and pip.

```bash
pip install -r requirements.txt
```

### Just the demo (no server needed)

```bash
python examples/demo.py
```

### The server

Terminal 1:

```bash
python server.py
```

The server runs on port 5000.

### The device simulator

Terminal 2, with the server running:

```bash
python device.py
```

You will see a new set of readings and threshold flags every 10 seconds, posted to the server. Stop it with Ctrl+C.

### The tests

```bash
python -m pytest tests/ -q
```

Current result: 21 passed.

## API endpoints

### `POST /diagnosis` (original endpoint)

The device posts a reading and its threshold flags. The server stores the record and acknowledges it.

```bash
curl -X POST http://localhost:5000/diagnosis \
  -H "Content-Type: application/json" \
  -d '{"device_id": "VitaConnect-001", "sensor_data": {"blood_oxygen": 97, "blood_glucose": 110, "systolic_bp": 121, "diastolic_bp": 79}, "diagnosis": ["Blood oxygen level normal"]}'
```

Response (HTTP 200):

```json
{"message": "Data received. Our specialist will review your case shortly.", "status": "success"}
```

### `GET /records` (original endpoint)

Returns every diagnostic record received since the server started.

```bash
curl http://localhost:5000/records
```

### `POST /assess`

Send symptoms, and vitals too if you have them. Get a triage result back.

```bash
curl -X POST http://localhost:5000/assess \
  -H "Content-Type: application/json" \
  -d '{"symptoms": ["runny nose", "mild sore throat"], "severity": "mild", "duration_days": 1, "age_group": "adult"}'
```

Response (HTTP 200, actual output from a test run):

```json
{
  "triage_level": "self-care",
  "explanation": "Based on what was reported, this lands at self-care. Main reasons: Overall severity was reported as mild.",
  "reasons": ["Overall severity was reported as mild."],
  "red_flags_found": [],
  "vitals_alerts": [],
  "next_steps": [
    "Rest, drink fluids, and keep an eye on how you feel over the next day or two.",
    "Over the counter remedies from a pharmacist can help with mild symptoms, ask the pharmacist what suits you.",
    "If it is not improving after a few days, or it gets worse, book an appointment instead."
  ],
  "disclaimer": "Prototype only. This is not medical advice and it does not replace a clinician."
}
```

Vitals can change the answer. The same mild report with a blood oxygen reading of 87 percent comes back as emergency, with the alert "Blood oxygen is 87%, which is below the 90% threshold used in this prototype." in the reasons.

Sending no symptoms list returns HTTP 400 with an error message explaining the expected format.

### `GET /clinics`

Returns the sample clinic directory. Optional filters: `area` and `telemedicine=true` or `false`.

```bash
curl "http://localhost:5000/clinics?area=Downtown&telemedicine=true"
```

Response (HTTP 200, actual output from a test run):

```json
{
  "count": 1,
  "clinics": [
    {"name": "Sample Clinic - Downtown", "area": "Downtown", "type": "General practice", "phone": "000-000-0001 (sample)", "telemedicine": true}
  ],
  "note": "Sample data only, not a real clinic directory."
}
```

## Results: the three demo cases

These are the actual outputs of `python examples/demo.py` from a test run, not hand written examples.

**Case 1: mild cold symptoms, one day in**
Input: symptoms ["runny nose", "mild sore throat"], severity mild, duration 1 day, adult.
Triage level: **self-care**. Explanation: "Based on what was reported, this lands at self-care. Main reasons: Overall severity was reported as mild." First next step: rest, drink fluids, and keep an eye on how you feel over the next day or two.

**Case 2: cough and tiredness for a couple of days**
Input: symptoms ["cough", "tiredness"], severity moderate, duration 2 days, adult.
Triage level: **routine**. Explanation: "Based on what was reported, this lands at routine. Main reasons: Overall severity was reported as moderate." First next step: book a regular appointment with a clinician in the next few days.

**Case 3: chest pain, a red flag**
Input: symptoms ["chest pain", "tiredness"], severity moderate, duration 0 days, adult.
Triage level: **emergency**. Explanation: "You reported a red flag symptom (chest pain). In triage, that kind of symptom is treated as an emergency until a professional has checked it in person." First next step: call emergency services or go to the nearest emergency department now.

The demo also runs the clinic lookup at the end: clinics in Downtown that offer telemedicine returns the one matching sample clinic, Sample Clinic - Downtown.

## Limitations

- **Prototype only.** Rule-based triage on simplified thresholds. It has not been clinically validated and must not be used for real diagnosis or treatment decisions.
- **Simulated vitals.** The device generates random readings in plausible ranges. No real hardware is connected.
- **Sample clinic data.** Every clinic name, area, and phone number in `clinics.py` is made up placeholder data so the search logic can be demonstrated and tested. No real clinic directory is included.
- **No database and no accounts.** Records live in a Python list in memory. There is no authentication, and Flask debug mode is on in `server.py`. Do not deploy this as-is.
- **Simple inputs.** Symptoms are matched as plain text against known lists. Misspellings, free text descriptions, medical history, medication, and pregnancy are not handled.
- **No trained model.** The assessment is rules, not machine learning, whatever the wider ImaraCare vision is. Accuracy statistics would be meaningless for a rule set tested on hand written cases, so none are claimed.

## Next steps

- Replace the sample clinic directory with a verified real directory, loaded from data rather than code.
- Add a symptom checker front end so a person can use this without curl.
- Store records and assessments in SQLite, with authentication before any clinician facing use.
- Source a properly consented, labelled dataset and test whether a trained model beats the rule-based triage. Report the comparison honestly, including where the rules win.
- Have the triage rules and thresholds reviewed by a clinician before any pilot use.
- Connect the device simulation to a real low cost sensor, starting with a pulse oximeter.

## Author

Built by Karen Marie Kasigila as the prototype component of ImaraCare. Portfolio: https://kasigila.github.io
