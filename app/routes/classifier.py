import os
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.image import load_img, img_to_array

# ✔ Dynamically resolve model path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # D:\EyeQ
model_path = os.path.join(BASE_DIR, "model", "efficientnet_cbam_retinall.h5")

if not os.path.exists(model_path):
    raise FileNotFoundError(f"Model not found at: {model_path}")

print(f"✅ Loading model from: {model_path}")
model = load_model(model_path, custom_objects={"CBAM": CBAM})

CLASS_LABELS = [
    'ARMD', 'BRVO', 'CRVO', 'CSCR', 'CME', 'DR', 'ERM', 'FD',
    'FP', 'FCE', 'Glaucoma', 'HTR', 'HR', 'HPED', 'Hypertensive retinopathy',
    'MHL', 'MNF', 'Macular hole', 'Myopia', 'NAION', 'ODPM', 'PT',
    'PTCR', 'PLQ', 'Retinal detachment', 'RP', 'RS', 'RVO', 'SMD',
    'ST', 'TSLN', 'VH', 'VS', 'AH', 'AION', 'BRAO', 'CB',
    'CRAO', 'CWS', 'DN', 'EDN', 'MCA', 'MTM', 'OHT', 'RE'
]

def classify_image(image_path):
    try:
        print(f"📂 Loading image: {image_path}")
        img = load_img(image_path, target_size=(224, 224))
        img_array = img_to_array(img)

        # ✅ Convert grayscale to RGB
        if img_array.shape[-1] == 1:
            print("⚠ Grayscale detected. Converting to RGB...")
            img_array = np.repeat(img_array, 3, axis=-1)

        print(f"🧠 Image shape after adjustment: {img_array.shape}")  # Should be (224, 224, 3)

        img_array = img_array / 255.0
        img_array = np.expand_dims(img_array, axis=0)  # Shape: (1, 224, 224, 3)

        predictions = model.predict(img_array)[0]

        result = {label: float(prob) for label, prob in zip(CLASS_LABELS, predictions)}
        top_5 = dict(sorted(result.items(), key=lambda x: x[1], reverse=True)[:5])
        return top_5

    except Exception as e:
        return {"error": str(e)}
