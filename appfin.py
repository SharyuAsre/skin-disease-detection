# ============================================================
# SkinScan AI — Flask Backend
# Chatbot: chatbot_data.json (built-in fallback bhi hai)
# ============================================================

import os, re, json, random, traceback
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from mysql_connection import get_connection
from utils.predictor import load_trained_model, predict_image

app = Flask(__name__)

# ──────────────────────────────────────────
# DETECT RASPBERRY PI
# ──────────────────────────────────────────
IS_RPI = os.path.exists('/proc/device-tree/model')

# ──────────────────────────────────────────
# GPIO SETUP
# ──────────────────────────────────────────
if IS_RPI:
    import RPi.GPIO as GPIO
    import time as _time
    LED_R, LED_G, LED_B = 17, 27, 22
    BUZZER = 18
    BTN_CAPTURE = 23
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in [LED_R, LED_G, LED_B, BUZZER]:
        GPIO.setup(pin, GPIO.OUT)
    GPIO.setup(BTN_CAPTURE, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
    def led_off():
        for p in [LED_R, LED_G, LED_B]: GPIO.output(p, GPIO.LOW)
    def led_green():  led_off(); GPIO.output(LED_G, GPIO.HIGH)
    def led_red():    led_off(); GPIO.output(LED_R, GPIO.HIGH)
    def led_blue():   led_off(); GPIO.output(LED_B, GPIO.HIGH)
    def led_amber():
        led_off(); GPIO.output(LED_R, GPIO.HIGH); GPIO.output(LED_G, GPIO.HIGH)
    def buzzer_beep(times=1):
        for _ in range(times):
            GPIO.output(BUZZER, GPIO.HIGH); _time.sleep(0.3)
            GPIO.output(BUZZER, GPIO.LOW);  _time.sleep(0.2)
    print("[GPIO] RPi GPIO initialized.")
else:
    def led_off(): pass
    def led_green(): pass
    def led_red(): pass
    def led_blue(): pass
    def led_amber(): pass
    def buzzer_beep(times=1): pass
    print("[INFO] Laptop mode — GPIO/Camera disabled.")

# ──────────────────────────────────────────
# UPLOADS FOLDER
# ──────────────────────────────────────────
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ──────────────────────────────────────────
# CAMERA CAPTURE (RPi only)
# ──────────────────────────────────────────
def capture_image(filename='patient_upload.jpg'):
    if not IS_RPI:
        test = os.path.join(UPLOAD_DIR, 'test.jpg')
        return test if os.path.exists(test) else None
    import subprocess
    path = os.path.join(UPLOAD_DIR, filename)
    # Wait for button press then capture
    if IS_RPI:
        print("[CAM] Waiting for button press...")
        import time
        timeout = 30  # 30 seconds timeout
        start = time.time()
        while time.time() - start < timeout:
            if GPIO.input(BTN_CAPTURE) == GPIO.HIGH:
                print("[CAM] Button pressed! Capturing...")
                break
            time.sleep(0.05)
    subprocess.run(['rpicam-still', '-o', path, '--nopreview', '-t', '500'], check=True)
    return path

@app.route('/preview')
def preview():
    if not IS_RPI:
        return jsonify({'status': 'error', 'message': 'No camera on laptop'}), 400
    import subprocess, base64, tempfile
    tmp = tempfile.mktemp(suffix='.jpg')
    try:
        subprocess.run(['rpicam-still', '-o', tmp, '--nopreview', '-t', '500'], check=True)
        with open(tmp, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode()
        os.remove(tmp)
        return jsonify({'status': 'ok', 'image': img_b64})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ──────────────────────────────────────────
# LOAD MODEL
# ──────────────────────────────────────────
print("[MODEL] Loading model...")
try:
    model = load_trained_model()
    print("[MODEL] Loaded successfully!")
except Exception as e:
    print(f"[MODEL ERROR] {e}")
    model = None

# ──────────────────────────────────────────
# LOAD CHATBOT JSON
# ──────────────────────────────────────────
CHATBOT_INTENTS = []

def load_chatbot():
    global CHATBOT_INTENTS
    # Try to load from chatbot_data.json next to app.py
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, 'chatbot_data.json'),
        os.path.join(base_dir, 'skin_disease_intents.json'),
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                # Support both {"intents": [...]} and [...]
                if isinstance(data, list):
                    CHATBOT_INTENTS = data
                elif isinstance(data, dict) and 'intents' in data:
                    CHATBOT_INTENTS = data['intents']
                print(f"[CHAT] Loaded {len(CHATBOT_INTENTS)} intents from {os.path.basename(path)}")
                return
            except Exception as e:
                print(f"[CHAT] Error loading {path}: {e}")
    print("[CHAT] chatbot_data.json not found — using built-in fallback")
    CHATBOT_INTENTS = []

load_chatbot()

# ──────────────────────────────────────────
# CHATBOT MATCHING ENGINE
# ──────────────────────────────────────────
def pat_matches(pat, user_msg):
    """Safe pattern match: short single words use word-boundary, longer use substring."""
    pat = pat.lower().strip()
    words = pat.split()
    if len(words) == 1 and len(pat) <= 4:
        return bool(re.search(r'\b' + re.escape(pat) + r'\b', user_msg))
    return pat in user_msg


def get_chatbot_response(message):
    msg = message.lower().strip()
    if not msg:
        return "Koi sawaal poochein — main ready hoon! 😊"

    best_match = None
    best_score = 0

    # Phase 1: Pattern matching (longer = more specific = higher score)
    for intent in CHATBOT_INTENTS:
        patterns = intent.get('patterns', [])
        for pattern in patterns:
            if pat_matches(pattern, msg):
                score = len(pattern.split()) * 3 + len(pattern)
                if score > best_score:
                    best_score = score
                    best_match = intent

    # Phase 2: Word overlap fallback (if no exact pattern matched)
    if not best_match:
        msg_words = set(msg.split())
        for intent in CHATBOT_INTENTS:
            all_pattern_words = set()
            for pattern in intent.get('patterns', []):
                all_pattern_words.update(pattern.lower().split())
            overlap = {w for w in (msg_words & all_pattern_words) if len(w) >= 4}
            if len(overlap) > best_score:
                best_score = len(overlap)
                best_match = intent

    if best_match and best_match.get('responses'):
        return random.choice(best_match['responses'])

    # Default fallback
    return (
        "Maafi chahta hoon, is baare mein mujhe specific information nahi mili. 🙏\n\n"
        "Aap in topics ke baare mein poochh sakte hain:\n"
        "• Cancer: melanoma, basal cell carcinoma, actinic keratosis\n"
        "• Fungal: ringworm (daad), athlete's foot, nail fungus\n"
        "• Bacterial: cellulitis, impetigo\n"
        "• Viral: chickenpox (choti mata), shingles, warts\n"
        "• Common: acne, eczema, psoriasis, rosacea, hives, vitiligo, scabies, sunburn\n"
        "• Benign: mole, dermatofibroma, vascular lesion, keratosis\n"
        "• General: prevention tips, doctor kab milein, emergency signs\n\n"
        "Ya phir kisi qualified dermatologist se milein. 😊"
    )


# ──────────────────────────────────────────
# DISEASE DETAILS
# ──────────────────────────────────────────
HIGH_RISK = ['mel', 'bcc', 'akiec']
MED_RISK  = ['BA-cellulitis', 'BA-impetigo', 'VI-chickenpox',
             'VI-shingles', 'PA-cutaneous-larva-migrans']

DISEASE_INFO = {
    'mel':                        ('Melanoma Suspect',         'Specialist consultation required urgently. Do NOT delay.',    'Avoid UV exposure. SPF 50+ daily. No tanning beds.'),
    'bcc':                        ('Basal Cell Carcinoma',     'Surgical excision or Mohs surgery. See dermatologist soon.',  'Strict sun avoidance. SPF 50+ mandatory.'),
    'akiec':                      ('Actinic Keratosis',        'Cryotherapy or topical treatment (5-FU, Imiquimod).',         'SPF 50+ daily. Avoid peak sun hours. Regular follow-up.'),
    'nv':                         ('Melanocytic Nevus (Mole)', 'Monitor for ABCDE changes. Annual dermatology check.',        'SPF 30+ daily. Avoid tanning beds. Monthly self-check.'),
    'bkl':                        ('Benign Keratosis',         'Usually no treatment needed. Cryotherapy for cosmetic.',      'Monitor for rapid changes. Sun protection.'),
    'df':                         ('Dermatofibroma',           'Usually benign — no treatment needed. Surgical if discomfort.','Monitor for size/color change. Avoid scratching.'),
    'vasc':                       ('Vascular Lesion',          'Usually benign. Laser treatment available cosmetically.',     'Protect from trauma. Report rapid growth/bleeding.'),
    'BA-cellulitis':              ('Cellulitis',               'Oral antibiotics: Augmentin 625mg or Cephalexin 500mg for 5-10 days. Elevate affected area.',  'No scratching. Monitor for spreading redness or fever. Complete full antibiotic course.'),
    'BA-impetigo':                ('Impetigo',                 'Topical: Mupirocin 2% ointment 3x daily for 5-7 days. Oral antibiotics if widespread.',         'Highly contagious. Wash hands, do not share towels. Keep child home from school.'),
    'FU-athlete-foot':            ("Athlete's Foot",           'Terbinafine 1% or Clotrimazole 1% cream twice daily for 2-4 weeks. Keep feet dry.',            'Change socks daily. Wear sandals in public showers. Keep feet dry between toes.'),
    'FU-nail-fungus':             ('Nail Fungus',              'Terbinafine 250mg daily for 6-12 weeks (oral, prescription). Amorolfine nail lacquer for mild.','Keep nails trimmed and dry. Do not share nail clippers. Treatment takes months.'),
    'FU-ringworm':                ('Ringworm',                 'Clotrimazole or Terbinafine cream twice daily for 2-4 weeks. Avoid steroid combination creams.','Do not share towels/clothes. Keep area dry. Loose cotton clothing.'),
    'PA-cutaneous-larva-migrans': ('Cutaneous Larva Migrans',  'Albendazole 400mg once daily for 3-7 days OR Ivermectin single dose (prescription).',          'Wear footwear on beaches/soil. Use mat when sitting on sand. Deworm pets.'),
    'VI-chickenpox':              ('Chickenpox',               'Acyclovir 800mg (adults). Calamine lotion for itching. Paracetamol for fever. NO ASPIRIN.',     'Isolate for 10-14 days. Do not scratch. Varicella vaccine available.'),
    'VI-shingles':                ('Shingles',                 'Antiviral (Acyclovir/Valacyclovir) WITHIN 72 HOURS. Pain relief. See doctor immediately!',      'Avoid immunocompromised people. Shingrix vaccine for 50+ adults. Do not pop blisters.'),
    'cleaned_data':               ('Unclassified / Review',    'Retake image with better lighting and scan again.',           'Ensure good lighting. Consult a doctor for proper diagnosis.'),
}

def get_risk(key):
    if key in HIGH_RISK: return 'High'
    if key in MED_RISK:  return 'Medium'
    return 'Low'

def get_info(key):
    return DISEASE_INFO.get(key, (key, 'Consult a qualified dermatologist.', 'Seek professional advice promptly.'))

# ──────────────────────────────────────────
# DATABASE SAVE
# ──────────────────────────────────────────
def save_to_db(d):
    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("""
            INSERT INTO patient_records
            (patient_id, name, age, gender, symptoms, duration,
             previous_medication, image_path, predicted_disease,
             disease_type, risk_level, medication, precautions, confidence)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            d['patient_id'], d['name'], d['age'], d['gender'],
            d['symptoms'], d['duration'], d['prev_med'],
            d['image_path'], d['predicted_disease'],
            d['disease_type'], d['risk_level'],
            d['medication'], d['precautions'], d['confidence']
        ))
        conn.commit(); cur.close(); conn.close()
        print(f"[DB] Saved: {d['patient_id']} — {d['predicted_disease']}")
        return True
    except Exception as e:
        print(f"[DB ERROR] {e}"); return False

# ──────────────────────────────────────────
# ROUTES
# ──────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/capture', methods=['POST'])
def capture():
    try:
        path = capture_image('patient_upload.jpg')
        if path:
            return jsonify({'status': 'ok', 'path': path})
        return jsonify({'status': 'error', 'message': 'No camera on laptop — please upload image'}), 400
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/predict', methods=['POST'])
def predict():
    try:
        image_path = os.path.join(UPLOAD_DIR, 'patient_upload.jpg')
        if 'image' in request.files and request.files['image'].filename:
            request.files['image'].save(image_path)
        if not os.path.exists(image_path):
            return jsonify({'status': 'error', 'message': 'No image found. Capture or upload first.'}), 400
        if model is None:
            return jsonify({'status': 'error', 'message': 'Model not loaded.'}), 500

        disease_key, confidence = predict_image(model, image_path)
        risk  = get_risk(disease_key)
        label, medication, precautions = get_info(disease_key)

        if risk == 'High':     led_red();   buzzer_beep(1)
        elif risk == 'Medium': led_blue()
        else:                  led_green()

        f   = request.form
        pid = 'PAT-' + datetime.now().strftime('%H%M%S%f')[:10]
        save_to_db({
            'patient_id':        pid,
            'name':              f.get('name', 'Unknown'),
            'age':               int(f.get('age', 0)),
            'gender':            f.get('gender', '—'),
            'symptoms':          f.get('symptoms', 'None reported'),
            'duration':          f.get('duration', '—'),
            'prev_med':          f.get('prev_med', 'None'),
            'image_path':        image_path,
            'predicted_disease': label,
            'disease_type':      disease_key,
            'risk_level':        risk,
            'medication':        medication,
            'precautions':       precautions,
            'confidence':        round(float(confidence), 2),
        })
        return jsonify({
            'status':     'ok',
            'patient_id': pid,
            'disease':    label,
            'confidence': round(float(confidence), 2),
            'risk':       risk,
            'care':       medication,
            'prec':       precautions,
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/records', methods=['GET'])
def get_records():
    try:
        conn = get_connection()
        cur  = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT patient_id, name, age, gender, symptoms, duration,
                   previous_medication, predicted_disease, disease_type,
                   risk_level, medication, precautions, confidence, created_at
            FROM patient_records ORDER BY created_at DESC LIMIT 300
        """)
        rows = cur.fetchall(); cur.close(); conn.close()
        records = []
        for r in rows:
            try:    date_str = r['created_at'].strftime('%d %b %Y')
            except: date_str = str(r.get('created_at', '—'))[:10]
            records.append({
                'id':       r.get('patient_id') or '—',
                'name':     r.get('name') or '—',
                'age':      r.get('age') or '—',
                'gender':   r.get('gender') or '—',
                'risk':     r.get('risk_level') or 'Low',
                'cond':     r.get('predicted_disease') or '—',
                'date':     date_str,
                'conf':     float(r.get('confidence') or 0),
                'symptoms': r.get('symptoms') or '—',
                'care':     r.get('medication') or '—',
                'prec':     r.get('precautions') or '—',
            })
        return jsonify({'status': 'ok', 'records': records})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'status': 'error', 'message': str(e), 'records': []}), 500

