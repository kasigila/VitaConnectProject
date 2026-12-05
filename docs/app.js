// VitaConnect demo, the browser version.
//
// This file has two halves. The first half is the triage logic, ported
// line by line from assessment.py and clinics.py so the demo and the
// Python system can never quietly disagree. The second half is just
// page wiring: reading the form, showing the result, listing clinics.
//
// If the Python rules ever change, change them there first, then copy
// the change over. The Python version is the source of truth.

// ==== triage logic start (mirror of assessment.py and clinics.py) ====

// If any of these show up, the system does no more thinking. Straight
// to emergency, no scoring, no debate. Same list as the Python code.
var RED_FLAG_SYMPTOMS = [
  "chest pain",
  "difficulty breathing",
  "shortness of breath",
  "high fever",
  "confusion",
  "severe bleeding",
  "unconscious",
  "seizure",
  "severe allergic reaction",
  "signs of stroke"
];

// The levels, in order, so a result can be moved up a step when the
// vitals or the person's age group make me more cautious.
var TRIAGE_LEVELS = ["self-care", "routine", "urgent", "emergency"];

// What I tell the person at each level. These lean careful on purpose:
// when I am unsure I would rather point someone towards care.
var NEXT_STEPS = {
  "emergency": [
    "Call emergency services or go to the nearest emergency department now.",
    "Do not drive yourself if you can avoid it, ask someone to take you or call an ambulance.",
    "If someone is with you, tell them what you are feeling so they can help."
  ],
  "urgent": [
    "See a clinician today, at an urgent care clinic or your regular doctor if they can fit you in.",
    "If things get worse while you wait, treat it as an emergency.",
    "A telemedicine call can be a good first step if you cannot get there in person."
  ],
  "routine": [
    "Book a regular appointment with a clinician in the next few days.",
    "Keep note of when symptoms change, that history helps at the appointment.",
    "If new symptoms appear or these get worse, move up to urgent care."
  ],
  "self-care": [
    "Rest, drink fluids, and keep an eye on how you feel over the next day or two.",
    "Over the counter remedies from a pharmacist can help with mild symptoms, ask the pharmacist what suits you.",
    "If it is not improving after a few days, or it gets worse, book an appointment instead."
  ]
};

function cleanSymptoms(symptoms) {
  // People type symptoms in all kinds of ways, so lower case
  // everything and trim spaces before comparing anything.
  var cleaned = [];
  (symptoms || []).forEach(function (s) {
    var value = String(s).trim().toLowerCase();
    if (value) cleaned.push(value);
  });
  return cleaned;
}

function moveUp(level, steps) {
  // Small helper so the escalation code reads like the sentence in my
  // head: take the level and move it up one step.
  steps = steps === undefined ? 1 : steps;
  var index = TRIAGE_LEVELS.indexOf(level);
  index = Math.min(index + steps, TRIAGE_LEVELS.length - 1);
  return TRIAGE_LEVELS[index];
}

function formatNumber(n) {
  // Python prints a whole number like 87 without a decimal point and
  // 98.5 with one. JavaScript does the same with a plain String(), so
  // this is really just here to keep the alert wording in one place.
  return String(n);
}

function checkVitals(vitals) {
  // This reuses the same thresholds as diagnose() in device.py. I did
  // not invent new numbers for the web version, keeping one set of
  // thresholds in the whole project is easier to explain and check.
  // Returns the alerts and how many levels to escalate by.
  var alerts = [];
  var escalateBy = 0;

  if (!vitals) return { alerts: alerts, escalateBy: escalateBy };

  var oxygen = vitals.blood_oxygen;
  if (oxygen !== null && oxygen !== undefined && oxygen < 90) {
    alerts.push("Blood oxygen is " + formatNumber(oxygen) + "%, which is below the 90% threshold used in this prototype.");
    escalateBy = Math.max(escalateBy, 3); // low oxygen is serious, straight to the top
  }

  var temp = vitals.temperature_c;
  if (temp !== null && temp !== undefined && temp >= 39) {
    alerts.push("Temperature is " + formatNumber(temp) + " C, which counts as a high fever here.");
    escalateBy = Math.max(escalateBy, 3);
  } else if (temp !== null && temp !== undefined && temp >= 38) {
    alerts.push("Temperature is " + formatNumber(temp) + " C, a fever, so I am being more careful.");
    escalateBy = Math.max(escalateBy, 1);
  }

  var systolic = vitals.systolic_bp;
  var diastolic = vitals.diastolic_bp;
  if (systolic !== null && systolic !== undefined && diastolic !== null && diastolic !== undefined) {
    if (systolic > 140 || diastolic > 90) {
      alerts.push("Blood pressure is " + formatNumber(systolic) + "/" + formatNumber(diastolic) + ", above the 140/90 threshold used here.");
      escalateBy = Math.max(escalateBy, 1);
    } else if (systolic < 90 || diastolic < 60) {
      alerts.push("Blood pressure is " + formatNumber(systolic) + "/" + formatNumber(diastolic) + ", below the 90/60 threshold used here.");
      escalateBy = Math.max(escalateBy, 1);
    }
  }

  var glucose = vitals.blood_glucose;
  if (glucose !== null && glucose !== undefined && glucose > 140) {
    alerts.push("Blood glucose is " + formatNumber(glucose) + " mg/dL, above the 140 threshold used here.");
    escalateBy = Math.max(escalateBy, 1);
  }

  return { alerts: alerts, escalateBy: escalateBy };
}

