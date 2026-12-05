from flask import Flask, request, jsonify

from assessment import assess
from clinics import find_clinics

app = Flask(__name__)

# In-memory storage for received diagnostic records
diagnosis_records = []

# Assessments live in their own list, same idea as the records above.
# Both disappear when the server stops, there is no database yet.
assessment_records = []

@app.route('/diagnosis', methods=['POST'])
def receive_diagnosis():
    """
    Endpoint to receive sensor data and diagnostic report from VitaConnect device.
    """
    data = request.json
    if not data:
        return jsonify({'error': 'No data received'}), 400

    diagnosis_records.append(data)
    print("Received diagnosis data:", data)

    # Simulate a remote doctor's acknowledgment and feedback
    response_message = "Data received. Our specialist will review your case shortly."
    return jsonify({'status': 'success', 'message': response_message})

@app.route('/records', methods=['GET'])
def get_records():
    """
    Endpoint to retrieve all diagnostic records (for admin/doctor review).
    """
    return jsonify(diagnosis_records)

@app.route('/assess', methods=['POST'])
def assess_symptoms():
    """
    Endpoint for the symptom assessment.
    Send symptoms, and vitals too if you have them, get a triage level back.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'No data received'}), 400

    symptoms = data.get('symptoms')
    if not symptoms or not isinstance(symptoms, list):
        return jsonify({'error': 'Please send a list of symptoms, for example {"symptoms": ["headache", "fever"]}'}), 400

    result = assess(
        symptoms=symptoms,
        severity=data.get('severity', 'mild'),
        duration_days=data.get('duration_days', 0),
        age_group=data.get('age_group', 'adult'),
        vitals=data.get('vitals'),
    )

    # Keep a copy so a clinician reviewing later can see what came in.
    assessment_records.append({'input': data, 'result': result})
    return jsonify(result)

@app.route('/clinics', methods=['GET'])
def list_clinics():
    """
    Endpoint for the clinic directory (sample data, see clinics.py).
    Filter with ?area=Downtown and ?telemedicine=true
    """
    area = request.args.get('area')

    telemedicine_arg = request.args.get('telemedicine')
    telemedicine = None
    if telemedicine_arg is not None:
        telemedicine = telemedicine_arg.strip().lower() == 'true'

    clinics = find_clinics(area=area, telemedicine=telemedicine)
    return jsonify({'count': len(clinics), 'clinics': clinics, 'note': 'Sample data only, not a real clinic directory.'})

if __name__ == '__main__':
    # Fixed this line while extending the server: it used to say port 5001
    # in the print but the server actually ran on 5000, which confused me
    # the first time I tried to call it. The print now matches reality.
    print("Starting Telemedicine Backend Server on port 5000...")
    app.run(debug=True, host='0.0.0.0', port=5000)
