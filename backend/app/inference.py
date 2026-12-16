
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

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    tokenizer_sanitize = AutoTokenizer.from_pretrained(
        str(model_path)
    )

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

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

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
        "confidence": round(
            max(halal_probability, haram_probability),
            4
        )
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
    r"\bsake\b",
    r"\bwine\b",
]


# Ingredients whose source or production process
# may require further verification.
REVIEW_TERMS = [

    # Gelatin
    r"\bgelatin\b",
    r"\bgelatine\b",

    # Animal fats and oils
    r"\banimal fat\b",
    r"\banimal fats\b",
    r"\bbeef fat\b",
    r"\bbovine fat\b",
    r"\bchicken fat\b",
    r"\bpoultry fat\b",
    r"\banimal oil\b",
    r"\banimal glycerin\b",
    r"\btallow\b",
    r"\banimal shortening\b",

    # Glycerin
    r"\bglycerin\b",
    r"\bglycerol\b",

    # Indonesian terms
    r"\blemak hewani\b",
    r"\blemak sapi\b",
    r"\blemak ayam\b",
    r"\bminyak hewani\b",

    # Flavor enhancers: English
    r"\bdisodium inosinate\b",
    r"\bdisodium guanylate\b",
    r"\bdisodium ribonucleotide\b",

    # Flavor enhancers: Indonesian
    r"\bdinatrium inosinat\b",
    r"\bdinatrium guanilat\b",
    r"\bdinatrium ribonukleotida\b",

    # Food additive codes
    r"\be627\b",
    r"\be631\b",
    r"\be635\b",

    # Meat products requiring source verification
    r"\bham\b",
]


# These ingredients are recorded for information only.
# Their presence alone does NOT change classification.
INFORMATIONAL_TERMS = [

    # Flavor enhancers
    r"\bmonosodium glutamate\b",
    r"\bmononatrium glutamat\b",
    r"\bmsg\b",

    # Antioxidants
    r"\btocopherol\b",
    r"\btocoferol\b",

    # Natural coloring
    r"\bcaramel\b",
    r"\bkaramel\b",

    # Other informational ingredients
    r"\binosinate\b",
    r"\bguanylate\b",
    r"\bribonucleotide\b",
]


# ==========================================
# REVIEW EXPLANATIONS
# ==========================================

