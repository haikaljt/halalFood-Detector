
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
# RULE-BASED INGREDIENT CATEGORIES
# ==========================================

# Explicit indicators treated as HARAM by current application rules.
HARAM_TERMS = [
    r"\bpork\b",
    r"\bpig\b",
    r"\bporcine\b",
    r"\blard\b",
    r"\bdaging babi\b",
    r"\blemak babi\b",
    r"\bbabi\b",
]

# Ingredients whose source may need verification.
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
    r"\banimal shortening\b",
    r"\blemak hewani\b",
    r"\blemak sapi\b",
    r"\blemak ayam\b",
    r"\bminyak hewani\b",
    r"\bham\b",
]

# These terms are recorded for information only.
# Their presence alone does NOT change the classification.
INFORMATIONAL_TERMS = [
    r"\bdisodium inosinate\b",
    r"\bdisodium guanylate\b",
    r"\bdisodium ribonucleotide\b",
    r"\binosinate\b",
    r"\bguanylate\b",
    r"\bribonucleotide\b",
    r"\btocopherol\b",
]


# ==========================================
# MATCHING HELPERS
# ==========================================

def find_matched_terms(patterns, text):
    matches = []

    for pattern in patterns:
        for match in re.finditer(pattern, text):
            term = match.group(0)

            if term not in matches:
                matches.append(term)

    return matches


def find_bacon_matches(text):
    """
    Treat plain bacon as HARAM under current application rules.
    Exclude clearly specified alternatives such as beef bacon,
    turkey bacon, vegan bacon, and plant-based bacon.
    """

    matches = []

    alternative_context = re.compile(
        r"\b(?:beef|turkey|vegan|vegetarian|plant[- ]based)\s+$"
    )

    for match in re.finditer(r"\bbacon\b", text):
        preceding_text = text[max(0, match.start() - 30):match.start()]

        if alternative_context.search(preceding_text):
            continue

        if "bacon" not in matches:
            matches.append("bacon")

    return matches


def find_informational_terms(text):
    return find_matched_terms(INFORMATIONAL_TERMS, text)


# ==========================================
# FINAL INFERENCE
# ==========================================

def final_inference(text):
    clean_text = sanitize_ingredient_text_v2(text)

    haram_matches = find_matched_terms(HARAM_TERMS, clean_text)
    haram_matches.extend(find_bacon_matches(clean_text))

    review_matches = find_matched_terms(REVIEW_TERMS, clean_text)

    informational_matches = find_informational_terms(clean_text)

    # 1. Explicit HARAM indicators take priority.
    if haram_matches:
        return {
            "status": "HARAM",
            "reason": "Explicit prohibited ingredient indicator detected",
            "matched_terms": haram_matches,
            "informational_terms": informational_matches,
            "decision_source": "rule_based"
        }

    # 2. Ingredients requiring source verification.
    if review_matches:
        return {
            "status": "NEEDS_REVIEW",
            "reason": "Ingredient source or status requires verification",
            "matched_terms": review_matches,
            "informational_terms": informational_matches,
            "decision_source": "rule_based"
        }

    # 3. No rule-based trigger: use mBERT.
    prediction = predict_lexical_term(clean_text)

    # Do not let mBERT alone make a definitive HARAM decision.
    if prediction["prediction"] == "HARAM":
        return {
            "status": "NEEDS_REVIEW",
            "reason": (
                "The model flagged the overall ingredient composition as HARAM, "
                "but no specific prohibited ingredient was identified by the "
                "rule-based checks. Manual verification is required."
            ),
            "matched_terms": [],
            "informational_terms": informational_matches,
            "review_details": [
                "No specific ingredient was identified by the rule-based checks.",
                "The HARAM prediction came from the overall mBERT classification."
            ],
            "confidence": prediction["confidence"],
            "model_prediction": "HARAM",
            "decision_source": "model_requires_verification"
    }

    return {
        "status": "HALAL",
        "reason": "Model prediction; no listed prohibited or review ingredient indicator was detected. This is not a halal certification.",
        "matched_terms": [],
        "informational_terms": informational_matches,
        "confidence": prediction["confidence"],
        "model_prediction": "HALAL",
        "decision_source": "model"
    }


print("Inference module ready!")
