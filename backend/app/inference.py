
import re
import torch
import torch.nn.functional as F
from transformers import AutoTokenizer, AutoModelForSequenceClassification

# ==========================================
# MODEL CONFIGURATION
# ==========================================

tokenizer_sanitize = None
model_sanitize = None
device = None


def load_model(model_path):
    global tokenizer_sanitize, model_sanitize, device

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    tokenizer_sanitize = AutoTokenizer.from_pretrained(str(model_path))
    model_sanitize = AutoModelForSequenceClassification.from_pretrained(
        str(model_path)
    )

    model_sanitize.to(device)
    model_sanitize.eval()

    print(f"Model loaded successfully on {device}")


# ==========================================
# TEXT SANITIZATION
# ==========================================

def sanitize_ingredient_text_v2(text):
    if not isinstance(text, str):
        raise TypeError("Input must be a string")

    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text.lower()


# ==========================================
# MODEL PREDICTION
# ==========================================

def predict_lexical_term(text):
    if model_sanitize is None or tokenizer_sanitize is None:
        raise RuntimeError("Model has not been loaded.")

    clean_text = sanitize_ingredient_text_v2(text)

    inputs = tokenizer_sanitize(
        clean_text,
        return_tensors="pt",
        truncation=True,
        max_length=256
    )

    inputs = {key: value.to(device) for key, value in inputs.items()}

    with torch.no_grad():
        outputs = model_sanitize(**inputs)
        probabilities = F.softmax(outputs.logits, dim=-1)[0]

    halal_probability = probabilities[0].item() * 100
    haram_probability = probabilities[1].item() * 100

    prediction = (
        "HALAL"
        if halal_probability >= haram_probability
        else "HARAM"
    )

    return {
        "prediction": prediction,
        "halal_probability": round(halal_probability, 4),
        "haram_probability": round(haram_probability, 4),
        "confidence": round(max(halal_probability, haram_probability), 4)
    }


# ==========================================
# RULE-BASED DECISION LAYER
# ==========================================

HARAM_TERMS = [
    r"\bpork\b",
    r"\bpig\b",
    r"\bporcine\b",
    r"\blard\b",
    r"\bbacon\b",
    r"\bham\b",
    r"\bdaging babi\b",
    r"\blemak babi\b",
    r"\bbabi\b",
]

REVIEW_TERMS = [
    r"\bgelatin\b",
    r"\bgelatine\b",
    r"\banimal fat\b",
    r"\banimal fats\b",
    r"\bbeef fat\b",
    r"\bbovine fat\b",
    r"\bchicken fat\b",
    r"\bpoultry fat\b",
    r"\banimal oil\b",
    r"\banimal glycerin\b",
    r"\bglycerin\b",
    r"\bglycerol\b",
    r"\btallow\b",
    r"\blard substitute\b",
    r"\banimal shortening\b",
    r"\blemak hewani\b",
    r"\blemak sapi\b",
    r"\blemak ayam\b",
    r"\bminyak hewani\b",
]


def final_inference(text):
    clean_text = sanitize_ingredient_text_v2(text)

    haram_matches = [
        term for term in HARAM_TERMS
        if re.search(term, clean_text)
    ]

    review_matches = [
        term for term in REVIEW_TERMS
        if re.search(term, clean_text)
    ]

    if haram_matches:
        return {
            "status": "HARAM",
            "reason": "Explicit pork-derived ingredient detected",
            "matched_terms": haram_matches
        }

    if review_matches:
        return {
            "status": "NEEDS_REVIEW",
            "reason": "Ingredient source or status requires verification",
            "matched_terms": review_matches
        }

    prediction = predict_lexical_term(clean_text)

    return {
        "status": prediction["prediction"],
        "reason": "Model prediction; not a halal certification",
        "matched_terms": [],
        "confidence": prediction["confidence"]
    }


print("Inference module ready!")
