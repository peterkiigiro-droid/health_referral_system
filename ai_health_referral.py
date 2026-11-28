from database import get_connection



from datetime import datetime

hospitals = [
    {
        "id": 1,
        "name": "Kisii Teaching and Referral Hospital",
        "location": "Kisii",
        "level": "Teaching and Referral Hospital",
        "specialties": ["General Medicine", "Surgery", "Paediatrics"]
    },
    {
        "id": 2,
        "name": "Migori County Referral Hospital",
        "location": "Migori",
        "level": "County Referral Hospital",
        "specialties": ["General Medicine", "Surgery", "Maternity"]
    },
    {
        "id": 3,
        "name": "Kenyatta National Hospital",
        "location": "Nairobi",
        "level": "National Referral Hospital",
        "specialties": ["Specialist Services", "Surgery", "Cardiology"]
    }
]

def get_patient(patient_id):
    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM patients WHERE patient_id = %s",
            (patient_id,)
        )

        patient = cursor.fetchone()

        return patient

    except Exception as e:
        print("Error retrieving patient:", e)
        return None

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals() and connection.is_connected():
            connection.close()
def ai_assessment(symptoms, temperature, systolic,
                  diastolic, pulse, oxygen):

    symptoms = symptoms.lower()

    emergency_signs = [
        "unconscious",
        "not breathing",
        "severe bleeding",
        "seizure",
        "convulsion",
        "severe chest pain",
        "blue lips"
    ]

    urgent_signs = [
        "difficulty breathing",
        "persistent vomiting",
        "severe headache",
        "severe abdominal pain",
        "dehydration",
        "high fever"
    ]

    emergency_detected = any(
        sign in symptoms for sign in emergency_signs
    )

    if emergency_detected or oxygen < 90:
        return {
            "urgency": "Emergency",
            "recommendation": "Immediate emergency clinical assessment and stabilization."
        }

    if (
            systolic >= 180
            or diastolic >= 120
            or systolic < 90
            or temperature >= 40
            or pulse < 40
            or pulse > 150
            or any(sign in symptoms for sign in urgent_signs)

    ):
        return {
            "urgency": "Urgent",
            "recommendation": "Prompt clinical assessment and possible referral."
        }

    return {
        "urgency": "Routine",
        "recommendation": "Routine clinical assessment and monitoring."
    }
