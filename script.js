/* HOSPITAL DATABASE - DEMONSTRATION DATA */

const hospitals = [

    {
        id: 1,
        name: "Migori County Referral Hospital",
        location: "Migori",
        services: [
            "Emergency",
            "General Medicine",
            "Surgery",
            "Maternity"
        ]
    },

    {
        id: 2,
        name: "Kisii Teaching and Referral Hospital",
        location: "Kisii",
        services: [
            "Emergency",
            "Specialist Care",
            "Surgery",
            "Maternity",
            "Orthopaedics",
            "ICU"
        ]
    },

    {
        id: 3,
        name: "Kenyatta National Hospital",
        location: "Nairobi",
        services: [
            "Emergency",
            "Specialist Care",
            "Surgery",
            "ICU",
            "Cardiology",
            "Neurology",
            "Oncology"
        ]
    },

    {
        id: 5,
        name: "Jaramogi Oginga Odinga Teaching and Referral Hospital",
        location: "Kisumu",
        services: [
            "Emergency",
            "Surgery",
            "Orthopaedics",
            "Specialist Care",
            "Maternity"
        ]
    },

    {
        id: 6,
        name: "Homa Bay County Referral Hospital",
        location: "Homa Bay",
        services: [
            "Emergency",
            "General Medicine",
            "Maternity",
            "Surgery"
        ]
    },

    {
        id: 7,
        name: "Moi Teaching and Referral Hospital",
        location: "Eldoret",
        services: [
            "Emergency",
            "ICU",
            "Cardiology",
            "Neurology",
            "Oncology",
            "Surgery"
        ]
    },

    {
        id: 8,
        name: "Tenwek Hospital",
        location: "Bomet",
        services: [
            "Emergency",
            "Surgery",
            "Orthopaedics",
            "Cardiology",
            "Maternity"
        ]
    }

];


/* APPLICATION STATE */

let state;

try {

    state = JSON.parse(
        localStorage.getItem("rhrState") ||
        '{"patients":[],"referrals":[],"offline":[],"feedback":[],"lastAssessment":null}'
    );

} catch (error) {

    state = {
        patients: [],
        referrals: [],
        offline: [],
        feedback: [],
        lastAssessment: null
    };

}

state.patients ||= [];
state.referrals ||= [];
state.offline ||= [];
state.feedback ||= [];


function save() {

    localStorage.setItem(
        "rhrState",
        JSON.stringify(state)
    );

}


const $ = id => document.getElementById(id);


function escapeHTML(value) {

    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[char]);

}


/* NAVIGATION */

function show(section) {

    document.querySelectorAll(".section").forEach(s => {

        s.classList.remove("active");

    });

    const target = $(section);

    if (target) {

        target.classList.add("active");

        if (section === "hospitalInbox") {
            renderHospitalInbox();
        }

        if (section === "hospitals") {
            renderHospitals();
        }

    }

}


document.querySelectorAll("[data-section]").forEach(button => {

    button.addEventListener("click", () => {

        show(button.dataset.section);

    });

});


/* NOTIFICATIONS */

function notify(message) {

    const notification = $("notification");

    if (!notification) return;

    notification.textContent = message;

    notification.classList.add("show");

    setTimeout(() => {

        notification.classList.remove("show");

    }, 4000);

}


/* LOGIN */
const loginForm = $("loginForm");

if (loginForm) {

    loginForm.addEventListener("submit", async event => {

        event.preventDefault();

        const username = $("username").value.trim();
        const password = $("password").value;
        const role = $("role").value;

        try {

            const response = await fetch("/api/login", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    username: username,
                    password: password,
                    role: role
                })
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                notify(data.error || "Login failed.");
                return;
            }

            $("loginScreen").classList.add("hidden");
            $("app").classList.remove("hidden");

            $("userName").textContent = data.user.full_name;
            $("userRole").textContent = data.user.role;
            $("manageWorkersNav").classList.toggle(
    "hidden",
    data.user.role !== "administrator"
);

if (data.user.role === "administrator") {
    await loadFacilities();
}

            save();
            refresh();
            await loadPatients();

            notify("Welcome, " + data.user.full_name + ".");

        } catch (error) {

            notify("Unable to connect to the server.");

            console.error(error);

        }

    });

}


/* LOGOUT */

$("logout").onclick = () => {

    $("app").classList.add("hidden");

    $("loginScreen").classList.remove("hidden");

};


/* PATIENT ASSESSMENT */