REVIEW_EXPLANATIONS = {

    # Gelatin
    "gelatin": (
        "Sumber gelatin belum diketahui. Gelatin dapat berasal "
        "dari berbagai sumber, termasuk sumber hewani. Asal bahan "
        "dan proses pengolahannya perlu dikonfirmasi."
    ),

    "gelatine": (
        "Sumber gelatine belum diketahui. Bahan ini dapat berasal "
        "dari berbagai sumber, termasuk sumber hewani. Asal bahan "
        "dan proses pengolahannya perlu dikonfirmasi."
    ),

    # Animal fats
    "animal fat": (
        "Lemak hewani belum mencantumkan sumber hewannya. Jenis "
        "hewan dan proses penyembelihannya perlu dikonfirmasi."
    ),

    "animal fats": (
        "Lemak hewani belum mencantumkan sumber hewannya. Jenis "
        "hewan dan proses penyembelihannya perlu dikonfirmasi."
    ),

    "beef fat": (
        "Lemak sapi memerlukan verifikasi mengenai sumber bahan "
        "dan proses penyembelihannya."
    ),

    "bovine fat": (
        "Lemak sapi memerlukan verifikasi mengenai sumber bahan "
        "dan proses penyembelihannya."
    ),

    "chicken fat": (
        "Lemak ayam memerlukan verifikasi mengenai sumber bahan "
        "dan proses penyembelihannya."
    ),

    "poultry fat": (
        "Lemak unggas memerlukan verifikasi mengenai jenis hewan "
        "dan proses penyembelihannya."
    ),

    "animal oil": (
        "Minyak hewani belum mencantumkan sumber hewannya. "
        "Asal bahan dan proses pengolahannya perlu dikonfirmasi."
    ),

    "animal glycerin": (
        "Gliserin ini disebut berasal dari hewan, tetapi sumber "
        "hewannya belum diketahui. Asal dan proses pengolahannya "
        "perlu dikonfirmasi."
    ),

    # Glycerin
    "glycerin": (
        "Gliserin dapat berasal dari sumber nabati maupun hewani. "
        "Asal bahan perlu dikonfirmasi kepada produsen."
    ),

    "glycerol": (
        "Gliserol dapat berasal dari sumber nabati maupun hewani. "
        "Asal bahan perlu dikonfirmasi kepada produsen."
    ),

    # Tallow and shortening
    "tallow": (
        "Tallow merupakan lemak hewani. Sumber hewan dan proses "
        "penyembelihannya perlu dikonfirmasi."
    ),

    "animal shortening": (
        "Shortening ini mengandung lemak hewani. Sumber bahan "
        "dan proses pengolahannya perlu dikonfirmasi."
    ),

    # Indonesian animal ingredients
    "lemak hewani": (
        "Sumber lemak hewani belum diketahui. Jenis hewan dan "
        "proses penyembelihannya perlu dikonfirmasi."
    ),

    "lemak sapi": (
        "Lemak sapi memerlukan verifikasi mengenai sumber bahan "
        "dan proses penyembelihannya."
    ),

    "lemak ayam": (
        "Lemak ayam memerlukan verifikasi mengenai sumber bahan "
        "dan proses penyembelihannya."
    ),

    "minyak hewani": (
        "Sumber minyak hewani belum diketahui. Asal bahan dan "
        "proses pengolahannya perlu dikonfirmasi."
    ),

    # Disodium inosinate / E631
    "disodium inosinate": (
        "Dinatrium inosinat dapat berasal dari sumber yang berbeda, "
        "termasuk sumber hewani atau proses fermentasi. Sumber bahan "
        "perlu dikonfirmasi kepada produsen."
    ),

    "dinatrium inosinat": (
        "Dinatrium inosinat dapat berasal dari sumber yang berbeda, "
        "termasuk sumber hewani atau proses fermentasi. Sumber bahan "
        "perlu dikonfirmasi kepada produsen."
    ),

    "e631": (
        "Bahan tambahan pangan E631 (dinatrium inosinat) memiliki "
        "kemungkinan sumber yang berbeda. Sumber bahan dan proses "
        "produksinya perlu dikonfirmasi kepada produsen."
    ),

    # Disodium guanylate / E627
    "disodium guanylate": (
        "Dinatrium guanilat dapat berasal dari sumber yang berbeda, "
        "termasuk proses fermentasi atau sumber hewani. Asal bahan "
        "perlu dikonfirmasi kepada produsen."
    ),

    "dinatrium guanilat": (
        "Dinatrium guanilat dapat berasal dari sumber yang berbeda, "
        "termasuk proses fermentasi atau sumber hewani. Asal bahan "
        "perlu dikonfirmasi kepada produsen."
    ),

    "e627": (
        "Bahan tambahan pangan E627 (dinatrium guanilat) memiliki "
        "kemungkinan sumber yang berbeda. Sumber bahan dan proses "
        "produksinya perlu dikonfirmasi kepada produsen."
    ),

    # Disodium ribonucleotide / E635
    "disodium ribonucleotide": (
        "Dinatrium ribonukleotida merupakan penguat rasa yang "
        "sumber komponennya perlu dikonfirmasi, terutama terkait "
        "asal inosinat dan guanilat yang digunakan."
    ),

    "dinatrium ribonukleotida": (
        "Dinatrium ribonukleotida merupakan penguat rasa yang "
        "sumber komponennya perlu dikonfirmasi, terutama terkait "
        "asal inosinat dan guanilat yang digunakan."
    ),

    "e635": (
        "Bahan tambahan pangan E635 merupakan campuran penguat rasa "
        "yang sumber komponennya perlu dikonfirmasi kepada produsen."
    ),

    # Ham
    "ham": (
        "Istilah ham belum menjelaskan jenis daging yang digunakan. "
        "Sumber daging dan bahan tambahan perlu diperiksa."
    ),
}


DEFAULT_REVIEW_EXPLANATION = (
    "Sumber atau proses pengolahan bahan ini belum dapat dipastikan. "
    "Informasi lebih lanjut dari produsen diperlukan."
)


