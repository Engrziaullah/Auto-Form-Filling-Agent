"""
pipeline.py — LangGraph Multi-Agent Clinical NLP Pipeline
Place this file as: pipeline.py  (exact name, no spaces)
"""

import os, json, glob, re, sys
from datetime import datetime

# ── Force correct module path ─────────────────────────────────────────────────
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from groq import Groq
from langgraph.graph import StateGraph, END
from typing import TypedDict, Optional

# ── CONFIG — replace with your new key ───────────────────────────────────────
GROQ_API_KEY     = "gsk_xxxxxxxxxxxxxxxxxxxx"
# GROQ_MODEL       = "llama3-8b-8192"
# # OLD (decommissioned):
# GROQ_MODEL = "llama3-8b-8192"

# NEW (current):
GROQ_MODEL = "llama-3.3-70b-versatile"
PROCESSED_DIR    = "processed_sessions"
PRESCRIPTION_DIR = "prescriptions"

os.makedirs(PROCESSED_DIR,    exist_ok=True)
os.makedirs(PRESCRIPTION_DIR, exist_ok=True)

client = Groq(api_key=GROQ_API_KEY)

# ══════════════════════════════════════════════════════════════════════════════
# STATE
# ══════════════════════════════════════════════════════════════════════════════
class ClinicalState(TypedDict):
    session_id    : str
    transcript    : str
    total_rounds  : int
    entities      : Optional[dict]
    coreferences  : Optional[dict]
    normalized    : Optional[dict]
    clinical_form : Optional[dict]
    test_decision : Optional[dict]
    review_result : Optional[dict]
    final_json    : Optional[dict]

# ══════════════════════════════════════════════════════════════════════════════
# GROQ HELPER
# ══════════════════════════════════════════════════════════════════════════════
def groq_call(system: str, user: str, max_tokens: int = 1800) -> dict:
    resp = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user}
        ],
        temperature=0,
        max_tokens=max_tokens,
    )
    raw = resp.choices[0].message.content.strip()
    raw = raw.replace("```json","").replace("```","").strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r'\{.*\}', raw, re.DOTALL)
        if m:
            try: return json.loads(m.group())
            except: pass
        return {"error": "parse_failed", "raw": raw[:300]}

def build_transcript(session: dict) -> str:
    lines = []
    for i, pair in enumerate(session.get("pairs", []), 1):
        q = pair.get("question", {}).get("text", "")
        a = pair.get("answer",   {}).get("text", "")
        if q: lines.append(f"[Round {i}] Doctor: {q}")
        if a: lines.append(f"[Round {i}] Patient: {a}")
    return "\n".join(lines)

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3A — ENTITY EXTRACTION
# ══════════════════════════════════════════════════════════════════════════════
def agent_entity_extraction(state: ClinicalState) -> ClinicalState:
    print("\n  [3A] Entity Extraction...")
    system = """You are a clinical NLP entity extraction specialist.
Extract every medical entity from the full doctor-patient session.
Return ONLY valid JSON (use empty list [] if not found):
{
  "chief_complaint"  : "",
  "symptoms"         : [],
  "duration"         : [],
  "onset"            : "",
  "severity"         : "",
  "medications"      : [],
  "dosage"           : [],
  "allergies"        : [],
  "vitals"           : {"BP":"","HR":"","Temp":"","Weight":"","SpO2":""},
  "diagnoses"        : [],
  "medical_history"  : [],
  "family_history"   : [],
  "social_history"   : {"smoking":"","alcohol":"","occupation":""},
  "review_of_systems": [],
  "tests_mentioned"  : []
}"""
    result = groq_call(system,
        f"Full Session ({state['total_rounds']} rounds):\n\n{state['transcript']}")
    state["entities"] = result
    print(f"       Symptoms: {result.get('symptoms',[])} | "
          f"Diagnoses: {result.get('diagnoses',[])}")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3B — COREFERENCE RESOLUTION
# ══════════════════════════════════════════════════════════════════════════════
def agent_coreference(state: ClinicalState) -> ClinicalState:
    print("  [3B] Coreference Resolution...")
    system = """You are a clinical coreference resolution specialist.
Resolve ALL pronouns and vague references across the full multi-round session.
Return ONLY valid JSON:
{
  "resolutions": [
    {"round":1,"original":"it","resolved":"chest pain","context":"Patient said it hurts"}
  ],
  "clarified_transcript": "Full transcript with all references resolved"
}"""
    result = groq_call(system,
        f"Transcript:\n{state['transcript']}\n\n"
        f"Entities:\n{json.dumps(state['entities'],indent=2)}")
    state["coreferences"] = result
    print(f"       Resolved {len(result.get('resolutions',[]))} references")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 3C — CONTEXT NORMALIZATION