function assess() {

    const symptoms = [

        ...document.querySelectorAll(
            "#assessmentForm .checks input:checked"
        )

    ].map(x => x.value);


    const temp = Number($("temperature").value);

    const hr = Number($("heartRate").value);

    const oxy = Number($("oxygen").value);


    let score = 0;


    if (symptoms.includes("Difficulty breathing")) {
        score += 4;
    }

    if (symptoms.includes("Chest pain")) {
        score += 4;
    }

    if (symptoms.includes("High fever")) {
        score += 2;
    }

    if (symptoms.includes("Severe headache")) {
        score += 2;
    }

    if (symptoms.includes("Severe abdominal pain")) {
        score += 2;
    }

    if (temp >= 39) {
        score += 2;
    }

    if (hr >= 120 || (hr > 0 && hr <= 50)) {
        score += 2;
    }

    if (oxy > 0 && oxy < 92) {
        score += 5;
    } else if (oxy >= 92 && oxy < 95) {
        score += 2;
    }


    let urgency;

    if (score >= 5) {

        urgency = "HIGH";

    } else if (score >= 2) {

        urgency = "MEDIUM";

    } else {

        urgency = "LOW";

    }


    return {

        urgency,
        score,
        symptoms,
        temp,
        hr,
        oxy

    };

}



$("assessmentForm").addEventListener("submit", async event => {

    event.preventDefault();

    const patientId = $("patientId").value.trim();
    const patientName = $("patientName").value.trim();
    const phone = $("patientContact").value.trim();
    const age = $("age").value;
    const gender = $("sex").value;

    const symptoms = [
        ...document.querySelectorAll(
            "#assessmentForm .checks input:checked"
        )
    ].map(x => x.value);

    const temperature = $("temperature").value;
    const systolicBP = $("systolicBP").value;
    const diastolicBP = $("diastolicBP").value;
    const pulse = $("heartRate").value;
    const oxygen = $("oxygen").value;
    const observations = $("observations").value;

    if (
        !patientId ||
        !patientName ||
        !age ||
        !gender ||
        symptoms.length === 0 ||
        !temperature ||
        !systolicBP ||
        !diastolicBP ||
        !pulse ||
        !oxygen
    ) {
        notify("Complete all required patient and clinical details.");
        return;
    }

    const assessmentData = {
        patient_number: patientId,
        full_name: patientName,
        phone: phone,
        age: age,
        gender: gender,
        symptoms: symptoms,
        temperature: temperature,
        systolic_bp: systolicBP,
        diastolic_bp: diastolicBP,
        pulse_rate: pulse,
        oxygen: oxygen,
        observations: observations
    };

    try {

        const response = await fetch("/api/assess", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(assessmentData)
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            notify(data.error || "Assessment could not be saved.");
            return;
        }

        const patient = {
            id: patientId,
            dbPatientId: data.patient_id,
            assessmentId: data.assessment_id,
            name: patientName,
            contact: phone,
            age: age,
            sex: gender,
            symptoms: symptoms,
            temp: temperature,
            systolicBP: systolicBP,
            diastolicBP: diastolicBP,
            hr: pulse,
            oxy: oxygen,
            observations: observations,
            urgency: data.urgency_level.toUpperCase(),
            recommendation: data.recommendation,
            date: new Date().toLocaleString()
        };

        state.lastAssessment = patient;

        await loadPatients();

        save();
        refresh();

        $("assessmentResult").innerHTML = `
            <div class="result ${patient.urgency.toLowerCase()}">

                <h2>${patient.urgency} Urgency Recommendation</h2>

                <p>Patient: ${escapeHTML(patient.name)}</p>

                <p>Patient ID: ${escapeHTML(patient.id)}</p>

                <p>Assessment ID: ${data.assessment_id}</p>

                <p>Recommendation: ${escapeHTML(data.recommendation)}</p>

                <p>
                    Healthcare worker must review this recommendation
                    before making a clinical decision.
                </p>

                <button onclick="show('referrals')">
                    Continue to Referral
                </button>

            </div>
        `;

        notify("Patient and assessment saved successfully in MySQL.");

    } catch (error) {

        console.error("Assessment error:", error);
        notify("Could not connect to the Flask server.");

    }

})
/* HOSPITAL DISPLAY */

