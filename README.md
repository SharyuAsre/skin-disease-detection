# 🩺 SkinScan AI — AI-Based Skin Disease Detection & Digital Patient Record System

> Final Year B.Tech Project | Electronics & Telecommunication Engineering  
> Cummins College of Engineering for Women, Nagpur | 2025–2026

---

## 📌 Overview

**SkinScan AI** is an AI-powered web application for skin disease detection. Upload a skin image, get an instant preliminary diagnosis across 15 disease classes, view analytics, and manage digital patient records — all in one dark-themed medical dashboard.

---

## ✨ Features

- 🔬 **CNN-Based Disease Detection** — MobileNetV2 model trained on 3000+ dermatoscopic images across **15 skin disease classes**
- 📊 **Analytics Dashboard** — Real-time KPI cards, risk distribution charts, confidence trends (Chart.js)
- 🗂️ **Digital Patient Records** — Auto-generated patient files with diagnosis, image, timestamp, and history
- 🤖 **AI Doctor Chatbot** — NLP-based assistant for preliminary guidance, precautions, and medication info
- 📈 **Patient Progress Reports** — Track condition changes across multiple visits
- 🖨️ **Printable Reports** — Digital patient file export to PDF


---

## 🖥️ Dashboard Preview

| New Scan & Image Capture | Detection Result & Analysis |
|---|---|
| Patient form + RPi Camera capture + image upload | Predicted disease, confidence %, precautions, chatbot |

| All Records | Analytics Dashboard |
|---|---|
| Searchable patient history with risk filters | KPI cards, risk distribution, top conditions chart |

| Patient Progress Report | AI Doctor Assistant |
|---|---|
| Trend chart across visits, condition comparison | NLP chatbot with disease-specific guidance |

---

## 🧠 Model Details

| Property | Value |
|---|---|
| Architecture | MobileNetV2 (Transfer Learning) |
| Dataset | HAM10000 + Custom Clinical Dataset |
| Training Images | 3000+ dermatoscopic images |
| Disease Classes | 15 |
| Validation Accuracy | 82–83% |
| Input Size | 224 × 224 px |

### 15 Disease Classes Detected:
`akiec` · `bcc` · `bkl` · `df` · `mel` · `nv` · `vasc` · `BA-cellulitis` · `BA-impetigo` · `FU-athlete-foot` · `FU-nail-fungus` · `FU-ringworm` · `PA-cutaneous-larva-migrans` · `VI-chickenpox` · `VI-shingles`

---

## 🛠️ Tech Stack

**AI / Deep Learning**
- Python 3.10, TensorFlow 2.x, Keras, MobileNetV2
- OpenCV, NumPy, Pillow

**Web & Backend**
- Flask 3.x, HTML5, CSS3, JavaScript
- Chart.js 4.4.1 (analytics visualization)
- JSON-based chatbot logic + NLP module

**Database**
- MySQL Server 8.x, mysql-connector-python

**Dev Tools**
- VS Code, Google Colab (model training), Git & GitHub

---

## ⚙️ System Architecture

```
[Image Upload] → [OpenCV Preprocessing]
      ↓
[MobileNetV2 Model] → [Disease Classification (15 classes)]
      ↓
[Flask Web App] → [MySQL Database] + [AI Chatbot] + [Dashboard]
```

---

## 🚀 How to Run

### Prerequisites
- Python 3.9 / 3.10
- MySQL Server running locally

### Setup

```bash
# Clone the repository
git clone https://github.com/SharyuAsre/skin-disease-detection.git
cd skin-disease-detection

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Linux / RPi

# Install dependencies
pip install -r requirements.txt
```

### Database Setup
```sql
CREATE DATABASE skin_disease_db;
USE skin_disease_db;
-- Run the provided schema or let the app auto-create tables on first run
```

### Run the App
```bash
python appfin.py
```
Open browser → `http://127.0.0.1:5000`

---

## 📁 Project Structure

```
skin-disease-detection/
│
├── app.py                  # Main Flask app (laptop/PC mode)
├── appfin.py               # Flask app with RPi GPIO support
├── appf.py                 # Alternate app version
│
├── models/
│   └── skin_model.weights.h5   # Trained MobileNetV2 weights
│
├── utils/
│   └── predictor.py        # Model loading & prediction logic
│
├── templates/
│   └── index.html          # Main dashboard UI
│
├── static/                 # CSS, JS, Chart.js assets
├── uploads/                # Patient-uploaded images (auto-generated)
├── chatbot_data.json        # AI chatbot intents & responses
├── mysql_connection.py      # Database connection handler
├── requirements.txt
└── README.md
```


---

## 📊 Results

- Model achieves **82–83% validation accuracy** across 15 disease classes
- Tested under varying lighting conditions; preprocessing mitigates noise
- Successfully stores and retrieves patient records with MySQL

---

## 🔭 Future Scope

- Expand dataset for improved accuracy across diverse skin tones
- Integrate cloud storage for remote data access
- Develop a mobile application (Android/iOS)
- Connect with telemedicine platforms for expert consultation
- Upgrade to EfficientNet / Vision Transformer architectures

---