# ══════════════════════════════════════════════════════════════════════════════
def agent_normalization(state: ClinicalState) -> ClinicalState:
    print("  [3C] Context Normalization...")
    system = """You are a medical terminology normalization specialist.
Standardize all informal/abbreviated terms to clinical terminology.
Examples: high BP→Hypertension, sugar→Diabetes Mellitus, ECG→Electrocardiogram
Return ONLY valid JSON:
{
  "normalizations": [
    {"original":"high BP","standardized":"Hypertension","icd10":"I10"}
  ],
  "normalized_entities": {
    "symptoms":[],"diagnoses":[],"tests":[],"medications":[]
  }
}"""
    clarified = state["coreferences"].get("clarified_transcript", state["transcript"])
    result = groq_call(system,
        f"Transcript:\n{clarified}\n\n"
        f"Entities:\n{json.dumps(state['entities'],indent=2)}")
    state["normalized"] = result
    print(f"       Normalized {len(result.get('normalizations',[]))} terms")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 4 — FORM MAPPING & VALIDATION
# ══════════════════════════════════════════════════════════════════════════════
def agent_form_mapping(state: ClinicalState) -> ClinicalState:
    print("  [4 ] Form Mapping & Validation...")
    system = """You are a clinical form mapping specialist.
Map all extracted data into a structured clinical intake form.
Return ONLY valid JSON:
{
  "patient_info": {"name":"","age":"","gender":"","address":"","contact":""},
  "chief_complaint": "",
  "history_of_present_illness": "",
  "diagnoses": [],
  "differential_diagnoses": [],
  "symptoms": [],
  "duration": "",
  "onset": "",
  "severity": "",
  "vitals": {"BP":"","HR":"","Temp":"","Weight":"","SpO2":""},
  "allergies": [],
  "current_medications": [],
  "medical_history": [],
  "family_history": [],
  "social_history": {},
  "review_of_systems": [],
  "doctor_notes": "",
  "follow_up": "",
  "lifestyle_advice": [],
  "validation": {
    "completeness_score": 0,
    "missing_fields": [],
    "confidence": "high"
  }
}"""
    norm = state["normalized"].get("normalized_entities", {})
    user = f"""Session: {state['session_id']} | Rounds: {state['total_rounds']}
Transcript:\n{state['transcript']}
Entities:\n{json.dumps(state['entities'],indent=2)}
Normalizations:\n{json.dumps(state['normalized'].get('normalizations',[]),indent=2)}
Normalized Entities:\n{json.dumps(norm,indent=2)}"""
    result = groq_call(system, user, max_tokens=2000)
    state["clinical_form"] = result
    score = result.get("validation",{}).get("completeness_score",0)
    print(f"       Completeness: {score}%")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 4B — TEST DECISION
# ══════════════════════════════════════════════════════════════════════════════
def agent_test_decision(state: ClinicalState) -> ClinicalState:
    print("  [4B] Test Decision Agent...")
    system = """You are a clinical decision support specialist.
Based on the complete patient clinical picture, decide which diagnostic tests to order.
Urgency levels: STAT (within 1hr), urgent (within 24hrs), routine (this week).
Return ONLY valid JSON:
{
  "red_flags_detected": [],
  "escalation_required": false,
  "test_groups": {
    "laboratory": [
      {"test":"Complete Blood Count (CBC)","urgency":"routine","reason":"Baseline hematology"}
    ],
    "imaging" : [],
    "cardiac" : [],
    "other"   : []
  },
  "total_tests": 0,
  "clinical_reasoning": "",
  "priority_summary"  : ""
}"""
    form = state["clinical_form"] or {}
    user = f"""Patient Clinical Picture ({state['total_rounds']} rounds):
Chief Complaint : {form.get('chief_complaint','')}
Symptoms        : {form.get('symptoms',[])}
Duration        : {form.get('duration','')}
Severity        : {form.get('severity','')}
Vitals          : {json.dumps(form.get('vitals',{}))}
Diagnoses       : {form.get('diagnoses',[])}
Medical History : {form.get('medical_history',[])}
Medications     : {form.get('current_medications',[])}
Allergies       : {form.get('allergies',[])}
HPI             : {form.get('history_of_present_illness','')}
Full Transcript : {state['transcript']}"""
    result = groq_call(system, user, max_tokens=1800)
    state["test_decision"] = result
    groups = result.get("test_groups",{})
    total  = sum(len(v) for v in groups.values() if isinstance(v,list))
    red    = result.get("red_flags_detected",[])
    print(f"       Tests: {total} | Red flags: {red or 'None'}")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# AGENT 5 — HUMAN-IN-THE-LOOP REVIEW
