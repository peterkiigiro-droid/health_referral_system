from functools import wraps
from flask import Flask, render_template, jsonify, request, session
from database import get_connection
from ai_health_referral import ai_assessment
from werkzeug.security import check_password_hash, generate_password_hash
app = Flask(__name__)


app.secret_key = "RHR-2026-Change-This-Secret-Key"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({
                "success": False,
                "error": "Please log in to access this resource."
            }), 401

        return function(*args, **kwargs)

    return wrapper

def role_required(required_role):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return jsonify({
                    "success": False,
                    "error": "Please log in first."
                }), 401

            if session.get("role") != required_role:
                return jsonify({
                    "success": False,
                    "error": "You are not authorised to perform this action."
                }), 403

            return function(*args, **kwargs)

        return wrapper

    return decorator
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/test-db")
def test_db():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) FROM patients")

        patient_count = cursor.fetchone()[0]

        return jsonify({
            "success": True,
            "patient_count": patient_count,
            "message": "Flask connected to MySQL successfully."
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()

    username = data.get("username")
    password = data.get("password")
    role = data.get("role")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT user_id, full_name, username,
                   password_hash, role, facility_id
            FROM users
            WHERE username = %s
            AND is_active = 1
        """, (username,))

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "success": False,
                "error": "Invalid username or password."
            }), 401

        if not check_password_hash(user["password_hash"], password):
            return jsonify({
                "success": False,
                "error": "Invalid username or password."
            }), 401

        if user["role"] != role:
            return jsonify({
                "success": False,
                "error": "You are not authorised for this role."
            }), 403
        session["user_id"] = user["user_id"]
        session["username"] = user["username"]
        session["role"] = user["role"]
        session["facility_id"] = user["facility_id"]


        return jsonify({
            "success": True,
            "message": "Login successful.",
            "user": {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "username": user["username"],
                "role": user["role"],
                "facility_id": user["facility_id"]
            }
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/api/patients", methods=["GET"])
@login_required
def get_patients():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT patient_id, patient_number, full_name,
                   age, gender, phone
            FROM patients
        """)

        patients = cursor.fetchall()

        return jsonify({
            "success": True,
            "patients": patients
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
@app.route("/api/assess", methods=["POST"])
@login_required
def create_assessment():
    connection = None
    cursor = None

    try:
        data = request.get_json()

        patient_number = data.get("patient_number")
        full_name = data.get("full_name")
        age = int(data.get("age"))
        gender = data.get("gender")
        phone = data.get("phone")

        symptoms = data.get("symptoms", [])
        symptoms_text = ", ".join(symptoms)

        temperature = float(data.get("temperature"))
        systolic = int(data.get("systolic_bp"))
        diastolic = int(data.get("diastolic_bp"))
        pulse = int(data.get("pulse_rate"))
        oxygen = float(data.get("oxygen"))

        additional_observations = data.get("observations", "")

        if not patient_number or not full_name or not symptoms_text:
            return jsonify({
                "success": False,
                "error": "Patient details and symptoms are required."
            }), 400

        result = ai_assessment(
            symptoms_text,
            temperature,
            systolic,
            diastolic,
            pulse,
            oxygen
        )

        urgency_mapping = {
            "Emergency": "High",
            "Urgent": "Medium",
            "Routine": "Low"
        }

        urgency = urgency_mapping[result["urgency"]]

        facility_id = session.get("facility_id")
        assessed_by = session.get("user_id")

        if not facility_id or not assessed_by:
            return jsonify({
                "success": False,
                "error": "Your account is not assigned to a healthcare facility."
            }), 403

        observations = (
            f"Oxygen saturation: {oxygen}%. "
            f"{additional_observations}"
        )

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT patient_id
            FROM patients
            WHERE patient_number = %s
              AND facility_id = %s
        """, (patient_number, facility_id))

        if cursor.fetchone():
            return jsonify({
                "success": False,
                "error": "This patient number already exists."
            }), 400





        cursor.execute("""
            INSERT INTO patients
            (facility_id, patient_number, full_name, age, gender, phone)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            facility_id,
            patient_number,
            full_name,
            age,
            gender,
            phone
        ))

        patient_id = cursor.lastrowid


        cursor.execute("""
            INSERT INTO assessments
            (patient_id, assessed_by, symptoms, temperature,
             systolic_bp, diastolic_bp, pulse_rate, observations,
             urgency, ai_recommendation)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            patient_id,
            assessed_by,
            symptoms_text,
            temperature,
            systolic,
            diastolic,
            pulse,
            observations,
            urgency,
            result["recommendation"]
        ))

        assessment_id = cursor.lastrowid

        connection.commit()

        return jsonify({
            "success": True,
            "patient_id": patient_id,
            "patient_number": patient_number,
            "assessment_id": assessment_id,
            "urgency": result["urgency"],
            "urgency_level": urgency,
            "recommendation": result["recommendation"],
            "message": "Patient and assessment saved successfully."
        })

    except Exception as e:
        if connection:
            connection.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
@app.route("/api/referrals", methods=["POST"])
@login_required
def create_referral():
    connection = None
    cursor = None

    try:
        data = request.get_json()

        assessment_id = int(data.get("assessment_id"))
        patient_id = int(data.get("patient_id"))
        receiving_facility = int(data.get("receiving_facility"))
        service = data.get("service")
        symptoms = data.get("symptoms", "")

        if not service:
            return jsonify({
                "success": False,
                "error": "Please select a referral service."
            }), 400

        sending_facility = session.get("facility_id")
        created_by = session.get("user_id")
        print("DEBUG assessment_id:", assessment_id)
        print("DEBUG patient_id:", patient_id)
        print("DEBUG sending_facility:", sending_facility)
        print("DEBUG created_by:", created_by)

        if not sending_facility or not created_by:
            return jsonify({
                "success": False,
                "error": "Your account is not assigned to a healthcare facility."
            }), 403

        connection = get_connection()
        cursor = connection.cursor()

        # Confirm the receiving hospital exists
        cursor.execute("""
            SELECT facility_id, facility_name
            FROM facilities
            WHERE facility_id = %s
              AND facility_type = 'Referral Hospital'
        """, (receiving_facility,))

        hospital = cursor.fetchone()

        if hospital is None:
            return jsonify({
                "success": False,
                "error": "Selected referral hospital was not found."
            }), 400

        cursor.execute("""
                       SELECT a.urgency
                       FROM assessments a
                                JOIN patients p ON a.patient_id = p.patient_id
                       WHERE a.assessment_id = %s
                         AND a.patient_id = %s
                         AND p.facility_id = %s
                       """, (assessment_id, patient_id, sending_facility))

        assessment = cursor.fetchone()
        print("DEBUG assessment result:", assessment)

        if assessment is None:
            return jsonify({
                "success": False,
                "error": "Assessment or patient not found."
            }), 400

        urgency = assessment[0]

        assessment = cursor.fetchone()

        if assessment is None:
            return jsonify({
                "success": False,
                "error": "Assessment or patient not found."
            }), 400

        urgency = assessment[0]



        referral_reason = (
            f"Required service: {service}. "
            f"Patient symptoms: {symptoms}"
        )

        cursor.execute("""
            INSERT INTO referrals
            (assessment_id, patient_id, sending_facility,
             receiving_facility, created_by, referral_reason,
             urgency, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'Created')
        """, (
            assessment_id,
            patient_id,
            sending_facility,
            receiving_facility,
            created_by,
            referral_reason,
            urgency
        ))

        referral_id = cursor.lastrowid

        connection.commit()

        return jsonify({
            "success": True,
            "referral_id": referral_id,
            "hospital": hospital[1],
            "status": "Created",
            "message": "Referral saved successfully."
        })

    except Exception as e:
        if connection:
            connection.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/api/facilities", methods=["GET"])
@login_required
@role_required("administrator")
def get_facilities():

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT facility_id, facility_name
            FROM facilities
            ORDER BY facility_name
        """)

        facilities = cursor.fetchall()

        return jsonify({
            "success": True,
            "facilities": facilities
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

@app.route("/api/register-worker", methods=["POST"])
@role_required("administrator")
def register_worker():

    connection = None
    cursor = None

    try:
        data = request.get_json()

        full_name = data.get("full_name", "").strip()
        username = data.get("username", "").strip()
        password = data.get("password", "")
        facility_id = data.get("facility_id")

        if not full_name or not username or not password or not facility_id:
            return jsonify({
                "success": False,
                "error": "All fields are required."
            }), 400

        if len(password) < 8:
            return jsonify({
                "success": False,
                "error": "Password must contain at least 8 characters."
            }), 400

        password_hash = generate_password_hash(password)

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT facility_id
            FROM facilities
            WHERE facility_id = %s
        """, (facility_id,))

        if cursor.fetchone() is None:
            return jsonify({
                "success": False,
                "error": "Selected facility does not exist."
            }), 400

        cursor.execute("""
            INSERT INTO users
            (facility_id, full_name, username, password_hash,
             role, is_active)
            VALUES (%s, %s, %s, %s, 'healthcare_worker', 1)
        """, (
            facility_id,
            full_name,
            username,
            password_hash
        ))

        connection.commit()

        return jsonify({
            "success": True,
            "message": "Healthcare worker registered successfully."
        })

    except Exception as e:
        if connection:
            connection.rollback()

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


if __name__ == "__main__":
    app.run(debug=True)
