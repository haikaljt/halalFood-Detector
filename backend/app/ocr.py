
import cv2
import numpy as np
from paddleocr import PaddleOCR

ocr_engine = None


def load_ocr():
    global ocr_engine

    if ocr_engine is None:
        print("Loading PaddleOCR...")

        ocr_engine = PaddleOCR(
            lang="id",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=True,
            enable_mkldnn=False,
        )

        print("PaddleOCR loaded successfully!")


def extract_ocr_data(image_bytes: bytes) -> dict:
    """
    Extract OCR text, bounding boxes, and image dimensions.
    Bounding boxes are retained for adaptive layout analysis.
    """
    global ocr_engine

    if ocr_engine is None:
        raise RuntimeError("PaddleOCR has not been loaded.")

    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid or unsupported image file.")

    height, width = image.shape[:2]

    results = ocr_engine.predict(image)

    ocr_items = []

    for result in results:
        result_data = result.json

        if isinstance(result_data, dict):
            result_data = result_data.get("res", result_data)

        texts = result_data.get("rec_texts", [])
        polygons = result_data.get("dt_polys", [])

        for index, text in enumerate(texts):
            if not text or not text.strip():
                continue

            # Keep the OCR result even if its bounding box is unavailable.
            polygon = None

            if index < len(polygons):
                polygon = np.asarray(
                    polygons[index],
                    dtype=float
                ).tolist()

            ocr_items.append({
                "text": text.strip(),
                "bbox": polygon,
            })

    if not ocr_items:
        raise ValueError(
            "No text detected. Please upload a clearer product image."
        )

    return {
        "items": ocr_items,
        "image_width": width,
        "image_height": height,
    }


def extract_text_from_image(image_bytes: bytes) -> str:
    """
    Backward-compatible function.
    Returns OCR text in the original string format.
    """
    ocr_data = extract_ocr_data(image_bytes)

    return "\n".join(
        item["text"]
        for item in ocr_data["items"]
    )
