# 🏥 Multi-Agent NLP Clinical System
### Automated Doctor-Patient Conversation → Prescription Generator

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-green.svg)](https://github.com/langchain-ai/langgraph)
[![Groq](https://img.shields.io/badge/Groq-LLaMA--3.3--70B-orange.svg)](https://groq.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📌 Overview

A **production-grade agentic AI system** that records real doctor-patient conversations via microphone, processes them through a **6-agent LangGraph pipeline**, and automatically generates a professional clinical prescription — with zero manual input.

> **Doctor and patient speak naturally → AI understands everything → Prescription is generated**

Built at **NCAI (National Center of Artificial Intelligence), UET Peshawar** as part of applied research in agentic AI for healthcare automation.

---

## 🎯 Key Features

- 🎙️ **Offline Voice Recognition** — Vosk ASR (no internet required for transcription)
- 🤖 **6 Specialized AI Agents** — Orchestrated via LangGraph's stateful workflow engine
- 🧠 **ICD-10 Aligned Normalization** — "sugar" → Diabetes Mellitus, "high BP" → Hypertension
- 📋 **Completeness Scoring** — Auto-approves clinical forms scoring ≥ 85%
- 🔬 **Intelligent Test Ordering** — Groups diagnostics by urgency: STAT / Urgent / Routine
- 🖨️ **Prescription Image Generation** — Professional PNG output via Pillow
- 🔐 **Secure by Design** — API keys via `.env`, model files excluded from version control

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        app.py                               │
│                 Vosk Offline ASR Recorder                   │
│      Doctor speaks → Patient speaks → Multi-round session   │
└─────────────────────┬───────────────────────────────────────┘
                      │  sessions/session_DATE.json
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                      pipeline.py                            │
│              LangGraph Multi-Agent Pipeline                 │
│                                                             │
│  [3A] Entity Extraction Agent                               │
│       → Symptoms, diagnoses, vitals, medications            │
│                                                             │
│  [3B] Coreference Resolution Agent                          │
│       → Resolves "it", "the pain", "that medicine"          │
│                                                             │
│  [3C] Context Normalization Agent                           │
│       → ICD-10 aligned term standardization                 │
│                                                             │
│  [4 ] Form Mapping & Validation Agent                       │
│       → Structured clinical form + completeness score       │
│                                                             │
│  [4B] Test Decision Agent                                   │
│       → AI-ordered diagnostics with urgency tagging         │
│                                                             │
│  [5 ] Human-in-the-Loop Review Agent                        │
│       → Auto-approves ≥85% | Flags low-confidence           │
└─────────────────────┬───────────────────────────────────────┘
                      │  processed_sessions/processed_DATE.json
                      ▼
┌─────────────────────────────────────────────────────────────┐
│                  gen_prescription.py                        │
│              Professional Prescription PNG                  │
│      Diagnosis list · Recommended tests · Doctor signature  │
└─────────────────────┬───────────────────────────────────────┘
                      │  prescriptions/prescription_DATE.png
                      ▼
                 ✅ Done
```

---

## 🤖 Agent Pipeline

| Agent | Role | Output |
|-------|------|--------|
| **3A — Entity Extraction** | Extracts symptoms, diagnoses, vitals, medications | Structured entity dict |
| **3B — Coreference Resolution** | Resolves vague pronouns across conversation rounds | Clarified transcript |
| **3C — Context Normalization** | Standardizes informal terms to ICD-10 aligned terminology | Normalized clinical terms |
| **4 — Form Mapping** | Builds structured clinical intake form with completeness score | Clinical form JSON |
| **4B — Test Decision** | Orders diagnostic tests grouped by urgency (STAT/Urgent/Routine) | Test decision JSON |
| **5 — Human Review** | Validates outputs; auto-approves ≥85% completeness | Final EHR-ready JSON |

---

## 📦 Tech Stack

| Technology | Purpose |
|------------|---------|
| **LangGraph** | Multi-agent orchestration & stateful workflow |
| **Groq (LLaMA-3.3-70B)** | LLM backbone for all 6 agents |
| **Vosk** | Offline speech-to-text (medical ASR) |
| **SoundDevice** | Real-time microphone audio capture |
| **Pillow** | Prescription image generation |
| **Python-dotenv** | Secure API key management |

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/Engrziaullah/MultiAgent-Clinical-NLP.git
cd MultiAgent-Clinical-NLP
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Set Up Environment Variables
```bash
cp .env.example .env
# Open .env and paste your Groq API key
# Get a free key at: https://console.groq.com/keys
```

### 4. Download Vosk Speech Model
- Visit: [https://alphacephei.com/vosk/models](https://alphacephei.com/vosk/models)
- Download: `vosk-model-en-us-0.22`
- Extract and rename the folder to `model/`
- Place it inside the project root

### 5. Run the System
```bash
python app.py
```

---

## 📋 Output Format

**EHR-Ready JSON** (`processed_sessions/`):
```json
{
  "session_id": "2026-04-28_10-00-00",
  "total_rounds": 3,
  "clinical_form": {
    "patient_info": { "name": "Ahmed Khan", "age": "45" },
    "diagnoses": ["Hypertension", "Chest Pain"],
    "follow_up": "2 weeks"
  },
  "test_decision": {
    "test_groups": {
      "cardiac":    [{ "test": "ECG",        "urgency": "STAT" }],
      "laboratory": [{ "test": "CBC",         "urgency": "routine" }],
      "imaging":    [{ "test": "Chest X-Ray", "urgency": "urgent" }]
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

## 📁 Project Structure

```
MultiAgent-Clinical-NLP/
├── app.py                  ← Main entry point (voice recorder)
├── pipeline.py             ← LangGraph 6-agent pipeline
├── gen_prescription.py     ← Prescription image generator
├── PROJECT.md              ← Detailed project documentation
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .gitignore              ← Git ignore rules
├── Carlito-Regular.ttf     ← Font file (required)
├── Carlito-Bold.ttf        ← Font file (required)
├── model/                  ← Vosk ASR model (download separately)
├── sessions/               ← Raw recorded Q&A JSONs (auto-created)
├── processed_sessions/     ← Structured clinical JSONs (auto-created)
└── prescriptions/          ← Output prescription PNGs (auto-created)
```

---

## ⚠️ Important Notes

- **Groq API Key** — Never commit your `.env` file. It is already in `.gitignore`
- **Vosk Model** — The `model/` folder is excluded from the repo. Download separately
- **Font Files** — `Carlito-Regular.ttf` and `Carlito-Bold.ttf` must stay in the project root
- **Python Version** — Requires Python 3.8 or higher
- **Microphone** — Ensure your microphone is connected before running `app.py`

---

## 👤 Author

**Ziaullah**
AI/ML Engineer Intern @ NCAI, UET Peshawar
President, IEEE Student Branch — University of Malakand

[![GitHub](https://img.shields.io/badge/GitHub-Engrziaullah-black)](https://github.com/Engrziaullah)

---

## 📄 License

This project is licensed under the MIT License.

---

*Built with: LangGraph · Groq LLaMA-3.3-70B · Vosk ASR · Pillow · Python*