function assess(symptoms, severity, durationDays, ageGroup, vitals) {
  // Work out a triage level from symptoms, and vitals if we have them.
  // Same inputs, same order of decisions, same wording as assess() in
  // assessment.py.
  symptoms = cleanSymptoms(symptoms || []);
  severity = String(severity || "mild").trim().toLowerCase();
  if (["mild", "moderate", "severe"].indexOf(severity) === -1) severity = "mild";
  durationDays = parseInt(durationDays, 10);
  if (isNaN(durationDays)) durationDays = 0;
  ageGroup = String(ageGroup || "adult").trim().toLowerCase();

  var reasons = [];
  var disclaimer = "Prototype only. This is not medical advice and it does not replace a clinician.";

  // No symptoms at all is not a self-care answer. I do not know enough
  // to reassure anyone, so the safe answer is a routine appointment.
  if (symptoms.length === 0) {
    return {
      triage_level: "routine",
      explanation: "No symptoms were provided, so there is not enough information to suggest self-care. A routine conversation with a clinician is the safer step.",
      reasons: ["No symptoms provided"],
      red_flags_found: [],
      vitals_alerts: [],
      next_steps: NEXT_STEPS["routine"],
      disclaimer: disclaimer
    };
  }

  // Red flags first, always. If one is in the list we are done here,
  // and the vitals do not get a say, same as the Python early return.
  var redFlagsFound = symptoms.filter(function (s) {
    return RED_FLAG_SYMPTOMS.indexOf(s) !== -1;
  });
  if (redFlagsFound.length > 0) {
    reasons.push("Red flag symptom reported: " + redFlagsFound.join(", ") + ".");
    return {
      triage_level: "emergency",
      explanation: "You reported a red flag symptom (" + redFlagsFound.join(", ") + "). In triage, that kind of symptom is treated as an emergency until a professional has checked it in person.",
      reasons: reasons,
      red_flags_found: redFlagsFound,
      vitals_alerts: [],
      next_steps: NEXT_STEPS["emergency"],
      disclaimer: disclaimer
    };
  }

  // No red flags, so now build the level up from the basics. I think
  // of it as starting calm and adding worry where it is earned.
  var level;
  if (severity === "severe") {
    level = "urgent";
    reasons.push("Overall severity was reported as severe.");
  } else if (severity === "moderate") {
    level = "routine";
    reasons.push("Overall severity was reported as moderate.");
  } else {
    level = "self-care";
    reasons.push("Overall severity was reported as mild.");
  }

  // Things that drag on deserve a look even when each day feels mild.
  if (durationDays >= 7) {
    level = moveUp(level);
    reasons.push("Symptoms have lasted " + durationDays + " days, which is long enough to get checked.");
  } else if (durationDays >= 3 && level === "self-care") {
    level = moveUp(level);
    reasons.push("Symptoms have lasted " + durationDays + " days without clearing up.");
  }

  // A long list of symptoms at once is worth more attention too.
  if (symptoms.length >= 4 && severity !== "mild") {
    level = moveUp(level);
    reasons.push("Several symptoms were reported together.");
  }

  // I am more careful with young children and older adults, the same
  // symptoms can mean more in those groups.
  if ((ageGroup === "child" || ageGroup === "senior") &&
      (severity === "moderate" || severity === "severe")) {
    level = moveUp(level);
    reasons.push("Age group is " + ageGroup + ", so I am escalating one level to be safe.");
  }

  // Last step, the vitals get a say. A reading from a device can push
  // the level up even when the symptoms sounded mild.
  var vitalsResult = checkVitals(vitals);
  var vitalsAlerts = vitalsResult.alerts;
  if (vitalsAlerts.length > 0) {
    reasons = reasons.concat(vitalsAlerts);
    if (vitalsResult.escalateBy) {
      level = moveUp(level, vitalsResult.escalateBy);
    }
  }

  var explanation = "Based on what was reported, this lands at " + level + ". Main reasons: " + reasons.join(" ");

  return {
    triage_level: level,
    explanation: explanation,
    reasons: reasons,
    red_flags_found: [],
    vitals_alerts: vitalsAlerts,
    next_steps: NEXT_STEPS[level],
    disclaimer: disclaimer
  };
}

