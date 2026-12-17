from PIL import Image
import torch
from transformers import AutoImageProcessor, AutoModelForImageClassification
import os

print("Loading AI Model... thoda time lagega pehli baar")

# Processor google wale se lenge, model plant-disease wala
processor = AutoImageProcessor.from_pretrained("google/mobilenet_v2_1.0_224")
model = AutoModelForImageClassification.from_pretrained("linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification")
print("AI Model Ready!")

TREATMENTS = {
    "healthy": "Plant healthy hai! Koi dawai ki zarurat nahi. Bas pani time pe dete raho.",
    "Early_blight": "Ilaaj: Mancozeb spray karo, kharab patte tod ke door phenk do.",
    "Late_blight": "Ilaaj: Copper Fungicide spray karo, pani patto pe mat daalo.",
    "Leaf_Mold": "Ilaaj: Hawa aane do, paani kam do, Chlorothalonil spray karo.",
    "Bacterial_spot": "Ilaaj: Copper-based spray karo, infected plant ko alag rakho.",
    "Leaf_scorch": "Ilaaj: Pani badhao, mitti me potassium badhao.",
    "Black_rot": "Ilaaj: Kharab patte hatao, Captan fungicide spray karo.",
    "Cedar_apple_rust": "Ilaaj: Myclobutanil spray karo, paas me cedar tree ho to hatao.",
    "Powdery_mildew": "Ilaaj: Neem oil ya Sulfur spray karo, patte geele mat rakho.",
    "Common_rust": "Ilaaj: Mancozeb spray karo, subah pani do taaki patte jaldi sukhe.",
}

def predict_disease(image_path):
    image = Image.open(image_path).convert("RGB")
    inputs = processor(image, return_tensors="pt")
    with torch.no_grad():
        outputs = model(**inputs)
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)[0]
    top_idx = torch.argmax(probs).item()
    label = model.config.id2label[top_idx]
    confidence = round(probs[top_idx].item() * 100, 2)

    if "___" in label:
        crop, disease = label.split("___")
        crop = crop.replace("_", " ")
        disease = disease.replace("_", " ")
    else:
        crop = "Plant"
        disease = label.replace("_", " ")

    treatment = "Kripya paas ke Krishi Kendra se salah lein."
    for key, value in TREATMENTS.items():
        if key.lower() in disease.lower().replace(" ", "_") or key.lower() in label.lower():
            treatment = value
            break
    if "healthy" in label.lower():
        treatment = TREATMENTS["healthy"]

    return {
        "crop": crop,
        "disease": disease,
        "confidence": confidence,
        "treatment": treatment,
        "full_label": label
    }

if __name__ == "__main__":
    print("AI test ready")