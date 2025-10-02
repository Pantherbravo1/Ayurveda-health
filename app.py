import json
import uuid
import os
import time

from flask import Flask, render_template, request, jsonify, redirect, url_for

# Mock data for demonstration purposes
PATIENT_DATA = [
    {"id": "p101", "name": "Amit Patel", "condition": "rt sciatic, ophthalmology relief complaints", "last_visit": "2025-10-01", "dosha": "Vata"},
    {"id": "p102", "name": "Priya Sharma", "condition": "Chronic Fatigue Syndrome", "last_visit": "2025-09-28", "dosha": "Pitta"},
    {"id": "p103", "name": "Rohan Gupta", "condition": "IBS, weight management", "last_visit": "2025-09-25", "dosha": "Kapha"},
]

app = Flask(__name__)

# --- Utility Functions for Gemini API Calls ---

def call_gemini_api(user_prompt):
    """
    Calls the Gemini API with Google Search grounding and system instructions.
    Uses exponential backoff for retries.
    """
    system_prompt = (
        "Act as an expert Ayurvedic Practitioner and Dietitian. "
        "Provide a concise, supportive, and effective response based on classical Ayurvedic principles "
        "(Doshas, Agni, Dhatus). If the query requires up-to-date or external knowledge, use the provided search tool. "
        "Maintain a professional and empathetic tone."
    )
    
    # Placeholder for API key, which is handled by the Canvas environment
    api_key = os.environ.get('GEMINI_API_KEY', '') 
    
    # Model to use for text generation
    model_name = "gemini-2.5-flash-preview-05-20"
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    
    payload = {
        "contents": [{"parts": [{"text": user_prompt}]}],
        "tools": [{"google_search": {}}],  # Enable Google Search grounding
        "systemInstruction": {"parts": [{"text": system_prompt}]},
    }
    
    max_retries = 5
    delay = 1  # initial delay in seconds
    
    for attempt in range(max_retries):
        try:
            import requests
            response = requests.post(api_url, headers={'Content-Type': 'application/json'}, json=payload)
            response.raise_for_status()  # Raise an exception for bad status codes (4xx or 5xx)
            
            result = response.json()
            
            candidate = result.get('candidates', [{}])[0]
            if candidate and 'content' in candidate and 'parts' in candidate['content']:
                text = candidate['content']['parts'][0].get('text', 'Error: AI response text not found.')
                return text
            else:
                return f"Error: AI response structure unexpected. Details: {result}"

        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                # Exponential backoff
                time.sleep(delay)
                delay *= 2
            else:
                return f"Error connecting to AI after multiple retries: {e}"
        except Exception as e:
            return f"An unexpected error occurred: {e}"
            
    return "Error: Failed to get response from AI."


# --- API Routes ---

@app.route('/api/dosha_data')
def api_dosha_data():
    """Returns mock data for the Dosha Pie Chart."""
    # In a real app, this would query a database
    data = [
        {"label": "Vata", "value": 40},
        {"label": "Pitta", "value": 35},
        {"label": "Kapha", "value": 25}
    ]
    return jsonify(data)

@app.route('/api/generate_ai_response', methods=['POST'])
def api_generate_ai_response():
    """Handles the request from the AI assistant frontend and calls the Gemini API."""
    data = request.get_json()
    user_query = data.get('query', 'Explain the three doshas in Ayurveda.')
    
    # Call the utility function to get the AI response
    ai_response = call_gemini_api(user_query)
    
    return jsonify({"response": ai_response})


# --- Main Application Routes ---

@app.route('/')
def doctor_dashboard():
    """Main dashboard showing patient list and overview."""
    # We pass mock data here, but the detail panels are populated by JS/Firestore
    return render_template('doctor_dashboard.html', patient_list=PATIENT_DATA)

@app.route('/patient_profile/<string:patient_id>')
def patient_profile(patient_id):
    """Individual patient profile, dynamic based on patient_id."""
    # Find patient details from mock data
    patient = next((p for p in PATIENT_DATA if p["id"] == patient_id), None)
    
    if patient:
        return render_template('patient_profile.html', patient=patient)
    return redirect(url_for('doctor_dashboard')) # Redirect if patient not found

@app.route('/therapy')
def therapy_plans():
    """Placeholder for Therapy Plans page."""
    return render_template('therapy_plans.html')

@app.route('/medication')
def medication_list():
    """Placeholder for Medication List page."""
    return render_template('medication_list.html')

@app.route('/upload')
def upload_document():
    """Placeholder for Document Upload page."""
    return render_template('upload_document.html')

@app.route('/ai_assistant')
def ai_assistant():
    """AI Assistant interface page."""
    return render_template('ai_assistant.html')

@app.route('/send_info/<int:patient_id>')
def send_patient_info(patient_id):
    """Mock route for sending info (for button testing)."""
    return f"Confirmation: Information successfully sent for Patient ID: {patient_id}"

@app.route('/client')
def client_app():
    """Client mobile app interface for daily data entry."""
    # Note: In a real application, the client would need a patient-specific auth token.
    # Here, we use a generic client view.
    return render_template('client_app.html')


if __name__ == '__main__':
    # Use a dynamic port if available, otherwise default to 8000
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port, debug=True)
