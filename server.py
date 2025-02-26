from flask import Flask, request, jsonify

app = Flask(__name__)

# In-memory storage for received diagnostic records
diagnosis_records = []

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

if __name__ == '__main__':
    print("Starting Telemedicine Backend Server on port 5001...")
    app.run(debug=True, host='0.0.0.0', port=5000)