@app.route('/delete', methods=['POST'])
def delete_record():
    try:
        patient_id = (request.get_json(force=True, silent=True) or {}).get('patient_id', '').strip()
        if not patient_id:
            return jsonify({'status': 'error', 'message': 'No patient_id provided'}), 400
        conn = get_connection(); cur = conn.cursor()
        cur.execute("DELETE FROM patient_records WHERE patient_id = %s", (patient_id,))
        affected = cur.rowcount
        conn.commit(); cur.close(); conn.close()
        if affected > 0:
            print(f"[DB] Deleted: {patient_id}")
            return jsonify({'status': 'ok'})
        return jsonify({'status': 'error', 'message': 'Record not found'}), 404
    except Exception as e:
        traceback.print_exc()
        return jsonify({'status': 'error', 'message': str(e)}), 500

# ──────────────────────────────────────────
# CHAT ROUTE — JSON-based offline chatbot
# ──────────────────────────────────────────
@app.route('/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json(force=True, silent=True) or {}
        msg  = data.get('message', '').strip()
        print(f"[CHAT] msg='{msg}'")
        if not msg:
            return jsonify({'status': 'ok', 'response': 'Koi sawaal poochein! 😊'})
        response = get_chatbot_response(msg)
        print(f"[CHAT] ✓ Responded ({len(response)} chars)")
        return jsonify({'status': 'ok', 'response': response})
    except Exception as e:
        traceback.print_exc()
        return jsonify({'status': 'ok',
                        'response': 'Kuch error hua. Please dermatologist se milein.'})

@app.route('/gpio_off', methods=['POST'])
def gpio_off():
    led_off()
    return jsonify({'status': 'ok'})

# ──────────────────────────────────────────
# RUN
# ──────────────────────────────────────────
if __name__ == '__main__':
    print("=" * 55)
    print("  SkinScan AI — Flask Server")
    print(f"  Mode    : {'RPi Hardware' if IS_RPI else 'Laptop Demo'}")
    print(f"  Model   : {'Loaded ✓' if model else 'NOT LOADED ✗'}")
    print(f"  Chat    : {len(CHATBOT_INTENTS)} intents from JSON")
    print("  URL     : http://localhost:5000")
    print("=" * 55)
    app.run(host='0.0.0.0', port=5000, debug=False)
