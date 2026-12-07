
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.inference import load_model, final_inference
from app.ocr import load_ocr, extract_ocr_data
from app.ingredient_extractor import extract_ingredient_section


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="Halal Food Detector API",
    description=(
        "Ingredient composition classification using "
        "PaddleOCR, mBERT, and rule-based inference."
    ),
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "mbert_final_model"

MAX_IMAGE_SIZE = 10 * 1024 * 1024


# ==========================================
# REQUEST SCHEMA
# ==========================================

class IngredientRequest(BaseModel):
    ingredients: str = Field(
        min_length=1,
        max_length=10000,
        description="Ingredient composition text"
    )


# ==========================================
# MODEL STARTUP
# ==========================================

@app.on_event("startup")
def startup_event():
    load_model(MODEL_PATH)
    load_ocr()


# ==========================================
# RESPONSE FORMATTER
# ==========================================

def format_prediction_response(result):
    """
    Standardizes prediction output for frontend consumption.
    """

    return {
        "status": result["status"],
        "reason": result.get("reason"),
        "message": result.get("message"),
        "matchedTerms": result.get("matched_terms", []),
        "reviewDetails": result.get("review_details", []),
        "reviewNote": result.get("review_note"),
        "recommendations": result.get("recommendations", []),
        "informationalTerms": result.get("informational_terms", []),
        "confidence": result.get("confidence"),
        "decisionSource": result.get("decision_source")
    }


# ==========================================
# HOME ENDPOINT
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Halal Food Detector API",
        "status": "running"
    }


# ==========================================
# TEXT PREDICTION ENDPOINT
# ==========================================

@app.post("/predict")
def predict(request: IngredientRequest):
    try:
        result = final_inference(request.ingredients)

        return {
            "input": request.ingredients,
            **format_prediction_response(result)
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An error occurred during ingredient classification."
        )


# ==========================================
# IMAGE ANALYSIS ENDPOINT
# ==========================================

@app.post("/api/analyze")
async def analyze_image(file: UploadFile = File(...)):

    allowed_types = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ]

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG, and WEBP images are supported."
        )

    try:
        # Step 1: Read uploaded image
        image_bytes = await file.read()

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        if len(image_bytes) > MAX_IMAGE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image size must not exceed 10 MB."
            )

        # Step 2: Extract OCR text and bounding boxes
        ocr_data = await run_in_threadpool(
            extract_ocr_data,
            image_bytes
        )

        # Step 3: Preserve raw OCR text for frontend display
        ocr_text = "\n".join(
            item["text"]
            for item in ocr_data["items"]
        )

        # Step 4: Extract ingredient composition
        ingredients_text = extract_ingredient_section(
            ocr_data
        )

        if not ingredients_text or not ingredients_text.strip():
            raise HTTPException(
                status_code=422,
                detail="Ingredient composition could not be extracted from the image."
            )

        # Step 5: Classify ingredient composition
        prediction = await run_in_threadpool(
            final_inference,
            ingredients_text
        )

        # Step 6: Return analysis result
        return {
            "productName": file.filename or "Scanned Product",
            **format_prediction_response(prediction),
            "extractedText": ocr_text,
            "analyzedText": ingredients_text,
            "isDemo": False
        }

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An error occurred during image analysis."
        )

    finally:
        await file.close()
