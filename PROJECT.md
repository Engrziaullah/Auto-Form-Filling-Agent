# 🏥 Multi-Agent NLP Clinical System
### Automated Doctor-Patient Conversation → Prescription Generator

---

## 📌 Project Overview

This system records a real doctor-patient conversation using a microphone, processes it through an AI pipeline, and automatically generates a professional doctor prescription image — with no manual input required.

**Core idea:**
> Doctor and patient speak naturally → AI understands everything → Prescription is printed

---

## 🗂️ Project Structure

```
DAgent/
├── app.py                  ← Main entry point (voice recorder)
├── pipeline.py             ← LangGraph AI pipeline (6 agents)
├── gen_prescription.py     ← Prescription image generator
├── Carlito-Regular.ttf     ← Font file (required)
├── Carlito-Bold.ttf        ← Font file (required)
├── model/                  ← Vosk speech-to-text model folder
├── sessions/               ← Raw recorded Q&A JSONs (auto-created)
├── processed_sessions/     ← Structured clinical JSONs (auto-created)
└── prescriptions/          ← Output prescription PNGs (auto-created)
```

---

## ⚙️ How To Run

### 1. Install Dependencies
```bash
pip install vosk sounddevice groq langgraph pillow
```

### 2. Download Vosk Model
- Go to: https://alphacephei.com/vosk/models
- Download: `vosk-model-en-us-0.22` (or any English model)
- Extract it and rename the folder to `model/`
- Place it inside `DAgent/`

### 3. Set Your Groq API Key
- Open `pipeline.py`
- Find line: `GROQ_API_KEY = "..."`
- Replace with your key from: https://console.groq.com/keys

### 4. Run the System
```powershell
python app.py
```

---

## 🔄 Complete Workflow

```
┌─────────────────────────────────────────────────────────────┐
│                     STEP 1 — app.py                         │
│                   Voice Recorder (Vosk)                     │
│                                                             │
│  Doctor speaks  → Press Enter to start/stop                 │
│  Patient speaks → Press Enter to start/stop                 │
│  Repeat as many rounds as needed                            │
│  Type 'q' or press Ctrl+D to END session                    │
└─────────────────────┬───────────────────────────────────────┘
                      │ saves sessions/session_DATE.json
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                     STEP 2 — pipeline.py                    │
│              LangGraph Multi-Agent Pipeline                 │
│                                                             │
│  [3A] Entity Extraction Agent                               │
│       → Finds symptoms, diagnoses, vitals, medications      │
│                                                             │
│  [3B] Coreference Resolution Agent                          │
│       → Resolves "it", "the pain", "that medicine"         │
│         across all rounds                                   │
│                                                             │
│  [3C] Context Normalization Agent                           │
│       → "high BP" → Hypertension                            │
│       → "sugar"   → Diabetes Mellitus                       │
│       → "ECG"     → Electrocardiogram                       │
│                                                             │
│  [4 ] Form Mapping & Validation Agent                       │
│       → Builds structured clinical intake form              │
│       → Scores completeness (0–100%)                        │
│                                                             │
│  [4B] Test Decision Agent (AI-driven)                       │
│       → Analyzes FULL session                               │
│       → Decides which tests to order                        │
│       → Groups: Cardiac / Laboratory / Imaging              │
│       → Tags urgency: STAT / Urgent / Routine               │
│       → Detects red flags                                   │
│                                                             │
│  [5 ] Human-in-the-Loop Review Agent                        │
│       → Auto-approves if score ≥ 60%                        │
│       → Flags low-confidence results                        │
│       → Builds final EHR-ready JSON                         │
└─────────────────────┬───────────────────────────────────────┘
                      │ saves processed_sessions/processed_DATE.json
                      ▼
┌─────────────────────────────────────────────────────────────┐
│               STEP 3 — gen_prescription.py                  │
│            Oliver Wilson M.D. Prescription PNG              │
│                                                             │
│  • Header: Doctor name, specialty, clinic                   │
│  • Patient: Name, Age, Date, Address                        │
│  • Rx symbol                                                │
│  • Diagnosis list                                           │
│  • Tests & Studies Recommended                              │
│  • Drugs: (blank — doctor writes manually)                  │
│  • Footer: Contact + Signature                              │
│  • Watermark: Faded teal medical cross                      │
└─────────────────────┬───────────────────────────────────────┘
                      │ saves prescriptions/prescription_DATE.png
                      ▼
                 ✅ DONE — Open the PNG
```

---

## 🎙️ How a Session Works (Step by Step)

```
python app.py

══════════════════════════════════════════════════════════
  CLINICAL CONVERSATION RECORDER — Multi-Round
══════════════════════════════════════════════════════════

>> Doctor   [Round 1]: Press Enter to speak...
   Listening... Press Enter to STOP.
   Doctor : What is your name?

>> Patient  [Round 1]: Press Enter to speak...
   Listening... Press Enter to STOP.
   Patient: My name is Ahmed.

   [Round 1 saved → sessions/session_DATE.json]
   Running live AI summary...

  ┌─ LIVE AI SUMMARY ─────────────────────────────
  │  Key Info : Patient name is Ahmed
  └───────────────────────────────────────────────

>> Doctor   [Round 2]: Press Enter to speak...
   Doctor : What is your main problem?

>> Patient  [Round 2]: Press Enter to speak...
   Patient: I have chest pain for 3 days.

>> Doctor   [Round 3]: Press Enter to speak... q   ← type q to end

══════════════════════════════════════════════════
  SESSION COMPLETE — Running Full LangGraph Pipeline...
  [3A] Entity Extraction...
  [3B] Coreference Resolution...
  [3C] Context Normalization...
  [4 ] Form Mapping & Validation...
  [4B] Test Decision Agent...
  [5 ] Human-in-the-Loop Review...
  [✓] Clinical JSON  → processed_sessions/...
  [✓] Prescription   → prescriptions/...
══════════════════════════════════════════════════
```