function renderHospitals(search = "") {

    const hospitalList = $("hospitalList");

    if (!hospitalList) return;


    const filtered = hospitals.filter(h => {

        const text = (

            h.name + " " +
            h.location + " " +
            h.services.join(" ")

        ).toLowerCase();

        return text.includes(search.toLowerCase());

    });


    hospitalList.innerHTML = filtered.map(h => `

        <div class="hospital">

            <h3>${escapeHTML(h.name)}</h3>

            <p>📍 ${escapeHTML(h.location)}</p>

            <p>
                <b>Available demonstration services:</b>
            </p>

            <p>${h.services.map(escapeHTML).join(", ")}</p>

            <button onclick="selectHospital(${h.id})">
                Select Hospital
            </button>

        </div>

    `).join("") || "<p>No matching hospitals found.</p>";

}


$("hospitalSearch").addEventListener("input", event => {

    renderHospitals(event.target.value);

});


function selectHospital(id) {

    const hospitalSelect = $("hospitalSelect");

    hospitalSelect.value = id;

    updateServices();

    show("referrals");

}


/* HOSPITAL SERVICE SELECTION */

function populateHospitalSelect() {

    $("hospitalSelect").innerHTML = `

        <option value="">Select hospital</option>

        ${hospitals.map(h => `

            <option value="${h.id}">
                ${escapeHTML(h.name)}
            </option>

        `).join("")}

    `;


    $("serviceSelect").innerHTML = `

        <option value="">Select required service</option>

        ${[...new Set(hospitals.flatMap(h => h.services))]
            .sort()
            .map(service => `

                <option value="${escapeHTML(service)}">
                    ${escapeHTML(service)}
                </option>

            `).join("")}

    `;

}


function updateServices() {

    const selectedService = $("serviceSelect").value;

    const hospitalSelect = $("hospitalSelect");

    const service = $("serviceSelect").value;


    const filteredHospitals = hospitals.filter(h =>

        !service || h.services.includes(service)

    );


    hospitalSelect.innerHTML = `

        <option value="">Select hospital</option>

        ${filteredHospitals.map(h => `

            <option value="${h.id}">
                ${escapeHTML(h.name)}
            </option>

        `).join("")}

    `;

}


$("serviceSelect").addEventListener("change", updateServices);


/* REFERRAL CREATION */
/* REFERRAL CREATION */

$("createReferral").onclick = async () => {

    const patient = state.lastAssessment;

    if (!patient) {
        notify("Assess a patient first.");
        return;
    }

    const hospital = hospitals.find(
        h => h.id == $("hospitalSelect").value
    );

    const service = $("serviceSelect").value;

    if (!hospital || !service) {
        notify("Select a suitable hospital and service.");
        return;
    }

    if (!hospital.services.includes(service)) {
        notify("This hospital does not list that service.");
        return;
    }

    const symptomsText = Array.isArray(patient.symptoms)
        ? patient.symptoms.join(", ")
        : patient.symptoms;

    const referral = {
        patient: patient.dbPatientId,
        patientName: patient.name,
        patientContact: patient.contact,
        age: patient.age,
        sex: patient.sex,
        symptoms: symptomsText,
        temperature: patient.temp,
        heartRate: patient.hr,
        oxygen: patient.oxy,
        observations: patient.observations,
        urgency: patient.urgency,
        hospitalId: hospital.id,
        hospital: hospital.name,
        service: service,
        status: "Created",
        date: new Date().toLocaleString(),
        reason: ""
    };

    if (!navigator.onLine) {

        referral.status = "Pending Synchronization";

        state.offline.push(referral);
        state.referrals.push(referral);

        save();
        refresh();

        notify("Referral saved for synchronization.");

        return;
    }

    try {

        const response = await fetch("/api/referrals", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                assessment_id: patient.assessmentId,
                patient_id: patient.dbPatientId,
                receiving_facility: hospital.id,
                service: service,
                symptoms: symptomsText
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || "Referral creation failed.");
        }

        referral.id = data.referral_id;
        referral.status = data.status;

        state.referrals.push(referral);

        save();
        refresh();

        notify("Referral saved successfully in MySQL.");

    } catch (error) {

        notify("Referral error: " + error.message);

        console.error(error);
    }

};
/* HOSPITAL INBOX */