REVIEW_RECOMMENDATIONS = [
    "Periksa daftar komposisi dan informasi produk dari produsen.",
    "Konfirmasikan sumber bahan dan proses pengolahannya kepada produsen.",
    "Periksa sertifikat halal melalui lembaga atau kanal resmi yang berwenang."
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

    Exclude clearly specified alternatives such as:
    beef bacon, turkey bacon, vegan bacon,
    vegetarian bacon, and plant-based bacon.
    """

    matches = []

    alternative_context = re.compile(
        r"\b(?:beef|turkey|vegan|vegetarian|plant[- ]based)\s+$"
    )

    for match in re.finditer(r"\bbacon\b", text):

        preceding_text = text[
            max(0, match.start() - 30):match.start()
        ]

        if alternative_context.search(preceding_text):
            continue

        if "bacon" not in matches:
            matches.append("bacon")

    return matches


def find_informational_terms(text):
    return find_matched_terms(
        INFORMATIONAL_TERMS,
        text
    )


# ==========================================
# REVIEW DETAIL BUILDER
# ==========================================

def build_review_details(matched_terms):
    """
    Creates user-facing explanations for each matched ingredient.
    """

    review_details = []

    for term in matched_terms:

        normalized_term = term.lower()

        explanation = REVIEW_EXPLANATIONS.get(
            normalized_term,
            DEFAULT_REVIEW_EXPLANATION
        )

        review_details.append({
            "ingredient": term,
            "reason": explanation
        })

    return review_details


# ==========================================
# FINAL INFERENCE
# ==========================================

def final_inference(text):

    clean_text = sanitize_ingredient_text_v2(text)

    # Detect explicit HARAM indicators
    haram_matches = find_matched_terms(
        HARAM_TERMS,
        clean_text
    )

    haram_matches.extend(
        find_bacon_matches(clean_text)
    )

    # Detect ingredients requiring verification
    review_matches = find_matched_terms(
        REVIEW_TERMS,
        clean_text
    )

    # Detect informational ingredients
    informational_matches = find_informational_terms(
        clean_text
    )

    # --------------------------------------
    # 1. Explicit HARAM indicators
    # --------------------------------------

    if haram_matches:

        return {
            "status": "HARAM",
            "reason": (
                "Explicit prohibited ingredient indicator detected"
            ),
            "matched_terms": haram_matches,
            "informational_terms": informational_matches,
            "decision_source": "rule_based"
        }

    # --------------------------------------
    # 2. Ingredients requiring verification
    # --------------------------------------

    if review_matches:

        return {
            "status": "NEEDS_REVIEW",

            "message": (
                "Status kehalalan produk belum dapat dipastikan. "
                "Diperlukan pemeriksaan lebih lanjut untuk memastikan "
                "apakah produk ini memenuhi persyaratan halal."
            ),

            "reason": (
                "Ingredient source or status requires verification"
            ),

            "matched_terms": review_matches,

            "review_details": build_review_details(
                review_matches
            ),

            "review_note": None,

            "informational_terms": informational_matches,

            "recommendations": REVIEW_RECOMMENDATIONS,

            "decision_source": "rule_based"
        }

    # --------------------------------------
    # 3. No rule-based trigger: use mBERT
    # --------------------------------------

    prediction = predict_lexical_term(clean_text)

    # --------------------------------------
    # 4. mBERT HARAM requires verification
    # --------------------------------------

    if prediction["prediction"] == "HARAM":

        return {
            "status": "NEEDS_REVIEW",

            "message": (
                "Status kehalalan produk belum dapat dipastikan. "
                "Sistem belum menemukan bahan spesifik yang dapat "
                "menjelaskan hasil pemeriksaan. Diperlukan verifikasi "
                "lebih lanjut terhadap keseluruhan komposisi produk."
            ),

            "reason": (
                "Further verification of the overall composition is required"
            ),

            "matched_terms": [],

            "review_details": [],

            "review_note": (
                "Tidak ditemukan bahan spesifik yang dapat "
                "diidentifikasi oleh pemeriksaan berbasis aturan."
            ),

            "informational_terms": informational_matches,

            "recommendations": REVIEW_RECOMMENDATIONS,

            "decision_source": "model_requires_verification"
        }

    # --------------------------------------
    # 5. mBERT HALAL
    # --------------------------------------

    return {
        "status": "HALAL",

        "reason": (
            "No listed prohibited or review ingredient indicator "
            "was detected. This is not a halal certification."
        ),

        "matched_terms": [],

        "informational_terms": informational_matches,

        "confidence": prediction["confidence"],

        "model_prediction": "HALAL",

        "decision_source": "model"
    }


print("Inference module ready!")
