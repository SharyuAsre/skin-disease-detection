import tensorflow as tf

print("TensorFlow Version:", tf.__version__)

try:
    model = tf.keras.models.load_model(
        "skin_disease_model.keras",
        compile=False
    )
    print("\n✅ Model Loaded Successfully!\n")
    model.summary()

except Exception as e:
    print("\n❌ Error while loading model:")
    print(e)