function renderHospitalInbox() {

    const hospitalId = Number($("inboxHospital").value);

    const hospitalReferrals = $("hospitalReferrals");


    const incoming = state.referrals.filter(r =>

        r.hospitalId === hospitalId

    );


    if (!incoming.length) {

        hospitalReferrals.innerHTML = `

            <div class="card">

                No incoming referrals for this hospital.

            </div>

        `;

        return;

    }


    hospitalReferrals.innerHTML = incoming.map(r => `

        <div class="referral-item">

            <h3>${escapeHTML(r.id)}</h3>

            <p><b>Patient:</b> ${escapeHTML(r.patientName)}</p>

            <p><b>Patient ID:</b> ${escapeHTML(r.patient)}</p>

            <p><b>Age:</b> ${escapeHTML(r.age)}</p>

            <p><b>Sex:</b> ${escapeHTML(r.sex)}</p>

            <p><b>Contact:</b> ${escapeHTML(r.patientContact)}</p>

            <p><b>Symptoms:</b> ${escapeHTML(r.symptoms.join(", "))}</p>

            <p><b>Temperature:</b> ${escapeHTML(r.temperature)}</p>

            <p><b>Heart Rate:</b> ${escapeHTML(r.heartRate)}</p>

            <p><b>Oxygen:</b> ${escapeHTML(r.oxygen)}</p>

            <p><b>Observations:</b> ${escapeHTML(r.observations)}</p>

            <p><b>Urgency recommendation:</b> ${escapeHTML(r.urgency)}</p>

            <p><b>Required Service:</b> ${escapeHTML(r.service)}</p>

            <p><b>Date:</b> ${escapeHTML(r.date)}</p>

            <p><b>Status:</b> ${escapeHTML(r.status)}</p>

            <label for="status-${escapeHTML(r.id)}">
                Update Referral Status
            </label>

            <select id="status-${escapeHTML(r.id)}">

                <option>Created</option>
                <option>Received</option>
                <option>Accepted</option>
                <option>Rejected</option>
                <option>Patient Arrived</option>
                <option>In Treatment</option>
                <option>Completed</option>
                <option>Cancelled</option>

            </select>

            <label for="reason-${escapeHTML(r.id)}">
                Reason or Update
            </label>

            <textarea
                id="reason-${escapeHTML(r.id)}"
                rows="2"
                placeholder="Enter reason or update"
            >${escapeHTML(r.reason)}</textarea>

            <button onclick="updateReferralStatus('${escapeHTML(r.id)}')">

                Update Referral

            </button>

        </div>

    `).join("");


    incoming.forEach(r => {

        const statusSelect = $("status-" + r.id);

        if (statusSelect) {
            statusSelect.value = r.status;
        }

    });

}


function updateReferralStatus(id) {

    const referral = state.referrals.find(r => r.id === id);

    if (!referral) return;


    const status = $("status-" + id).value;

    const reason = $("reason-" + id).value;


    if (
        status === "Rejected" &&
        !reason.trim()
    ) {

        notify("Provide a reason for rejecting the referral.");

        return;

    }


    referral.status = status;

    referral.reason = reason;

    referral.updatedAt = new Date().toLocaleString();


    save();

    refresh();

    renderHospitalInbox();

    notify("Referral status updated.");

}


/* HOSPITAL SELECT */

function populateInbox() {

    $("inboxHospital").innerHTML = hospitals.map(h => `

        <option value="${h.id}">
            ${escapeHTML(h.name)}
        </option>

    `).join("");


    renderHospitalInbox();

}


$("inboxHospital").addEventListener("change", renderHospitalInbox);


/* REFERRAL LIST */

function renderReferrals() {

    $("referralList").innerHTML = state.referrals.map(r => `

        <div class="referral-item">

            <b>${escapeHTML(r.id)}</b>

            <p>Patient: ${escapeHTML(r.patientName)}</p>

            <p>Hospital: ${escapeHTML(r.hospital)}</p>

            <p>Service: ${escapeHTML(r.service)}</p>

            <p>Urgency: ${escapeHTML(r.urgency)}</p>

            <span class="status">
                ${escapeHTML(r.status)}
            </span>

        </div>

    `).join("") || "<div class='card'>No referrals created yet.</div>";

}


/* REFERRAL TRACKING */

function renderTracking() {

    $("trackingList").innerHTML = state.referrals.map(r => `

        <div class="referral-item">

            <b>${escapeHTML(r.id)}</b>

            <p>Patient: ${escapeHTML(r.patientName)}</p>

            <p>Receiving hospital: ${escapeHTML(r.hospital)}</p>

            <p>Service: ${escapeHTML(r.service)}</p>

            <span class="status">
                ${escapeHTML(r.status)}
            </span>

            <p>${escapeHTML(r.reason)}</p>

        </div>

    `).join("") || "<div class='card'>No referrals to track.</div>";

}


/* OFFLINE MANAGEMENT */

