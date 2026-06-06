"""
gen_prescription.py — Oliver Wilson M.D. exact layout
Fonts: Uses Carlito (bundled in DAgent folder) with Windows fallback.
Place Carlito-Regular.ttf and Carlito-Bold.ttf in same folder as this file.
"""

from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import os, json, glob

PRESCRIPTION_DIR = "prescriptions"
PROCESSED_DIR    = "processed_sessions"
os.makedirs(PRESCRIPTION_DIR, exist_ok=True)

W, H     = 794, 1123
TEAL     = (0, 168, 160)
MGRAY    = (110, 110, 110)
BLACK    = (30, 30, 30)
WHITE    = (255, 255, 255)
MARGIN_L = 54
MARGIN_R = W - 54

# ── Font loader — tries bundled Carlito first, then Windows fonts ─────────────
_HERE = os.path.dirname(os.path.abspath(__file__))

def _load_font(size, bold=False):
    candidates = []
    if bold:
        candidates = [
            os.path.join(_HERE, "Carlito-Bold.ttf"),          # bundled
            r"C:\Windows\Fonts\arialbd.ttf",                  # Windows Arial Bold
            r"C:\Windows\Fonts\calibrib.ttf",                 # Windows Calibri Bold
            r"C:\Windows\Fonts\segoeuib.ttf",                 # Windows Segoe Bold
            r"C:\Windows\Fonts\tahomabd.ttf",                 # Windows Tahoma Bold
            r"C:\Windows\Fonts\verdanab.ttf",                 # Windows Verdana Bold
            "Carlito-Bold.ttf", "arialbd.ttf", "calibrib.ttf",
            "LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf", "FreeSansBold.ttf",
        ]
    else:
        candidates = [
            os.path.join(_HERE, "Carlito-Regular.ttf"),       # bundled
            r"C:\Windows\Fonts\arial.ttf",                    # Windows Arial
            r"C:\Windows\Fonts\calibri.ttf",                  # Windows Calibri
            r"C:\Windows\Fonts\segoeui.ttf",                  # Windows Segoe UI
            r"C:\Windows\Fonts\tahoma.ttf",                   # Windows Tahoma
            r"C:\Windows\Fonts\verdana.ttf",                  # Windows Verdana
            "Carlito-Regular.ttf", "arial.ttf", "calibri.ttf",
            "LiberationSans-Regular.ttf", "DejaVuSans.ttf", "FreeSans.ttf",
        ]

    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue

    # Last resort: PIL default (no size control but never crashes)
    print(f"  [WARN] No TTF font found — using PIL default (install Carlito-Regular/Bold.ttf in DAgent folder)")
    return ImageFont.load_default()

def R(size): return _load_font(size, bold=False)
def B(size): return _load_font(size, bold=True)

def tw(d, t, f):
    bb = d.textbbox((0, 0), t, font=f)
    return bb[2] - bb[0]

def wrap(d, text, x, y, max_w, font, fill, lh):
    words, line = str(text).split(), ""
    for w in words:
        test = (line + " " + w).strip()
        if tw(d, test, font) > max_w and line:
            d.text((x, y), line, font=font, fill=fill); y += lh; line = w
        else:
            line = test
    if line:
        d.text((x, y), line, font=font, fill=fill); y += lh
    return y

# ══════════════════════════════════════════════════════════════════════════════
def generate_from_state(final_json: dict) -> str:
    form   = final_json.get("clinical_form", {}) or {}
    pi     = form.get("patient_info", {}) or {}
    td     = final_json.get("test_decision", {}) or {}

    pname    = pi.get("name", "") or ""
    if pname.strip().lower() in ("", "unknown", "not provided", "none", "n/a"):
        pname = "Not Provided"
    age      = str(pi.get("age", "") or "Not Provided")
    address  = pi.get("address", "") or ""
    diagnoses= form.get("diagnoses", []) or []
    notes    = (form.get("doctor_notes", "") or
                "Patient should monitor condition carefully and seek immediate care if symptoms worsen.")
    followup = form.get("follow_up", "2 weeks") or "2 weeks"

    # Flatten tests from test_groups
    tests = []
    for group, items in td.get("test_groups", {}).items():
        if isinstance(items, list):
            for t in items:
                if isinstance(t, dict):
                    tests.append((t.get("test", ""), t.get("reason", "")))
    if not tests:
        for t in final_json.get("all_tests", []):
            if isinstance(t, dict):
                tests.append((t.get("test", ""), t.get("reason", "")))

    date_str = datetime.now().strftime("%d/%m/%Y")
    return _render(pname, age, address, date_str, diagnoses, tests, notes, followup)


