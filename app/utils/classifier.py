import os
import numpy as np
import cv2
import tensorflow as tf
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.preprocessing.image import img_to_array, load_img
from tensorflow.keras import layers

# ---------------------------
# CBAM Layer
# ---------------------------
class CBAM(layers.Layer):
    def __init__(self, filters, reduction_ratio=16, **kwargs):
        super(CBAM, self).__init__(**kwargs)
        self.filters = filters
        self.reduction_ratio = reduction_ratio
        
        # Channel attention
        self.avg_pool = layers.GlobalAveragePooling2D()
        self.max_pool = layers.GlobalMaxPooling2D()
        self.fc1 = layers.Dense(filters // reduction_ratio, activation='relu')
        self.fc2 = layers.Dense(filters)
        
        # Spatial attention
        self.conv_spatial = layers.Conv2D(filters=1, kernel_size=7, padding='same', activation='sigmoid')

    def call(self, inputs):
        # Channel attention
        avg_out = self.fc2(self.fc1(self.avg_pool(inputs)))
        max_out = self.fc2(self.fc1(self.max_pool(inputs)))
        channel_attention = tf.nn.sigmoid(avg_out + max_out)
        channel_attention = tf.reshape(channel_attention, [-1, 1, 1, self.filters])
        x = inputs * channel_attention

        # Spatial attention
        avg_pool = tf.reduce_mean(x, axis=-1, keepdims=True)
        max_pool = tf.reduce_max(x, axis=-1, keepdims=True)
        concat = tf.concat([avg_pool, max_pool], axis=-1)
        spatial_attention = self.conv_spatial(concat)
        x = x * spatial_attention

        return x

    def get_config(self):
        config = super().get_config()
        config.update({"filters": self.filters, "reduction_ratio": self.reduction_ratio})
        return config

# ---------------------------
# Lazy-load model
# ---------------------------
model = None
MODEL_PATH = r"efficientnet_cbam_retinall.h5"

def get_model():
    global model
    if model is None:
        try:
            model = load_model(MODEL_PATH, custom_objects={"CBAM": CBAM})
            print("✅ Model loaded successfully")
        except Exception as e:
            print(f"❌ Model loading failed: {e}")
            model = None
    return model

# ---------------------------
# Class labels
# ---------------------------
CLASS_LABELS = [
    'ARMD','MH','DN','MYA','BRVO','TSLN','ERM','LS','MS','CSR','ODC',
    'CRVO','TV','AH','ODP','ODE','ST','AION','PT','RT','RS','CRS','EDN',
    'RPEC','MHL','RP','CWS','CB','ODPM','PRH','MNF','HR','CRAO','TD',
    'CME','PTCR','CF','VH','MCA','VS','BRAO','PLQ','HPED','CL'
]

# ---------------------------
# Grad-CAM heatmap
# ---------------------------
def get_gradcam_heatmap(model, img, last_conv_layer_name="top_conv"):
    """
    Compute Grad-CAM heatmap for a given model and preprocessed image.
    Args:
        model: tf.keras Model
        img: Preprocessed image tensor of shape (1, H, W, C)
        last_conv_layer_name: Name of the last convolutional layer
    Returns:
        heatmap: numpy array of shape (H, W)
    """
    grad_model = tf.keras.models.Model(
        inputs=model.inputs,
        outputs=[model.get_layer(last_conv_layer_name).output, model.output]
    )
    img_tensor = tf.convert_to_tensor(img, dtype=tf.float32)
    
    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_tensor, training=False)
        if isinstance(predictions, list):
            predictions = predictions[0]
        pred_index = tf.argmax(predictions, axis=-1).numpy()[0]
        class_channel = predictions[:, pred_index]
    
    grads = tape.gradient(class_channel, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
    conv_outputs = conv_outputs[0]  # remove batch dim
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)
    heatmap = tf.maximum(heatmap, 0) / (tf.reduce_max(heatmap) + 1e-8)
    
    return heatmap.numpy()

# ---------------------------
# Classify + Grad-CAM
# ---------------------------
def classify_with_gradcam(img_path, layer_name="top_conv", top_n=4, save_dir="app/static/gradcams"):
    model = get_model()
    if model is None:
        return {"error": "❌ Model not loaded"}
    
    try:
        # --- Load grayscale image ---
        img = load_img(img_path, color_mode='grayscale', target_size=(224, 224))
        img_array = img_to_array(img) / 255.0
        img_array = np.expand_dims(img_array, axis=0)  # (1,224,224,1)
        img_tensor = tf.convert_to_tensor(img_array, dtype=tf.float32)

        # --- Predict ---
        preds = model.predict(img_array)[0]
        top_indices = preds.argsort()[-top_n:][::-1]
        predicted_classes = [(CLASS_LABELS[i], float(preds[i])) for i in top_indices]

        # --- Grad-CAM overlay ---
        orig_img = cv2.imread(img_path)
        orig_img = cv2.cvtColor(orig_img, cv2.COLOR_BGR2RGB)
        os.makedirs(save_dir, exist_ok=True)
        output_paths = {}

        for class_idx, (disease, prob) in zip(top_indices, predicted_classes):
            grad_model = Model(inputs=model.inputs, outputs=[model.get_layer(layer_name).output, model.output])
            with tf.GradientTape() as tape:
                conv_outputs, predictions = grad_model(img_tensor, training=False)
                if isinstance(predictions, list):
                    predictions = predictions[0]
                loss = predictions[:, int(class_idx)]
            grads = tape.gradient(loss, conv_outputs)
            pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))
            conv_outputs_np = conv_outputs[0].numpy()
            pooled_grads_np = pooled_grads.numpy()

            for i in range(pooled_grads_np.shape[-1]):
                conv_outputs_np[:, :, i] *= pooled_grads_np[i]
            
            heatmap = np.mean(conv_outputs_np, axis=-1)
            heatmap = np.maximum(heatmap, 0)
            heatmap /= (np.max(heatmap) + 1e-6)
            heatmap = cv2.resize(heatmap, (orig_img.shape[1], orig_img.shape[0]))
            heatmap = np.uint8(255 * heatmap)
            heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
            superimposed_img = cv2.addWeighted(orig_img, 0.6, heatmap, 0.4, 0)
            save_path = os.path.join(save_dir, f"gradcam_{disease}.png")
            cv2.imwrite(save_path, cv2.cvtColor(superimposed_img, cv2.COLOR_RGB2BGR))
            output_paths[disease] = save_path

        # --- Final structured output ---
        return {
            "top_4": [disease for disease, _ in predicted_classes],
            "confidence": round(predicted_classes[0][1] * 100, 2),  # Top-1 confidence
            "gradcams": {
                disease: {"overlay": output_paths[disease], "confidence": round(prob * 100, 2)}
                for disease, prob in predicted_classes
            }
        }

    except Exception as e:
        return {"error": f"❌ Prediction/Grad-CAM failed: {str(e)}"}