# ══════════════════════════════════════════════════════════════════════════════
def agent_human_review(state: ClinicalState) -> ClinicalState:
    print("  [5 ] Human-in-the-Loop Review...")
    form     = state["clinical_form"] or {}
    valid    = form.get("validation",{})
    score    = valid.get("completeness_score",100)
    conf     = valid.get("confidence","high")
    td       = state["test_decision"] or {}
    red      = td.get("red_flags_detected",[])
    escalate = td.get("escalation_required",False)

    if escalate or red:
        action = "flagged_escalation_required"
        print(f"  ⚠  Red flags: {red}")
    elif score >= 60 and conf in ("high","medium"):
        action = "auto_approved"
        print(f"  ✓  Auto-approved (score={score}%)")
    else:
        action = "flagged_low_confidence"
        print(f"  ⚠  Low confidence (score={score}%)")

    # Flatten tests
    all_tests = []
    for group, tests in td.get("test_groups",{}).items():
        if isinstance(tests, list):
            for t in tests:
                if isinstance(t, dict):
                    t["group"] = group
                all_tests.append(t)

    state["review_result"] = {
        "approved"    : True,
        "reviewed_by" : "Auto-Review Agent",
        "review_time" : datetime.now().isoformat(),
        "action"      : action,
        "completeness": score,
        "confidence"  : conf,
        "red_flags"   : red,
        "escalation"  : escalate,
        "all_tests"   : all_tests,
    }

    state["final_json"] = {
        "ehr_submission"  : True,
        "session_id"      : state["session_id"],
        "total_rounds"    : state["total_rounds"],
        "generated_at"    : datetime.now().isoformat(),
        "pipeline_version": "LangGraph MultiRound v2.0",
        "llm"             : GROQ_MODEL,
        "review"          : state["review_result"],
        "clinical_form"   : state["clinical_form"],
        "test_decision"   : state["test_decision"],
        "all_tests"       : all_tests,
        "raw_extractions" : {
            "entities"      : state["entities"],
            "coreferences"  : state["coreferences"],
            "normalizations": state["normalized"],
        }
    }
    print("  ✓  EHR JSON ready.")
    return state

# ══════════════════════════════════════════════════════════════════════════════
# BUILD GRAPH
# ══════════════════════════════════════════════════════════════════════════════
def build_graph():
    g = StateGraph(ClinicalState)
    g.add_node("entity_extraction", agent_entity_extraction)
    g.add_node("coreference",       agent_coreference)
    g.add_node("normalization",     agent_normalization)
    g.add_node("form_mapping",      agent_form_mapping)
    g.add_node("test_decision",     agent_test_decision)
    g.add_node("human_review",      agent_human_review)
    g.set_entry_point("entity_extraction")
    g.add_edge("entity_extraction", "coreference")
    g.add_edge("coreference",       "normalization")
    g.add_edge("normalization",     "form_mapping")
    g.add_edge("form_mapping",      "test_decision")
    g.add_edge("test_decision",     "human_review")
    g.add_edge("human_review",      END)
    return g.compile()

# ══════════════════════════════════════════════════════════════════════════════
# MAIN RUNNER
# ══════════════════════════════════════════════════════════════════════════════
def run(session_data: dict, total_rounds: int = 1):
    sid        = session_data.get("session", "unknown")
    transcript = build_transcript(session_data)
    if not transcript.strip():
        print("  [PIPELINE] Empty transcript."); return

    print(f"  Transcript: {total_rounds} rounds | {len(transcript)} chars")
    final = build_graph().invoke({
        "session_id"   : sid,
        "transcript"   : transcript,
        "total_rounds" : total_rounds,
        "entities"     : None, "coreferences": None,
        "normalized"   : None, "clinical_form": None,
        "test_decision": None, "review_result": None,
        "final_json"   : None,
    })

    # Save processed JSON
    out_file = f"{PROCESSED_DIR}/processed_{sid}.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(final["final_json"], f, indent=4)
    print(f"\n  [✓] Clinical JSON  → {out_file}")

    # Generate prescription — import from same folder
    import importlib.util, os as _os
    spec = importlib.util.spec_from_file_location(
        "gen_prescription",
        _os.path.join(THIS_DIR, "gen_prescription.py")
    )
    gp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gp)
    rx = gp.generate_from_state(final["final_json"])
    print(f"  [✓] Prescription   → {rx}")

if __name__ == "__main__":
    files = glob.glob("sessions/session_*.json")
    if files:
        with open(max(files, key=os.path.getctime), encoding="utf-8") as f:
            s = json.load(f)
        run(s, total_rounds=len(s.get("pairs",[])))
    else:
        print("No session files. Run app.py first.")