def assess_patient():
    print("\nPATIENT ASSESSMENT ")

    connection = get_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM patients")
    db_patients = cursor.fetchall()

    cursor.close()
    connection.close()

    if not db_patients:
        print("Register a patient first.")
        return

    try:
        patient_id = int(input("Enter patient ID: "))
    except ValueError:
        print("Invalid patient ID.")
        return

    patient = next(
        (p for p in db_patients if p["patient_id"] == patient_id),
        None
    )

    if patient is None:
        print("Patient not found.")
        return

    symptoms = input("Enter patient symptoms: ").strip()

    if not symptoms:
        print("Symptoms are required.")
        return

    try:
        temperature = float(input("Temperature (Celsius): "))
        systolic = int(input("Systolic blood pressure: "))
        diastolic = int(input("Diastolic blood pressure: "))
        pulse = int(input("Pulse rate: "))
        oxygen = float(input("Oxygen saturation (%): "))

        if not 25 <= temperature <= 45:
            raise ValueError

        if not 30 <= systolic <= 300:
            raise ValueError

        if not 20 <= diastolic <= 200:
            raise ValueError

        if not 10 <= pulse <= 300:
            raise ValueError

        if not 0 <= oxygen <= 100:
            raise ValueError

    except ValueError:
        print("Invalid vital signs. Check the values.")
        return

    result = ai_assessment(
        symptoms,
        temperature,
        systolic,
        diastolic,
        pulse,
        oxygen
    )

    urgency_mapping = {
        "Emergency": "High",
        "Urgent": "Medium",
        "Routine": "Low",
        "High": "High",
        "Medium": "Medium",
        "Low": "Low"
    }

    urgency = urgency_mapping.get(result["urgency"])

    if urgency is None:
        print("Invalid AI urgency level:", result["urgency"])
        return

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
                       SELECT user_id
                       FROM users
                       WHERE facility_id = %s
                         AND role = 'healthcare_worker'
                         AND is_active = 1 LIMIT 1
                       """, (patient["facility_id"],))
        worker = cursor.fetchone()

        if worker is None:
            print("No active healthcare worker account found.")
            return

        assessed_by = worker[0]

        observations = f"Oxygen saturation: {oxygen}%"

        sql = """
            INSERT INTO assessments
            (patient_id, assessed_by, symptoms, temperature,
             systolic_bp, diastolic_bp, pulse_rate, observations,
             urgency, ai_recommendation)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            patient_id,
            assessed_by,
            symptoms,
            temperature,
            systolic,
            diastolic,
            pulse,
            observations,
            urgency,
            result["recommendation"]
        )

        cursor.execute(sql, values)
        connection.commit()

        assessment_id = cursor.lastrowid

        assessment = {
            "id": assessment_id,
            "patient_id": patient_id,
            "symptoms": symptoms,
            "temperature": temperature,
            "blood_pressure": f"{systolic}/{diastolic}",
            "pulse": pulse,
            "oxygen": oxygen,
            "urgency": result["urgency"],
            "recommendation": result["recommendation"],
            "date": datetime.now().strftime("%d-%m-%Y %H:%M"),
            "reviewed": False
        }



        print("\nAI ASSESSMENT RESULTS ")
        print("Patient:", patient["full_name"])
        print("Assessment ID:", assessment_id)
        print("Urgency:", result["urgency"])
        print("Recommendation:", result["recommendation"])
        print("Date:", assessment["date"])
        print("\nAssessment saved successfully in MySQL.")
        print("Healthcare worker review is required.")

    except Exception as e:
        if connection:
            connection.rollback()
        print("Assessment saving failed:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def recommend_hospital():
    print("\n HOSPITAL RECOMMENDATION ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        print("Retrieving assessment from MySQL...")

        try:
            assessment_id = int(input("Enter assessment ID: "))
        except ValueError:
            print("Invalid assessment ID.")
            return

        cursor.execute("""
            SELECT * FROM assessments
            WHERE assessment_id = %s
        """, (assessment_id,))

        assessment = cursor.fetchone()

        if assessment is None:
            print("Assessment not found.")
            return

        cursor.execute("""
            SELECT * FROM patients
            WHERE patient_id = %s
        """, (assessment["patient_id"],))

        patient = cursor.fetchone()

        if patient is None:
            print("Patient not found.")
            return

        urgency_mapping = {
            "High": "Emergency",
            "Medium": "Urgent",
            "Low": "Routine"
        }

        urgency = urgency_mapping.get(assessment["urgency"])

        if urgency == "Emergency":
            recommended = hospitals[2]

        elif urgency == "Urgent":
            recommended = hospitals[0]

        else:
            recommended = hospitals[1]

        print("\nAI Recommended Hospital:")
        print("Hospital:", recommended["name"])
        print("Location:", recommended["location"])
        print("Level:", recommended["level"])
        print("Specialties:", ", ".join(recommended["specialties"]))

        print("\nThis is a preliminary recommendation.")
        print("Hospital suitability and availability must be verified.")

        approval = input(
            "\nHealthcare worker approves referral? (yes/no): "
        ).strip().lower()

        if approval != "yes":
            print("Referral not created. Further clinical review required.")
            return

        # Find the receiving hospital in the facilities table
        cursor.execute("""
            SELECT facility_id
            FROM facilities
            WHERE facility_name = %s
        """, (recommended["name"],))

        receiving = cursor.fetchone()

        if receiving is None:
            print("Recommended hospital is not registered in facilities.")
            return

        # Find the healthcare worker
        cursor.execute("""
                       SELECT user_id
                       FROM users
                       WHERE facility_id = %s
                         AND role = 'healthcare_worker'
                         AND is_active = 1 LIMIT 1
                       """, (patient["facility_id"],))
        worker = cursor.fetchone()

        if worker is None:
            print("Healthcare worker account not found.")
            return

        # Save referral in MySQL
        sql = """
            INSERT INTO referrals
            (assessment_id, patient_id, sending_facility,
             receiving_facility, created_by, referral_reason, urgency)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            assessment["assessment_id"],
            patient["patient_id"],
            patient["facility_id"],
            receiving["facility_id"],
            worker["user_id"],
            assessment["ai_recommendation"],
            assessment["urgency"]
        )

        cursor.execute(sql, values)
        connection.commit()

        referral_id = cursor.lastrowid

        referral = {
            "id": referral_id,
            "patient_id": patient["patient_id"],
            "patient_name": patient["full_name"],
            "hospital": recommended["name"],
            "urgency": urgency,
            "status": "Created",
            "date": datetime.now().strftime("%d-%m-%Y %H:%M")
        }



        print("\nReferral successfully created.")
        print("Referral ID:", referral_id)
        print("Patient:", patient["full_name"])
        print("Receiving Hospital:", recommended["name"])
        print("Status: Created")
        print("Referral saved successfully in MySQL.")

    except Exception as e:
        if connection:
            connection.rollback()

        print("Referral creation failed:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def view_patients():
    print("\nREGISTERED PATIENTS ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT * FROM patients ORDER BY patient_id")

        patients_list = cursor.fetchall()

        if not patients_list:
            print("No patients registered.")
            return

        for patient in patients_list:
            print("\nPatient ID:", patient["patient_id"])
            print("Patient Number:", patient["patient_number"])
            print("Name:", patient["full_name"])
            print("Age:", patient["age"])
            print("Gender:", patient["gender"])
            print("Phone:", patient["phone"])
            print("Facility ID:", patient["facility_id"])

    except Exception as e:
        print("Unable to retrieve patients:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def view_assessments():
    print("\nASSESSMENT RECORDS ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                a.assessment_id,
                a.patient_id,
                p.full_name,
                a.symptoms,
                a.temperature,
                a.systolic_bp,
                a.diastolic_bp,
                a.pulse_rate,
                a.observations,
                a.urgency,
                a.ai_recommendation,
                a.clinical_officer_decision
            FROM assessments a
            JOIN patients p ON a.patient_id = p.patient_id
            ORDER BY a.assessment_id
        """

        cursor.execute(sql)
        records = cursor.fetchall()

        if not records:
            print("No assessments available.")
            return

        for assessment in records:
            print("\nAssessment ID:", assessment["assessment_id"])
            print("Patient ID:", assessment["patient_id"])
            print("Patient:", assessment["full_name"])
            print("Symptoms:", assessment["symptoms"])
            print("Temperature:", assessment["temperature"])
            print(
                "Blood Pressure:",
                assessment["systolic_bp"],
                "/",
                assessment["diastolic_bp"]
            )
            print("Pulse Rate:", assessment["pulse_rate"])
            print("Observations:", assessment["observations"])
            print("Urgency:", assessment["urgency"])
            print("Recommendation:", assessment["ai_recommendation"])

            if assessment["clinical_officer_decision"]:
                print("Clinical Decision:", assessment["clinical_officer_decision"])
                print("Reviewed: Yes")
            else:
                print("Reviewed: No")

    except Exception as e:
        print("Unable to retrieve assessments:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def review_assessment():
    print("\nCLINICAL REVIEW ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            assessment_id = int(input("Enter assessment ID: "))
        except ValueError:
            print("Invalid assessment ID.")
            return

        cursor.execute("""
            SELECT * FROM assessments
            WHERE assessment_id = %s
        """, (assessment_id,))

        assessment = cursor.fetchone()

        if assessment is None:
            print("Assessment not found.")
            return

        print("AI urgency:", assessment["urgency"])
        print("AI recommendation:", assessment["ai_recommendation"])

        if assessment["reviewed_at"] is not None:
            print("This assessment has already been reviewed.")
            print("Clinical decision:", assessment["clinical_officer_decision"])
            return

        decision = input(
            "Has the healthcare worker reviewed this assessment? (yes/no): "
        ).strip().lower()

        if decision != "yes":
            print("Assessment remains awaiting review.")
            return

        clinical_decision = input(
            "Enter the healthcare worker's clinical decision: "
        ).strip()

        if not clinical_decision:
            print("Clinical decision is required.")
            return

        cursor.execute("""
            SELECT user_id
            FROM users
            WHERE facility_id = (
                SELECT facility_id
                FROM patients
                WHERE patient_id = %s
            )
            AND role = 'healthcare_worker'
            AND is_active = 1
            LIMIT 1
        """, (assessment["patient_id"],))

        worker = cursor.fetchone()

        if worker is None:
            print("Healthcare worker account not found.")
            return

        cursor.execute("""
            UPDATE assessments
            SET clinical_officer_decision = %s,
                reviewed_by = %s,
                reviewed_at = NOW()
            WHERE assessment_id = %s
        """, (
            clinical_decision,
            worker["user_id"],
            assessment_id
        ))

        connection.commit()

        print("\nAssessment successfully reviewed.")
        print("Assessment ID:", assessment_id)
        print("Clinical decision:", clinical_decision)
        print("Healthcare worker ID:", worker["user_id"])

    except Exception as e:
        if connection:
            connection.rollback()

        print("Clinical review failed:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def view_referrals():
    print("\nREFERRAL TRACKING ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        sql = """
            SELECT
                r.referral_id,
                r.patient_id,
                p.full_name,
                f.facility_name AS hospital_name,
                r.referral_reason,
                r.urgency,
                r.status,
                r.created_at
            FROM referrals r
            JOIN patients p
                ON r.patient_id = p.patient_id
            JOIN facilities f
                ON r.receiving_facility = f.facility_id
            ORDER BY r.referral_id
        """

        cursor.execute(sql)
        records = cursor.fetchall()

        if not records:
            print("No referrals available.")
            return

        for referral in records:
            print("\nReferral ID:", referral["referral_id"])
            print("Patient ID:", referral["patient_id"])
            print("Patient:", referral["full_name"])
            print("Hospital:", referral["hospital_name"])
            print("Reason:", referral["referral_reason"])
            print("Urgency:", referral["urgency"])
            print("Status:", referral["status"])
            print("Date:", referral["created_at"])

    except Exception as e:
        print("Unable to retrieve referrals:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def update_referral():
    print("\nUPDATE REFERRAL STATUS ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            referral_id = int(input("Enter referral ID: "))
        except ValueError:
            print("Invalid referral ID.")
            return

        cursor.execute("""
            SELECT * FROM referrals
            WHERE referral_id = %s
        """, (referral_id,))

        referral = cursor.fetchone()

        if referral is None:
            print("Referral not found.")
            return

        print("\nCurrent status:", referral["status"])

        print("\n1. Sent")
        print("2. Accepted")
        print("3. Rejected")
        print("4. Completed")
        print("5. Cancelled")

        choice = input("Select new status: ")

        statuses = {
            "1": "Sent",
            "2": "Accepted",
            "3": "Rejected",
            "4": "Completed",
            "5": "Cancelled"
        }

        if choice not in statuses:
            print("Invalid status selection.")
            return

        new_status = statuses[choice]
        previous_status = referral["status"]

        if new_status == previous_status:
            print("The referral already has this status.")
            return

        cursor.execute("""
            SELECT user_id
            FROM users
            WHERE facility_id = %s
            AND role = 'healthcare_worker'
            AND is_active = 1
            LIMIT 1
        """, (referral["sending_facility"],))

        worker = cursor.fetchone()

        if worker is None:
            print("Healthcare worker account not found.")
            return

        updated_by = worker["user_id"]

        cursor.execute("""
            UPDATE referrals
            SET status = %s
            WHERE referral_id = %s
        """, (new_status, referral_id))

        cursor.execute("""
            INSERT INTO referral_status_history
            (referral_id, updated_by, previous_status, new_status)
            VALUES (%s, %s, %s, %s)
        """, (
            referral_id,
            updated_by,
            previous_status,
            new_status
        ))

        connection.commit()



        print("\nReferral status updated successfully.")
        print("Referral ID:", referral_id)
        print("Previous status:", previous_status)
        print("New status:", new_status)
        print("Changes saved in MySQL.")

    except Exception as e:
        if connection:
            connection.rollback()

        print("Referral update failed:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def dashboard():
    print("\nSYSTEM DASHBOARD ")

    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM patients")
        total_patients = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM assessments")
        total_assessments = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT urgency, COUNT(*) AS total
            FROM assessments
            GROUP BY urgency
        """)

        urgency_results = cursor.fetchall()

        emergency = 0
        urgent = 0
        routine = 0

        for row in urgency_results:
            if row["urgency"] == "High":
                emergency = row["total"]

            elif row["urgency"] == "Medium":
                urgent = row["total"]

            elif row["urgency"] == "Low":
                routine = row["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM referrals")
        total_referrals = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT status, COUNT(*) AS total
            FROM referrals
            GROUP BY status
        """)

        status_results = cursor.fetchall()

        pending = 0
        accepted = 0
        completed = 0
        rejected = 0
        cancelled = 0

        for row in status_results:
            if row["status"] in ("Created", "Sent"):
                pending += row["total"]

            elif row["status"] == "Accepted":
                accepted = row["total"]

            elif row["status"] == "Completed":
                completed = row["total"]

            elif row["status"] == "Rejected":
                rejected = row["total"]

            elif row["status"] == "Cancelled":
                cancelled = row["total"]

        print("Total patients:", total_patients)
        print("Total assessments:", total_assessments)
        print("Emergency cases:", emergency)
        print("Urgent cases:", urgent)
        print("Routine cases:", routine)
        print("Total referrals:", total_referrals)
        print("Pending referrals:", pending)
        print("Accepted referrals:", accepted)
        print("Completed referrals:", completed)
        print("Rejected referrals:", rejected)
        print("Cancelled referrals:", cancelled)
    except Exception as e:
        print("Unable to load dashboard:", e)

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
def register_patient():
    try:
        connection = get_connection()
        cursor = connection.cursor()

        print("\nREGISTER NEW PATIENT")

        patient_number = input("Enter Patient Number: ")
        full_name = input("Enter Full Name: ")
        age = int(input("Enter Age: "))
        gender = input("Enter Gender: ")
        phone = input("Enter Phone Number: ")

        facility_id = 4

        sql = """
            INSERT INTO patients
            (facility_id, patient_number, full_name, age, gender, phone)
            VALUES (%s, %s, %s, %s, %s, %s)
        """

        values = (facility_id, patient_number, full_name, age, gender, phone)

        cursor.execute(sql, values)
        connection.commit()

        print("\nPatient registered successfully in MySQL!")
        print("Patient ID:", cursor.lastrowid)

    except Exception as e:
        print("Error registering patient:", e)

    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'connection' in locals() and connection.is_connected():
            connection.close()

def main():

    while True:
        print("\n")
        print("   AI-SUPPORTED RURAL HEALTH REFERRAL SYSTEM  ")
        print("\n")

        print("1. Register Patient")
        print("2. Assess Patient")
        print("3. Recommend Referral Hospital")
        print("4. Review AI Assessment")
        print("5. View Patients")
        print("6. View Assessments")
        print("7. View Referrals")
        print("8. Update Referral Status")
        print("9. Dashboard")
        print("10. Exit")

        choice = input("\nEnter your choice: ")

        if choice == "1":
            register_patient()

        elif choice == "2":
            assess_patient()

        elif choice == "3":
            recommend_hospital()

        elif choice == "4":
            review_assessment()

        elif choice == "5":
            view_patients()

        elif choice == "6":
            view_assessments()

        elif choice == "7":
            view_referrals()

        elif choice == "8":
            update_referral()

        elif choice == "9":
            dashboard()

        elif choice == "10":
            print("\nThank you for using the system.")
            break

        else:
            print("\nInvalid choice. Try again.")

if __name__ == "__main__":
    try:
        connection = get_connection()
        print("MySQL Database Connected Successfully!")
        connection.close()

    except Exception as e:
        print("Database connection failed:", e)

    main()
