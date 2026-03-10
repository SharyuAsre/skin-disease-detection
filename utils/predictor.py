# ============================================
# Skin Disease Predictor (FINAL WORKING)
# ============================================

import os
import numpy as np
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2
from PIL import Image

# ----------------------------
# PATHS
# ----------------------------
WEIGHTS_PATH = os.path.join("models", "skin_model.weights.h5")
UPLOAD_DIR = "uploads"

# ----------------------------
# EXACT CLASS ORDER (FROM TRAINING)
# ----------------------------
CLASS_NAMES = [
    "BA- cellulitis",
    "BA-impetigo",
    "FU-athlete-foot",
    "FU-nail-fungus",
    "FU-ringworm",
    "PA-cutaneous-larva-migrans",
    "VI-chickenpox",
    "VI-shingles",
    "akiec",
    "bcc",
    "bkl",
    "cleaned_data",
    "df",
    "mel",
    "nv",
    "vasc"
]

NUM_CLASSES = 16

# ----------------------------
# BUILD ARCHITECTURE
# ----------------------------
def build_model():

    base_model = MobileNetV2(
        input_shape=(224,224,3),
        include_top=False,
        weights='imagenet'
    )

    base_model.trainable = False

    model = models.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.BatchNormalization(),
        layers.Dense(256, activation='relu'),
        layers.Dropout(0.4),
        layers.Dense(NUM_CLASSES, activation='softmax')
    ])

    return model


# ----------------------------
# LOAD MODEL
# ----------------------------
def load_trained_model():
    print("Building architecture...")
    model = build_model()

    print("Loading trained weights...")
    model.load_weights(WEIGHTS_PATH)

    print("Model ready!")
    return model


# ----------------------------
# IMAGE PREPROCESSING
# ----------------------------
def preprocess_image(image_path):
    img = Image.open(image_path).convert("RGB")
    img = img.resize((224, 224))
    img_array = np.array(img, dtype=np.float32) / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    return img_array


# ----------------------------
# PREDICTION
# ----------------------------
def predict_image(model, image_path):
    image = preprocess_image(image_path)
    predictions = model.predict(image)
    class_index = np.argmax(predictions)
    confidence = float(predictions[0][class_index]) * 100
    return CLASS_NAMES[class_index], confidence


# ----------------------------
# TEST RUN
# ----------------------------
if __name__ == "__main__":

    model = load_trained_model()

    test_image = os.path.join(UPLOAD_DIR, "test3.jpg")

    disease, confidence = predict_image(model, test_image)

    print("\nPrediction Result")
    print("------------------")
    print("Disease   :", disease)
    print("Confidence:", round(confidence, 2), "%")