function renderOffline() {

    $("offlineList").innerHTML = state.offline.map(r => `

        <div class="offline-item">

            <b>${escapeHTML(r.id)}</b>

            <p>Patient: ${escapeHTML(r.patientName)}</p>

            <p>Hospital: ${escapeHTML(r.hospital)}</p>

            <p>Status: ${escapeHTML(r.status)}</p>

        </div>

    `).join("") || "<div class='card'>No pending offline referrals.</div>";

}


$("syncOffline").onclick = () => {

    if (!navigator.onLine) {

        notify("Internet connection is unavailable.");

        return;

    }


    if (!state.offline.length) {

        notify("No pending referrals to synchronize.");

        return;

    }


    /*
       This demonstration only marks local records as synchronized.
       Actual transmission requires a backend server.
    */

    state.offline.forEach(r => {

        r.status = "Created";

    });


    state.offline = [];

    save();

    refresh();

    notify("Local demonstration synchronization completed.");

};


window.addEventListener("online", () => {

    notify("Internet connection restored.");

});


window.addEventListener("offline", () => {

    notify("Internet connection lost. New referrals will be saved locally.");

});


/* FEEDBACK */

$("feedbackForm").addEventListener("submit", event => {

    event.preventDefault();


    state.feedback.push({

        role: $("testerRole").value,

        ease: $("ease").value,

        text: $("feedback").value,

        date: new Date().toLocaleString()

    });


    $("feedback").value = "";

    save();

    refresh();

    notify("Feedback submitted.");

});


/* FEEDBACK DISPLAY */

function renderFeedback() {

    $("feedbackList").innerHTML = state.feedback.map(f => `

        <div class="feedback-item">

            <b>${escapeHTML(f.role)}</b>

            <p>${escapeHTML(f.ease)}</p>

            <p>${escapeHTML(f.text)}</p>

            <small>${escapeHTML(f.date)}</small>

        </div>

    `).join("");

}


/* DASHBOARD */


async function loadPatients() {
    try {
        const response = await fetch("/api/patients");
        const data = await response.json();

        if (data.success) {
            state.patients = data.patients;
            refresh();
            console.log("Patients loaded from MySQL:", data.patients);
        } else {
            console.error("Failed to load patients:", data.error);
        }

    } catch (error) {
        console.error("Database connection error:", error);
    }
}
function refresh() {

    $("patientCount").textContent = state.patients.length;


    $("highCount").textContent = state.patients.filter(

        p => p.urgency === "HIGH"

    ).length;


    $("referralCount").textContent = state.referrals.length;


    $("offlineCount").textContent = state.offline.length;


    $("receivedCount").textContent = state.referrals.filter(

        r => ["Received", "Accepted", "Patient Arrived", "In Treatment", "Completed"].includes(r.status)

    ).length;


    if (state.lastAssessment) {

        $("summaryPatient").textContent =
            state.lastAssessment.name;

        $("summaryUrgency").textContent =
            state.lastAssessment.urgency;

    }


    renderReferrals();

    renderTracking();

    renderOffline();

    renderFeedback();

    renderHospitalInbox();

}


/* ACCESSIBILITY SYSTEM */

let fontLevel = 0;


let settings = {};

try {

    settings = JSON.parse(
        localStorage.getItem("accessibilitySettings") || "{}"
    );

} catch (error) {

    settings = {};

}


function updateFont() {

    document.body.classList.remove(
        "large-text",
        "extra-large-text"
    );


    if (fontLevel === 1) {

        document.body.classList.add("large-text");

    }


    if (fontLevel === 2) {

        document.body.classList.add("extra-large-text");

    }

}


function saveSettings() {

    localStorage.setItem(

        "accessibilitySettings",

        JSON.stringify({

            fontLevel,

            highContrast: document.body.classList.contains(
                "high-contrast"
            )

        })

    );

}


fontLevel = settings.fontLevel || 0;

updateFont();


if (settings.highContrast) {

    document.body.classList.add("high-contrast");

}


/* TEXT ANNOUNCEMENT */

function announce(message) {

    $("accessibilityStatus").textContent = message;

    if ("speechSynthesis" in window) {

        speechSynthesis.cancel();

        const speech = new SpeechSynthesisUtterance(message);

        speech.rate = 0.9;

        speechSynthesis.speak(speech);

    }

}


/* INCREASE FONT */

$("increaseFont").onclick = () => {

    if (fontLevel < 2) {

        fontLevel++;

        updateFont();

        saveSettings();

    }

    announce("Text size increased.");

};


/* DECREASE FONT */

