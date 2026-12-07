
# import cv2
# import numpy as np
# from paddleocr import PaddleOCR

# ocr_engine = None


# def load_ocr():
#     global ocr_engine

#     if ocr_engine is None:
#         print("Loading PaddleOCR...")

#         ocr_engine = PaddleOCR(
#             lang="id",
#             use_doc_orientation_classify=False,
#             use_doc_unwarping=False,
#             use_textline_orientation=True,
#             enable_mkldnn=False,
#         )

#         print("PaddleOCR loaded successfully!")


# def extract_ocr_data(image_bytes: bytes) -> dict:
#     """
#     Extract OCR text, bounding boxes, and image dimensions.
#     Bounding boxes are retained for adaptive layout analysis.
#     """
#     global ocr_engine

#     if ocr_engine is None:
#         raise RuntimeError("PaddleOCR has not been loaded.")

#     image_array = np.frombuffer(image_bytes, np.uint8)
#     image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

#     if image is None:
#         raise ValueError("Invalid or unsupported image file.")

#     height, width = image.shape[:2]

#     results = ocr_engine.predict(image)

#     ocr_items = []

#     for result in results:
#         result_data = result.json

#         if isinstance(result_data, dict):
#             result_data = result_data.get("res", result_data)

#         texts = result_data.get("rec_texts", [])
#         polygons = result_data.get("dt_polys", [])

#         for index, text in enumerate(texts):
#             if not text or not text.strip():
#                 continue

#             # Keep the OCR result even if its bounding box is unavailable.
#             polygon = None

#             if index < len(polygons):
#                 polygon = np.asarray(
#                     polygons[index],
#                     dtype=float
#                 ).tolist()

#             ocr_items.append({
#                 "text": text.strip(),
#                 "bbox": polygon,
#             })

#     if not ocr_items:
#         raise ValueError(
#             "No text detected. Please upload a clearer product image."
#         )

#     return {
#         "items": ocr_items,
#         "image_width": width,
#         "image_height": height,
#     }


# def extract_text_from_image(image_bytes: bytes) -> str:
#     """
#     Backward-compatible function.
#     Returns OCR text in the original string format.
#     """
#     ocr_data = extract_ocr_data(image_bytes)

#     return "\n".join(
#         item["text"]
#         for item in ocr_data["items"]
#     )

import time

import cv2
import numpy as np
from paddleocr import PaddleOCR


ocr_engine = None


def load_ocr():
    """
    Load PaddleOCR once and reuse the engine.
    """
    global ocr_engine

    if ocr_engine is None:
        print("Loading optimized PaddleOCR...")

        start_time = time.perf_counter()

        ocr_engine = PaddleOCR(
            lang="id",

            # Disable unnecessary helper models
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,

            # Enable CPU acceleration
            enable_mkldnn=True,
            cpu_threads=2,
        )

        elapsed = time.perf_counter() - start_time

        print(f"PaddleOCR loaded successfully in {elapsed:.2f}s")


def extract_ocr_data(image_bytes: bytes) -> dict:
    """
    Extract OCR text, bounding boxes, and image dimensions.
    """

    global ocr_engine

    if ocr_engine is None:
        raise RuntimeError("PaddleOCR has not been loaded.")

    total_start = time.perf_counter()

    # 1. Decode image
    decode_start = time.perf_counter()

    image_array = np.frombuffer(image_bytes, np.uint8)
    image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

    if image is None:
        raise ValueError("Invalid or unsupported image file.")

    height, width = image.shape[:2]

    decode_time = time.perf_counter() - decode_start

    # 2. OCR inference
    ocr_start = time.perf_counter()

    results = ocr_engine.predict(image)

    ocr_time = time.perf_counter() - ocr_start

    # 3. Parse OCR results
    parse_start = time.perf_counter()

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

    parse_time = time.perf_counter() - parse_start
    total_time = time.perf_counter() - total_start

    if not ocr_items:
        raise ValueError(
            "No text detected. Please upload a clearer product image."
        )

    # Performance diagnostics
    print("\n========== OCR PERFORMANCE ==========")
    print(f"Image dimensions : {width} x {height}")
    print(f"Image decoding   : {decode_time:.2f}s")
    print(f"OCR inference    : {ocr_time:.2f}s")
    print(f"Result parsing   : {parse_time:.2f}s")
    print(f"Total OCR time   : {total_time:.2f}s")
    print(f"Detected lines   : {len(ocr_items)}")
    print("=====================================\n")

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