---

## 📋 Session JSON Format

**Input** (`sessions/session_DATE.json`):
```json
{
  "session": "2026-04-28_10-00-00",
  "pairs": [
    {
      "question": {"person": "Doctor",  "text": "What is your name?",      "time": "..."},
      "answer":   {"person": "Patient", "text": "My name is Ahmed Khan.",   "time": "..."}
    },
    {
      "question": {"person": "Doctor",  "text": "What is your problem?",    "time": "..."},
      "answer":   {"person": "Patient", "text": "I have chest pain.",       "time": "..."}
    }
  ]
}
```

**Output** (`processed_sessions/processed_DATE.json`):
```json
{
  "session_id": "2026-04-28_10-00-00",
  "total_rounds": 2,
  "clinical_form": {
    "patient_info": {"name": "Ahmed Khan", "age": "45"},
    "diagnoses": ["Hypertension", "Chest Pain"],
    "doctor_notes": "Monitor BP daily.",
    "follow_up": "2 weeks"
  },
  "test_decision": {
    "test_groups": {
      "cardiac":     [{"test": "ECG",         "urgency": "STAT",    "reason": "..."}],
      "laboratory":  [{"test": "CBC",          "urgency": "routine", "reason": "..."}],
      "imaging":     [{"test": "Chest X-Ray",  "urgency": "urgent",  "reason": "..."}]
    }
  },
  "review": {
    "action": "auto_approved",
    "completeness": 85,
    "confidence": "high"
  }
}
```

---

## 🤖 AI Agents Explained

| Agent | Role | Input | Output |
|-------|------|-------|--------|
| **3A Entity Extraction** | Finds all medical facts | Full transcript | Symptoms, diagnoses, vitals, meds |
| **3B Coreference** | Resolves vague words | Transcript + entities | Clarified transcript |
| **3C Normalization** | Standardizes terms | Clarified transcript | ICD-10 aligned terms |
| **4 Form Mapping** | Builds clinical form | All agent outputs | Structured intake form |
| **4B Test Decision** | Orders tests by AI | Clinical form | Grouped tests with urgency |
| **5 Human Review** | Validates & approves | All outputs | Final EHR JSON |

---

## 🖨️ Prescription Output Format

```
┌──────────────────────────────────────────────────────┐
│  [+]              Oliver Wilson, M.D.                │
│                   Urologist                          │
│                   Borcelle Medical                   │
│                   123 Anywhere St. Any City          │
├──────────────────────────────────────────────────────┤
│  Patient's Name: Ahmed Khan    Date: 28/04/2026      │
│  Address: _______________      Age:  45              │
│                                                      │
│  Rx                                                  │
│                                                      │
│  Diagnosis:                                          │
│  • Hypertension                                      │
│  • Chest Pain (evaluation pending)                   │
│                                                      │
│  Tests & Studies Recommended:                        │
│  • ECG — Chest pain evaluation                       │
│  • Troponin I — Rule out cardiac event               │
│  • Chest X-Ray — Rule out pulmonary cause            │
│  • CBC — General health panel                        │
│  • Lipid Profile — Cardiovascular risk               │
│                                                      │
│  Drugs:                                              │
│                                                      │
│                                                      │
│                                                      │
├──────────────────────────────────────────────────────┤
│  Contact Number:               _____________________ │
│  +123-456-7890                      Signature        │
└──────────────────────────────────────────────────────┘
```

---

## 📦 Dependencies

| Package | Purpose |
|---------|---------|
| `vosk` | Offline speech-to-text (Medical ASR) |
| `sounddevice` | Microphone audio capture |
| `groq` | LLM API (llama-3.3-70b-versatile) |
| `langgraph` | Multi-agent orchestration framework |
| `pillow` | Prescription image generation |

---

## ⚠️ Important Notes

- **Groq API Key** — Get a free key at https://console.groq.com/keys
  Keep it private — never share it publicly
- **Vosk Model** — Must be placed as `model/` folder inside `DAgent/`
- **Font Files** — `Carlito-Regular.ttf` and `Carlito-Bold.ttf` must be in `DAgent/`
- **Python Version** — Requires Python 3.8 or higher
- **Microphone** — Ensure your microphone is connected and working before running

---

## 🚀 Quick Start Checklist

- [ ] `pip install vosk sounddevice groq langgraph pillow`
- [ ] Vosk model downloaded and placed as `model/` in DAgent
- [ ] Groq API key added to `pipeline.py`
- [ ] `Carlito-Regular.ttf` and `Carlito-Bold.ttf` in DAgent folder
- [ ] Run: `python app.py`
- [ ] Speak conversation rounds
- [ ] Type `q` to end and generate prescription
- [ ] Check `prescriptions/` folder for output PNG

---

*Built with: Vosk ASR · LangGraph · Groq LLM · Pillow · Python*