$("decreaseFont").onclick = () => {

    if (fontLevel > 0) {

        fontLevel--;

        updateFont();

        saveSettings();

    }

    announce("Text size decreased.");

};


/* HIGH CONTRAST */

$("contrastToggle").onclick = () => {

    document.body.classList.toggle("high-contrast");

    saveSettings();

    announce(

        document.body.classList.contains("high-contrast")

            ? "High contrast enabled."

            : "High contrast disabled."

    );

};


/* TEXT TO SPEECH */

$("speechToggle").onclick = () => {

    if (!("speechSynthesis" in window)) {

        announce("Text to speech is not supported.");

        return;

    }


    const activeSection = document.querySelector(

        ".section.active"

    );


    if (!activeSection) return;


    speechSynthesis.cancel();


    const speech = new SpeechSynthesisUtterance(

        activeSection.innerText

    );


    speech.rate = 0.9;

    speechSynthesis.speak(speech);

};


/* STOP AUDIO */

$("stopSpeech").onclick = () => {

    if ("speechSynthesis" in window) {

        speechSynthesis.cancel();

    }

    $("accessibilityStatus").textContent = "Audio stopped.";

};


/* VOICE INPUT */

const SpeechRecognition =

    window.SpeechRecognition ||

    window.webkitSpeechRecognition;


let recognition = null;


if (SpeechRecognition) {

    recognition = new SpeechRecognition();

    recognition.lang = "en-KE";

    recognition.continuous = false;

    recognition.interimResults = false;


    recognition.onresult = event => {

        const spokenText =

            event.results[0][0].transcript;


        const activeElement = document.activeElement;


        if (

            activeElement &&

            (

                activeElement.tagName === "INPUT" ||

                activeElement.tagName === "TEXTAREA"

            )

        ) {

            activeElement.value +=

                (activeElement.value ? " " : "") + spokenText;


            activeElement.dispatchEvent(

                new Event("input", { bubbles: true })

            );


            announce("Voice input recorded. Please review.");

        } else {

            announce("Select an input field first.");

        }

    };


    recognition.onerror = () => {

        announce("Voice input failed. Try again.");

    };


} else {

    $("voiceInput").disabled = true;

    $("voiceInput").title =
        "Your browser does not support speech recognition.";

}


$("voiceInput").onclick = () => {

    if (!recognition) {

        announce("Voice input is not supported.");

        return;

    }


    const activeElement = document.activeElement;


    if (

        !activeElement ||

        !(

            activeElement.tagName === "INPUT" ||

            activeElement.tagName === "TEXTAREA"

        )

    ) {

        announce("Select a text field before using voice input.");

        return;

    }


    try {

        recognition.start();

        $("accessibilityStatus").textContent =
            "Listening. Please speak.";

    } catch (error) {

        announce("Voice recognition is already running.");

    }

};


/* KEYBOARD ACCESSIBILITY */

document.addEventListener("keydown", event => {

    if (event.key === "Escape") {

        if ("speechSynthesis" in window) {

            speechSynthesis.cancel();

        }

        if (recognition) {

            recognition.stop();

        }

    }

});


/* INITIALIZE SYSTEM */
async function loadFacilities() {

    const response = await fetch("/api/facilities");
    const data = await response.json();

    if (!response.ok || !data.success) {
        notify(data.error || "Unable to load healthcare facilities.");
        return;
    }

    const facilitySelect = $("workerFacility");

    facilitySelect.innerHTML =
        '<option value="">Select healthcare facility</option>';

    data.facilities.forEach(facility => {

        const option = document.createElement("option");

        option.value = facility.facility_id;
        option.textContent = facility.facility_name;

        facilitySelect.appendChild(option);

    });
}
const workerRegistrationForm = $("workerRegistrationForm");

if (workerRegistrationForm) {

    workerRegistrationForm.addEventListener("submit", async event => {

        event.preventDefault();

        const message = $("workerRegistrationMessage");

        const workerData = {
            full_name: $("workerFullName").value.trim(),
            username: $("workerUsername").value.trim(),
            password: $("workerPassword").value,
            facility_id: $("workerFacility").value
        };

        try {

            const response = await fetch("/api/register-worker", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(workerData)
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                message.textContent = data.error || "Registration failed.";
                return;
            }

            message.textContent = data.message;

            workerRegistrationForm.reset();

            notify("Healthcare worker registered successfully.");

        } catch (error) {

            message.textContent = "Unable to connect to the server.";
            console.error(error);

        }

    });

}
populateHospitalSelect();

populateInbox();

renderHospitals();