// The clinic directory. Every clinic below is SAMPLE DATA, names and
// areas made up as placeholders, phone numbers in placeholder style on
// purpose. Copied from clinics.py, do not "fix" the phone numbers.
var SAMPLE_CLINICS = [
  { name: "Sample Clinic - Downtown", area: "Downtown", type: "General practice", phone: "000-000-0001 (sample)", telemedicine: true },
  { name: "Sample Urgent Care - Downtown", area: "Downtown", type: "Urgent care", phone: "000-000-0002 (sample)", telemedicine: false },
  { name: "Sample Clinic - North End", area: "North End", type: "General practice", phone: "000-000-0003 (sample)", telemedicine: true },
  { name: "Sample Family Health - East Side", area: "East Side", type: "Family health", phone: "000-000-0004 (sample)", telemedicine: true },
  { name: "Sample Clinic - West Side", area: "West Side", type: "General practice", phone: "000-000-0005 (sample)", telemedicine: false },
  { name: "Sample Telehealth Service - Online", area: "Online", type: "Telemedicine only", phone: "000-000-0006 (sample)", telemedicine: true }
];

function findClinics(area, telemedicine) {
  // Same behaviour as find_clinics() in clinics.py: area matches case
  // insensitively, telemedicine true means only telemedicine clinics,
  // false means only in-person ones, and unset means either.
  var results = SAMPLE_CLINICS.slice();
  if (area) {
    var wanted = String(area).trim().toLowerCase();
    results = results.filter(function (c) { return c.area.toLowerCase() === wanted; });
  }
  if (telemedicine !== null && telemedicine !== undefined) {
    results = results.filter(function (c) { return c.telemedicine === Boolean(telemedicine); });
  }
  return results;
}

function simulateDeviceReading() {
  // The same ranges read_sensors() in device.py uses, so a simulated
  // reading here looks like one the real prototype would produce.
  // The device does not measure temperature, so that field is left
  // alone here too.
  function round1(n) { return Math.round(n * 10) / 10; }
  return {
    blood_oxygen: round1(85 + Math.random() * (100 - 85)),
    blood_glucose: round1(70 + Math.random() * (200 - 70)),
    systolic_bp: Math.floor(Math.random() * (160 - 90 + 1)) + 90,
    diastolic_bp: Math.floor(Math.random() * (100 - 60 + 1)) + 60
  };
}

// So the little Node test script can pull this logic out and check it
// against the Python version. In the browser this does nothing.
if (typeof module !== "undefined" && module.exports) {
  module.exports = {
    RED_FLAG_SYMPTOMS: RED_FLAG_SYMPTOMS,
    TRIAGE_LEVELS: TRIAGE_LEVELS,
    NEXT_STEPS: NEXT_STEPS,
    SAMPLE_CLINICS: SAMPLE_CLINICS,
    checkVitals: checkVitals,
    assess: assess,
    findClinics: findClinics,
    simulateDeviceReading: simulateDeviceReading
  };
}

// ==== triage logic end ====

// ==== page wiring (browser only) ====

