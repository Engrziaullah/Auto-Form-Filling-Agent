"""
app.py — Multi-Round Clinical Recorder
Uses Groq Whisper API for speech-to-text (high accuracy)
No Vosk model needed anymore.
"""

import sounddevice as sd
import numpy as np
import wave, tempfile, os, json, threading, importlib.util
from datetime import datetime
from groq import Groq

# ── CONFIG ────────────────────────────────────────────────────────────────────
GROQ_API_KEY = "gsk_xxxxxxxxxxxxxxxxxxxx"   # ← paste your key
SAMPLE_RATE  = 16000
CHANNELS     = 1

client = Groq(api_key=GROQ_API_KEY)
_HERE  = os.path.dirname(os.path.abspath(__file__))

for folder in ["sessions", "processed_sessions", "prescriptions"]:
    os.makedirs(folder, exist_ok=True)

session_start = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
session_file  = f"sessions/session_{session_start}.json"

all_pairs    = []
current_pair = {}
round_num    = 0

# ── Record audio until Enter pressed ──────────────────────────────────────────
def record_until_enter() -> np.ndarray:
    """Records microphone audio until user presses Enter. Returns numpy array."""
    frames     = []
    recording  = True
    stop_event = threading.Event()

    def audio_callback(indata, frame_count, time_info, status):
        if recording:
            frames.append(indata.copy())

    def wait_enter():
        input()
        stop_event.set()

    stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS,
                            dtype='int16', callback=audio_callback)
    stream.start()

    t = threading.Thread(target=wait_enter, daemon=True)
    t.start()
    stop_event.wait()

    stream.stop()
    stream.close()

    if not frames:
        return np.array([], dtype='int16')
    return np.concatenate(frames, axis=0)

# ── Save numpy audio to temp WAV file ─────────────────────────────────────────
def save_wav(audio: np.ndarray) -> str:
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    with wave.open(tmp.name, 'wb') as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)   # int16 = 2 bytes
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio.tobytes())
    return tmp.name

# ── Transcribe with Groq Whisper ───────────────────────────────────────────────
def transcribe(audio: np.ndarray) -> str:
    if len(audio) < SAMPLE_RATE * 0.3:   # less than 0.3 sec = silence
        return ""
    wav_path = save_wav(audio)
    try:
        with open(wav_path, "rb") as f:
            result = client.audio.transcriptions.create(
                file=("audio.wav", f),
                model="whisper-large-v3-turbo",   # best Groq Whisper model
                language="en",
                response_format="text",
            )
        text = result.strip() if isinstance(result, str) else result.text.strip()
        return text
    finally:
        os.unlink(wav_path)   # clean up temp file

# ── Save session JSON ──────────────────────────────────────────────────────────
def save_session():
    data = {"session": session_start, "pairs": all_pairs}
    with open(session_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    return data

# ── Live AI summary ────────────────────────────────────────────────────────────
def live_summary(pairs: list):
    try:
        transcript = "\n".join(
            f"Doctor: {p['question']['text']}\nPatient: {p['answer']['text']}"
            for p in pairs if p.get("answer")
        )
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{
                "role": "system",
                "content": """Quick clinical extraction. Return ONLY valid JSON:
{"symptoms_so_far":[],"possible_diagnoses":[],"tests_likely_needed":[],"key_info":""}"""
            }, {"role": "user", "content": transcript}],
            temperature=0, max_tokens=350,
        )
        import re
        raw = resp.choices[0].message.content.strip().replace("```json","").replace("```","").strip()
        m   = re.search(r'\{.*\}', raw, re.DOTALL)
        s   = json.loads(m.group()) if m else {}

        print("\n  ┌─ LIVE AI SUMMARY ──────────────────────────────────────")
        if s.get("symptoms_so_far"):
            print(f"  │  Symptoms    : {', '.join(s['symptoms_so_far'])}")
        if s.get("possible_diagnoses"):
            print(f"  │  Possible Dx : {', '.join(s['possible_diagnoses'])}")
        if s.get("tests_likely_needed"):
            print(f"  │  Likely Tests: {', '.join(s['tests_likely_needed'])}")
        if s.get("key_info"):
            print(f"  │  Key Info    : {s['key_info']}")
        print("  └────────────────────────────────────────────────────────\n")
    except Exception as e:
        print(f"  [Summary skipped: {e}]\n")

