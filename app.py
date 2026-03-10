import streamlit as st
import os
import random
from PIL import Image
from utils.predictor import load_trained_model, predict_image
from mysql_connection import get_connection

# ------------------------------------------------
# Page Setup
# ------------------------------------------------
st.set_page_config(page_title="AI Skin Disease System", layout="centered")
st.title("🩺 AI-Based Skin Disease Detection & Digital Patient File")

# ------------------------------------------------
# Load Model Once
# ------------------------------------------------
@st.cache_resource
def load_model():
    return load_trained_model()

model = load_model()

# ------------------------------------------------
# Generate Unique Patient ID
# ------------------------------------------------
def generate_patient_id():
    return f"PAT-{random.randint(10000, 99999)}"

# ------------------------------------------------
# STEP 1: Patient Details
# ------------------------------------------------
st.subheader("👤 Step 1: Enter Patient Details")

name = st.text_input("Full Name")
age = st.number_input("Age", min_value=1, max_value=120)
gender = st.selectbox("Gender", ["Male", "Female", "Other"])
symptoms = st.text_area("Symptoms (e.g., itching, redness)")
duration = st.text_input("Duration (e.g., 5 days)")
previous_medication = st.text_input("Previous Medication (if any)")

# ------------------------------------------------
# STEP 2: Upload Image
# ------------------------------------------------
st.subheader("📸 Step 2: Upload Skin Image")

uploaded_file = st.file_uploader("Upload Image", type=["jpg", "jpeg", "png"])

# ------------------------------------------------
# STEP 3: Analyze
# ------------------------------------------------
if st.button("🔍 Analyze Patient"):

    if not name:
        st.warning("Please enter patient details.")
    elif uploaded_file is None:
        st.warning("Please upload an image.")
    else:
        try:
            # Always convert to RGB (fix RGBA issue)
            image = Image.open(uploaded_file).convert("RGB")

            # Create uploads folder
            os.makedirs("uploads", exist_ok=True)

            # Force save as JPEG (safe method)
            image_path = os.path.join("uploads", "patient_upload.jpg")
            image.save(image_path, format="JPEG")

            st.image(image, caption="Uploaded Image", use_column_width=True)

            # Generate Patient ID
            patient_id = generate_patient_id()

            # ---------------- Prediction ----------------
            disease, confidence = predict_image(model, image_path)

            # ---------------- Classification ----------------
            cancer_classes = ["mel", "bcc", "akiec"]

            if disease in cancer_classes:
                disease_type = "CANCEROUS"
                risk_level = "HIGH"
                medication = "Immediate dermatologist consultation required."
                precautions = "Avoid sun exposure. Seek medical help urgently."
            else:
                disease_type = "NON-CANCEROUS"
                risk_level = "LOW"
                medication = "Topical treatment recommended."
                precautions = "Maintain hygiene and follow prescribed treatment."

            # ---------------- Save to MySQL ----------------
            conn = get_connection()
            cursor = conn.cursor()

            insert_query = """
            INSERT INTO patient_records
            (patient_id, name, age, gender, symptoms, duration,
             previous_medication, image_path, predicted_disease,
             disease_type, risk_level, medication, precautions, confidence)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """

            data = (
                patient_id,
                name,
                age,
                gender,
                symptoms,
                duration,
                previous_medication,
                image_path,
                disease,
                disease_type,
                risk_level,
                medication,
                precautions,
                round(confidence, 2)
            )

            cursor.execute(insert_query, data)
            conn.commit()

            cursor.close()
            conn.close()

            st.success("✅ Patient Record Saved Successfully!")

            # ---------------- Digital Report ----------------
            st.subheader("📋 Digital Patient Report")

            st.write("Patient ID:", patient_id)
            st.write("Name:", name)
            st.write("Age:", age)
            st.write("Gender:", gender)
            st.write("Predicted Disease:", disease)
            st.write("Confidence:", f"{confidence:.2f}%")
            st.write("Disease Type:", disease_type)
            st.write("Risk Level:", risk_level)
            st.write("Doctor Suggestion:", medication)
            st.write("Precautions:", precautions)

        except Exception as e:
            st.error(f"Error occurred: {e}")