if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", function () {

    // The everyday symptoms the demo and tests use, plus the red flags
    // underneath with their marker. Values are the exact strings the
    // Python code compares against.
    var COMMON_SYMPTOMS = [
      "runny nose",
      "mild sore throat",
      "cough",
      "tiredness",
      "headache",
      "fever",
      "vomiting",
      "stomach pain",
      "dizziness"
    ];

    var symptomList = document.getElementById("symptom-list");

    function addSymptomCheckbox(value, isRedFlag) {
      var label = document.createElement("label");
      label.className = "symptom" + (isRedFlag ? " symptom-redflag" : "");
      var box = document.createElement("input");
      box.type = "checkbox";
      box.name = "symptoms";
      box.value = value;
      label.appendChild(box);
      var text = document.createElement("span");
      text.textContent = value.charAt(0).toUpperCase() + value.slice(1);
      if (isRedFlag) {
        var tag = document.createElement("span");
        tag.className = "redflag-tag";
        tag.textContent = "red flag";
        text.appendChild(tag);
      }
      label.appendChild(text);
      symptomList.appendChild(label);
    }

    COMMON_SYMPTOMS.forEach(function (s) { addSymptomCheckbox(s, false); });
    RED_FLAG_SYMPTOMS.forEach(function (s) { addSymptomCheckbox(s, true); });

    function readNumber(id) {
      // A blank field means "no reading", which is different from a
      // reading of zero, so blank comes back as null here.
      var raw = document.getElementById(id).value;
      if (raw === "" || raw === null) return null;
      var n = parseFloat(raw);
      return isNaN(n) ? null : n;
    }

    document.getElementById("simulate-btn").addEventListener("click", function () {
      var reading = simulateDeviceReading();
      document.getElementById("vital-oxygen").value = reading.blood_oxygen;
      document.getElementById("vital-glucose").value = reading.blood_glucose;
      document.getElementById("vital-systolic").value = reading.systolic_bp;
      document.getElementById("vital-diastolic").value = reading.diastolic_bp;
    });

    document.getElementById("assess-form").addEventListener("submit", function (event) {
      event.preventDefault();

      var ticked = document.querySelectorAll('input[name="symptoms"]:checked');
      var symptoms = [];
      ticked.forEach(function (box) { symptoms.push(box.value); });

      // Only send vitals the visitor actually filled in, and only if
      // at least one field has a reading. The Python side treats an
      // empty reading the same way: no vitals, no alerts.
      var vitals = {
        blood_oxygen: readNumber("vital-oxygen"),
        temperature_c: readNumber("vital-temperature"),
        systolic_bp: readNumber("vital-systolic"),
        diastolic_bp: readNumber("vital-diastolic"),
        blood_glucose: readNumber("vital-glucose")
      };
      var hasVitals = Object.keys(vitals).some(function (k) { return vitals[k] !== null; });

      var result = assess(
        symptoms,
        document.getElementById("severity").value,
        document.getElementById("duration").value,
        document.getElementById("age-group").value,
        hasVitals ? vitals : null
      );

      var box = document.getElementById("result");
      box.hidden = false;
      box.className = "result result-" + result.triage_level;

      document.getElementById("result-level").textContent = result.triage_level;
      document.getElementById("result-explanation").textContent = result.explanation;

      var reasonsList = document.getElementById("result-reasons");
      reasonsList.innerHTML = "";
      result.reasons.forEach(function (r) {
        var li = document.createElement("li");
        li.textContent = r;
        reasonsList.appendChild(li);
      });

      var alertsWrap = document.getElementById("result-alerts-wrap");
      var alertsList = document.getElementById("result-alerts");
      alertsList.innerHTML = "";
      if (result.vitals_alerts.length > 0) {
        alertsWrap.hidden = false;
        result.vitals_alerts.forEach(function (a) {
          var li = document.createElement("li");
          li.textContent = a;
          alertsList.appendChild(li);
        });
      } else {
        alertsWrap.hidden = true;
      }

      var stepsList = document.getElementById("result-steps");
      stepsList.innerHTML = "";
      result.next_steps.forEach(function (s) {
        var li = document.createElement("li");
        li.textContent = s;
        stepsList.appendChild(li);
      });

      document.getElementById("result-disclaimer").textContent = result.disclaimer;
      box.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });

    // Clinic cards. Rebuilt whenever a filter changes, starting from
    // the same findClinics behaviour as the Python version.
    var clinicList = document.getElementById("clinic-list");
    var clinicEmpty = document.getElementById("clinic-empty");

    function renderClinics() {
      var area = document.getElementById("clinic-area").value;
      var teleRaw = document.getElementById("clinic-telemedicine").value;
      var telemedicine = teleRaw === "" ? null : teleRaw === "true";

      var clinics = findClinics(area || null, telemedicine);
      clinicList.innerHTML = "";
      clinicEmpty.hidden = clinics.length > 0;

      clinics.forEach(function (clinic) {
        var card = document.createElement("article");
        card.className = "clinic-card";

        var tag = document.createElement("span");
        tag.className = "sample-tag";
        tag.textContent = "Sample data";
        card.appendChild(tag);

        var name = document.createElement("h3");
        name.textContent = clinic.name;
        card.appendChild(name);

        var meta = document.createElement("p");
        meta.textContent = clinic.type + " - " + clinic.area;
        card.appendChild(meta);

        var phone = document.createElement("p");
        phone.textContent = "Phone: " + clinic.phone;
        card.appendChild(phone);

        var tele = document.createElement("p");
        tele.className = clinic.telemedicine ? "tele-yes" : "tele-no";
        tele.textContent = clinic.telemedicine ? "Telemedicine available" : "In person only";
        card.appendChild(tele);

        clinicList.appendChild(card);
      });
    }

    document.getElementById("clinic-area").addEventListener("change", renderClinics);
    document.getElementById("clinic-telemedicine").addEventListener("change", renderClinics);
    renderClinics();
  });
}