def _render(patient_name, age, address, date_str, diagnoses, tests, notes, follow_up):

    # ── Watermark ─────────────────────────────────────────────────────────────
    img = Image.new("RGB", (W, H), (255, 255, 255))
    wm  = Image.new("RGBA",(W, H), (255, 255, 255, 0))
    wd  = ImageDraw.Draw(wm)
    CX, CY = W // 2 + 40, H // 2 + 60
    ARM, THK, RAD = 200, 88, 42
    wc = (0, 168, 160, 20)
    wd.rounded_rectangle([CX-THK, CY-ARM, CX+THK, CY+ARM], radius=RAD, fill=wc)
    wd.rounded_rectangle([CX-ARM, CY-THK, CX+ARM, CY+THK], radius=RAD, fill=wc)
    SC = 82
    wd.ellipse([CX-SC-THK+10, CY-SC-THK+10, CX-6, CY-6], outline=(0,168,160,16), width=13)
    wd.ellipse([CX-SC-THK-2, CY-SC-THK-8, CX-SC-THK+14, CY-SC-THK+4], fill=(0,168,160,20))
    img = Image.alpha_composite(img.convert("RGBA"), wm).convert("RGB")
    d   = ImageDraw.Draw(img)

    # ── Cross logo (top-left) ─────────────────────────────────────────────────
    ICX, ICY = 52, 52
    A2, T2, R2 = 38, 16, 8
    d.rounded_rectangle([ICX-T2, ICY-A2, ICX+T2, ICY+A2], radius=R2, fill=TEAL)
    d.rounded_rectangle([ICX-A2, ICY-T2, ICX+A2, ICY+T2], radius=R2, fill=TEAL)
    SC2 = 20
    d.ellipse([ICX-SC2-T2+4, ICY-SC2-T2+4, ICX-3, ICY-3], outline=WHITE, width=3)
    d.ellipse([ICX-SC2-T2-1, ICY-SC2-T2-5, ICX-SC2-T2+8, ICY-SC2-T2+3], fill=WHITE)

    # ── Doctor info (top-right) ───────────────────────────────────────────────
    rx = MARGIN_R
    d.text((rx, 20), "Oliver Wilson, M.D.",       font=B(15), fill=TEAL,  anchor="ra")
    d.text((rx, 40), "Urologist",                 font=R(11), fill=MGRAY, anchor="ra")
    d.text((rx, 56), "Borcelle Medical",          font=R(11), fill=MGRAY, anchor="ra")
    d.text((rx, 72), "123 Anywhere St. Any City", font=R(10), fill=MGRAY, anchor="ra")

    # ── Header divider ────────────────────────────────────────────────────────
    DY = 106
    d.rectangle([MARGIN_L, DY, MARGIN_R, DY+2], fill=TEAL)

    # ── Patient fields (two columns) ──────────────────────────────────────────
    y   = DY + 16
    MID = W // 2 - 10

    d.text((MARGIN_L, y),    "Patient's Name:", font=B(11), fill=TEAL)
    d.text((MARGIN_L, y+26), "Address:",        font=B(11), fill=TEAL)
    LW1 = tw(d, "Patient's Name:", B(11)) + 6
    LW2 = tw(d, "Address:",        B(11)) + 6
    d.text((MARGIN_L+LW1, y),    patient_name,  font=R(11), fill=BLACK)
    if address:
        d.text((MARGIN_L+LW2, y+26), address,   font=R(11), fill=BLACK)
    d.rectangle([MARGIN_L+LW1, y+16,  MID-16, y+17],  fill=TEAL)
    d.rectangle([MARGIN_L+LW2, y+42,  MID-16, y+43],  fill=TEAL)

    RC = MID + 16
    d.text((RC, y),    "Date:", font=B(11), fill=TEAL)
    d.text((RC, y+26), "Age:",  font=B(11), fill=TEAL)
    DLW = tw(d, "Date:", B(11)) + 6
    ALW = tw(d, "Age:",  B(11)) + 6
    d.text((RC+DLW, y),    date_str, font=R(11), fill=BLACK)
    d.text((RC+ALW, y+26), str(age), font=R(11), fill=BLACK)
    d.rectangle([RC+DLW, y+16,  MARGIN_R, y+17],  fill=TEAL)
    d.rectangle([RC+ALW, y+42,  MARGIN_R, y+43],  fill=TEAL)

    # ── Rx symbol ─────────────────────────────────────────────────────────────
    RXY = y + 58
    d.text((MARGIN_L-2, RXY), "R",  font=B(52), fill=TEAL)
    RW = tw(d, "R", B(52))
    d.text((MARGIN_L+RW-8, RXY+26), "x", font=B(22), fill=TEAL)
    d.line([(MARGIN_L+RW-6, RXY+52), (MARGIN_L+RW+10, RXY+36)], fill=TEAL, width=2)

    # ── Content ───────────────────────────────────────────────────────────────
    cy = RXY + 76
    LX = MARGIN_L
    BW = 14
    MW = MARGIN_R - LX - 16

    # Diagnosis
    d.text((LX, cy), "Diagnosis:", font=B(12), fill=TEAL); cy += 20
    for dx in (diagnoses or ["Not Provided"]):
        d.text((LX, cy), "•", font=R(13), fill=BLACK)
        cy = wrap(d, str(dx), LX+BW, cy, MW-BW, R(11), BLACK, 18)
    cy += 10

    # Tests
    d.text((LX, cy), "Tests & Studies Recommended:", font=B(12), fill=TEAL); cy += 20
    if tests:
        for name, reason in tests:
            line = f"{name} \u2014 {reason}" if reason else name
            d.text((LX, cy), "•", font=R(13), fill=BLACK)
            cy = wrap(d, line, LX+BW, cy, MW-BW, R(11), BLACK, 18)
    else:
        d.text((LX+BW, cy), "No specific tests recommended", font=R(11), fill=BLACK); cy += 18
    cy += 10

    # Drugs (label only — no lines)
    d.text((LX, cy), "Drugs:", font=B(12), fill=TEAL)

    # ── Footer ────────────────────────────────────────────────────────────────
    FY = H - 72
    d.rectangle([MARGIN_L, FY, MARGIN_R, FY+1], fill=TEAL)
    d.text((MARGIN_L, FY+10), "Contact Number:", font=B(11), fill=TEAL)
    d.text((MARGIN_L, FY+28), "+123-456-7890",   font=R(11), fill=TEAL)
    SX1 = W - 260; SX2 = MARGIN_R
    d.rectangle([SX1, FY+36, SX2, FY+37], fill=TEAL)
    d.text(((SX1+SX2)//2, FY+42), "Signature", font=B(11), fill=TEAL, anchor="mt")

    # ── Save ──────────────────────────────────────────────────────────────────
    ts  = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    out = os.path.join(PRESCRIPTION_DIR, f"prescription_{ts}.png")
    img.save(out, "PNG", dpi=(96, 96))
    print(f"  [✓] Prescription → {out}")
    return out


def generate(data=None):
    if data is None:
        files = glob.glob(f"{PROCESSED_DIR}/processed_*.json")
        if files:
            with open(max(files, key=os.path.getctime), encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = _sample()
    return generate_from_state(data)

def _sample():
    return {
        "clinical_form": {
            "patient_info": {"name": "Ahmed Khan", "age": "45"},
            "diagnoses": ["Hypertension", "Chest Pain (evaluation pending)"],
            "doctor_notes": "Patient should monitor BP daily. Return immediately if chest pain worsens.",
            "follow_up": "2 weeks"
        },
        "test_decision": {
            "test_groups": {
                "cardiac": [
                    {"test": "ECG",         "reason": "Chest pain evaluation"},
                    {"test": "Troponin I",  "reason": "Rule out cardiac event"},
                ],
                "imaging": [
                    {"test": "Chest X-Ray", "reason": "Rule out pulmonary cause"},
                ],
                "laboratory": [
                    {"test": "CBC",          "reason": "General health panel"},
                    {"test": "Lipid Profile","reason": "Cardiovascular risk"},
                ],
            }
        },
        "all_tests": [], "review": {}
    }

if __name__ == "__main__":
    out = generate()
    print(f"Done → {out}")