# ── Finalize session ───────────────────────────────────────────────────────────
def finalize():
    print("\n" + "═"*58)
    print("  SESSION COMPLETE — Running Full LangGraph Pipeline...")
    print("═"*58)
    data = save_session()
    try:
        spec = importlib.util.spec_from_file_location(
            "pipeline", os.path.join(_HERE, "pipeline.py"))
        pl = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pl)
        pl.run(data, total_rounds=round_num)
    except Exception as e:
        import traceback; traceback.print_exc()
        print(f"  [PIPELINE ERROR] {e}")
    print("═"*58)
    print(f"  Session  : {session_file}")
    print(f"  Rounds   : {round_num}")
    print(f"  Output   : prescriptions/ folder")
    print("═"*58 + "\n")

# ── Prompt helper (Ctrl+D or 'q' to end) ──────────────────────────────────────
def prompt(msg: str):
    try:
        val = input(msg)
        if val.strip().lower() == 'q':
            return None
        return val
    except EOFError:
        return None

# ══════════════════════════════════════════════════════════════════════════════
print()
print("═"*58)
print("  CLINICAL CONVERSATION RECORDER")
print("  Powered by Groq Whisper (High Accuracy)")
print("═"*58)
print(f"  Session : {session_start}")
print("─"*58)
print("  • Doctor  → Press Enter to START, Enter to STOP")
print("  • Patient → Press Enter to START, Enter to STOP")
print("  • Repeat for as many rounds as needed")
print("  • Type 'q' + Enter to END and generate prescription")
print("─"*58 + "\n")

try:
    while True:

        # ── DOCTOR TURN ────────────────────────────────────────────────────────
        r = prompt(f"  >> Doctor   [Round {round_num+1}]: Press Enter to START speaking... "
                   f"(or 'q' to end) ")
        if r is None:
            if all_pairs: finalize()
            else: print("  No data recorded yet.")
            break

        print("     🎙  Recording... Press Enter to STOP.\n")
        audio = record_until_enter()
        print("     Transcribing...")
        doctor_text = transcribe(audio)

        if not doctor_text:
            print("     (Nothing heard — try again)\n"); continue

        print(f"     Doctor : {doctor_text}\n")

        current_pair = {
            "question": {
                "person": "Doctor",
                "text"  : doctor_text,
                "time"  : datetime.now().isoformat()
            },
            "answer": None
        }

        # ── PATIENT TURN ───────────────────────────────────────────────────────
        r2 = prompt(f"  >> Patient  [Round {round_num+1}]: Press Enter to START speaking... "
                    f"(or 'q' to end) ")
        if r2 is None:
            if doctor_text:
                current_pair["answer"] = {
                    "person": "Patient",
                    "text"  : "(session ended before patient reply)",
                    "time"  : datetime.now().isoformat()
                }
                all_pairs.append(current_pair)
            if all_pairs: finalize()
            break

        print("     🎙  Recording... Press Enter to STOP.\n")
        audio = record_until_enter()
        print("     Transcribing...")
        patient_text = transcribe(audio)

        if not patient_text:
            print("     (Nothing heard — try again)\n"); continue

        print(f"     Patient: {patient_text}\n")

        current_pair["answer"] = {
            "person": "Patient",
            "text"  : patient_text,
            "time"  : datetime.now().isoformat()
        }
        all_pairs.append(current_pair)
        current_pair = {}
        round_num   += 1

        save_session()
        print(f"     [Round {round_num} saved → {session_file}]")
        print("     Running live AI summary...")
        live_summary(all_pairs)

except KeyboardInterrupt:
    print("\n  [Stopped]")
    if all_pairs:
        finalize()
