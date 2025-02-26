import random
import time
import requests

def read_sensors():
    """
    Simulate sensor readings from the VitaConnect portable diagnostic tool.
    Returns a dictionary with:
      - blood_oxygen: percentage (%)
      - blood_glucose: mg/dL (fasting or postprandial random range)
      - systolic_bp: systolic blood pressure (mm Hg)
      - diastolic_bp: diastolic blood pressure (mm Hg)
    """
    blood_oxygen = round(random.uniform(85, 100), 1)  # Normal is typically 95-100%
    blood_glucose = round(random.uniform(70, 200), 1)   # Normal fasting ~70-100 mg/dL
    systolic_bp = random.randint(90, 160)               # Normal around 120 mm Hg
    diastolic_bp = random.randint(60, 100)              # Normal around 80 mm Hg

    return {
        'blood_oxygen': blood_oxygen,
        'blood_glucose': blood_glucose,
        'systolic_bp': systolic_bp,
        'diastolic_bp': diastolic_bp
    }

def diagnose(sensor_data):
    """
    A simple diagnostic algorithm that analyzes sensor data.
    In a real scenario, this would be replaced with a trained AI model.
    """
    diagnosis = []

    # Blood oxygen level assessment
    if sensor_data['blood_oxygen'] < 90:
        diagnosis.append("Low blood oxygen level (hypoxemia)")
    else:
        diagnosis.append("Blood oxygen level normal")
    
    # Blood glucose assessment
    if sensor_data['blood_glucose'] > 140:
        diagnosis.append("High blood glucose (hyperglycemia)")
    else:
        diagnosis.append("Blood glucose level normal")
    
    # Blood pressure assessment
    if sensor_data['systolic_bp'] > 140 or sensor_data['diastolic_bp'] > 90:
        diagnosis.append("High blood pressure (hypertension)")
    elif sensor_data['systolic_bp'] < 90 or sensor_data['diastolic_bp'] < 60:
        diagnosis.append("Low blood pressure (hypotension)")
    else:
        diagnosis.append("Blood pressure normal")

    return diagnosis

def send_data(sensor_data, diagnosis):
    """
    Send the sensor data and diagnosis to the remote telemedicine server.
    """
    payload = {
        'device_id': 'VitaConnect-001',
        'timestamp': time.time(),
        'sensor_data': sensor_data,
        'diagnosis': diagnosis
    }
    try:
        response = requests.post('http://localhost:5000/diagnosis', json=payload) 
        if response.status_code == 200:
            print("Diagnosis data sent successfully!")
            print("Server response:", response.json())
        else:
            print("Failed to send data. Status code:", response.status_code)
    except Exception as e:
        print("Error sending data:", e)

def main():
    print("Starting VitaConnect AI-Powered Remote Diagnostics Prototype")
    print("Simulating periodic diagnostic scans every 10 seconds...\n")
    while True:
        sensor_data = read_sensors()
        print("Sensor Data:", sensor_data)
        diagnosis = diagnose(sensor_data)
        print("Diagnostic Report:", diagnosis)
        send_data(sensor_data, diagnosis)
        print("-" * 60)
        time.sleep(10)  # Wait 10 seconds between scans

if __name__ == '__main__':
    main()
