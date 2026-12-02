
import re
from statistics import median
from difflib import SequenceMatcher


# ==========================================
# INGREDIENT HEADING CONFIGURATION
# ==========================================

INGREDIENT_HEADINGS = [
    r"\bingredients?\b",
    r"\bingredient\s+composition\b",
    r"\bkomposisi\s+bahan\b",
    r"\bkomposisi\b",
    r"\bkomposisinya\b",
    r"\bbahan-bahan\b",
    r"\bdaftar\s+bahan\b",
]

FUZZY_HEADING_CANDIDATES = [
    "komposisi",
    "ingredient",
    "ingredients",
    "bahan-bahan",
]

FUZZY_HEADING_THRESHOLD = 0.82


# ==========================================
# SECTION STOP CONFIGURATION
# ==========================================

NEXT_SECTION_HEADINGS = [
    r"\bnutrition facts\b",
    r"\bnutrition information\b",
    r"\binformasi nilai gizi\b",
    r"\bnilai gizi\b",
    r"\bserving size\b",
    r"\bdirections\b",
    r"\bpetunjuk penggunaan\b",
    r"\bstorage\b",
    r"\bcara penyimpanan\b",
    r"\bmanufactured by\b",
    r"\bmanufactured in\b",
    r"\bdiproduksi oleh\b",
    r"\bdistributed by\b",
    r"\bdipasarkan oleh\b",
    r"\bmade in\b",
]

HEADING_PATTERN = re.compile(
    "|".join(INGREDIENT_HEADINGS),
    re.IGNORECASE,
)

STOP_PATTERN = re.compile(
    "|".join(NEXT_SECTION_HEADINGS),
    re.IGNORECASE,
)

# Allergen declaration, usually printed after ingredients.
ALLERGEN_PATTERN = re.compile(
    r"^\s*CONTAINS\s+(WHEAT|SOY|MILK|PEANUT|EGG|FISH)\b",
    re.IGNORECASE,
)


# ==========================================
# HEADING DETECTION
# ==========================================

def is_fuzzy_heading(text):
    """
    Detect slightly misrecognized ingredient headings.

    Fuzzy matching is limited to the first word.
    It does not modify the original OCR text.
    """

    match = re.match(
        r"^\s*([a-zA-ZÀ-ÿ-]+)",
        text.lower()
    )

    if not match:
        return False

    first_word = match.group(1).strip("-")

    if len(first_word) < 7:
        return False

    similarity = max(
        SequenceMatcher(
            None,
            first_word,
            candidate
        ).ratio()
        for candidate in FUZZY_HEADING_CANDIDATES
    )

    return similarity >= FUZZY_HEADING_THRESHOLD


def is_ingredient_heading(text):
    """
    Check exact and fuzzy ingredient headings.
    """

    if HEADING_PATTERN.search(text):
        return True

    return is_fuzzy_heading(text)


def remove_ingredient_heading(text):
    """
    Remove exact or fuzzy ingredient heading
    from the beginning of OCR text.
    """

    match = HEADING_PATTERN.match(text)

    if match:
        return text[match.end():].strip(" :.-")

    if is_fuzzy_heading(text):
        match = re.match(
            r"^\s*[a-zA-ZÀ-ÿ-]+",
            text
        )

        if match:
            return text[match.end():].strip(" :.-")

    return text.strip(" :.-")


# ==========================================
# OCR BOUNDING BOX PROCESSING
# ==========================================

def get_bbox_position(item):
    """
    Calculate OCR bounding box position.
    """

    bbox = item.get("bbox")

    if not bbox or len(bbox) < 4:
        return None

    try:
        xs = [
            float(point[0])
            for point in bbox
        ]

        ys = [
            float(point[1])
            for point in bbox
        ]

        return {
            "left": min(xs),
            "right": max(xs),
            "top": min(ys),
            "bottom": max(ys),
            "center_x": sum(xs) / len(xs),
            "center_y": sum(ys) / len(ys),
            "box_height": max(ys) - min(ys),
        }

    except (TypeError, ValueError, IndexError):
        return None


# ==========================================
# OCR READING ORDER
# ==========================================

def sort_reading_order(items):
    """
    Group OCR items into visual rows using vertical
    bounding-box overlap.

    Sort each row from left to right,
    then rows from top to bottom.
    """

    if not items:
        return []

    heights = [
        item["box_height"]
        for item in items
        if item["box_height"] > 0
    ]

    typical_height = median(heights) if heights else 20

    MIN_OVERLAP_RATIO = 0.35
    CENTER_TOLERANCE = typical_height * 0.30

    sorted_items = sorted(
        items,
        key=lambda item: (
            item["center_y"],
            item["left"]
        )
    )

    rows = []

    for item in sorted_items:

        best_row = None
        best_score = 0

        for row in rows:

            row_top = median(
                member["top"]
                for member in row
            )

            row_bottom = median(
                member["bottom"]
                for member in row
            )

            row_center = median(
                member["center_y"]
                for member in row
            )

            overlap = max(
                0,
                min(item["bottom"], row_bottom)
                - max(item["top"], row_top)
            )

            min_height = min(
                item["box_height"],
                row_bottom - row_top
            )

            overlap_ratio = (
                overlap / min_height
                if min_height > 0
                else 0
            )

            center_distance = abs(
                item["center_y"] - row_center
            )

            if (
                overlap_ratio >= MIN_OVERLAP_RATIO
                or center_distance <= CENTER_TOLERANCE
            ):

                score = max(
                    overlap_ratio,
                    1 - (
                        center_distance /
                        max(CENTER_TOLERANCE, 1)
                    )
                )

                if score > best_score:
                    best_score = score
                    best_row = row

        if best_row is not None:
            best_row.append(item)

        else:
            rows.append([item])

    # Sort each row from left to right.
    rows = [
        sorted(
            row,
            key=lambda item: item["left"]
        )
        for row in rows
    ]

    # Sort rows from top to bottom.
    rows.sort(
        key=lambda row: median(
            item["center_y"]
            for item in row
        )
    )

    return [
        item
        for row in rows
        for item in row
    ]


# ==========================================
# ADAPTIVE INGREDIENT EXTRACTION
# ==========================================

def extract_adaptive(ocr_data):
    """
    Adaptive ingredient extraction using OCR bounding boxes.
    Supports single-column and multi-column labels.
    """

    items = ocr_data.get("items", [])
    image_width = ocr_data.get("image_width")
    image_height = ocr_data.get("image_height")

    if not items or not image_width or not image_height:
        raise ValueError("Invalid OCR layout data.")

    positioned_items = []

    for item in items:

        text = item.get("text", "").strip()
        position = get_bbox_position(item)

        if text and position is not None:

            positioned_items.append({
                "text": text,
                **position,
            })

    if not positioned_items:
        raise ValueError(
            "No valid OCR bounding boxes found."
        )

    # 1. Find ingredient heading.
    heading_item = next(
        (
            item for item in positioned_items
            if is_ingredient_heading(item["text"])
        ),
        None,
    )

    if heading_item is None:
        raise ValueError(
            "Ingredient composition section was not found."
        )

    # 2. Find the first ingredient item below heading.
    items_below = [
        item for item in positioned_items
        if item["center_y"] > heading_item["center_y"]
        and item is not heading_item
    ]

    max_vertical_gap = image_height * 0.06

    first_line_candidates = [
        item for item in items_below
        if (
            item["top"] - heading_item["bottom"]
            <= max_vertical_gap
        )
        and (
            item["center_x"] > heading_item["left"]
        )
    ]

    if not first_line_candidates:
        raise ValueError(
            "Could not identify the first ingredient line."
        )

    first_line = min(
        first_line_candidates,
        key=lambda item: (
            item["center_y"] - heading_item["center_y"]
        ) + (
            abs(
                item["center_x"] - heading_item["center_x"]
            ) * 0.15
        ),
    )

    # 3. Detect possible column boundary.
    centers = sorted(
        set(
            item["center_x"]
            for item in positioned_items
        )
    )

    gaps = [
        (
            centers[i + 1] - centers[i],
            centers[i],
            centers[i + 1]
        )
        for i in range(len(centers) - 1)
    ]

    column_split = None

    if gaps:

        largest_gap, left_center, right_center = max(
            gaps,
            key=lambda gap: gap[0]
        )

        if largest_gap >= image_width * 0.08:

            candidate_split = (
                left_center + right_center
            ) / 2

            heading_side = (
                heading_item["center_x"] < candidate_split
            )

            first_line_side = (
                first_line["center_x"] < candidate_split
            )

            if heading_side == first_line_side:
                column_split = candidate_split

    # 4. Select the column containing ingredients.
    if column_split is not None:

        if first_line["center_x"] < column_split:

            same_column = [
                item for item in positioned_items
                if item["center_x"] < column_split
            ]

        else:

            same_column = [
                item for item in positioned_items
                if item["center_x"] >= column_split
            ]

    else:
        same_column = positioned_items

    # 5. Restore visual reading order.
    same_column = sort_reading_order(
        same_column
    )

    # 6. Extract ingredient composition.
    extracted_lines = []
    heading_found = False

    for item in same_column:

        text = item["text"]

        if not heading_found:

            if item is heading_item:

                heading_found = True

                remaining_text = remove_ingredient_heading(
                    text
                )

                if remaining_text:
                    extracted_lines.append(
                        remaining_text
                    )

            continue

        # Stop at allergen declaration.
        if ALLERGEN_PATTERN.search(text):
            break

        # Stop at the next section.
        if STOP_PATTERN.search(text):
            break

        extracted_lines.append(text)

    composition = " ".join(extracted_lines)

    composition = re.sub(
        r"\s+",
        " ",
        composition
    ).strip()

    if not composition:
        raise ValueError(
            "Ingredient composition could not be extracted."
        )

    return composition


# ==========================================
# MAIN EXTRACTION INTERFACE
# ==========================================

def extract_ingredient_section(ocr_data) -> str:
    """
    Main ingredient extraction function.

    Supports:
    - Adaptive OCR dictionary with bounding boxes.
    - Legacy plain OCR text.
    """

    if isinstance(ocr_data, dict):
        return extract_adaptive(ocr_data)

    if isinstance(ocr_data, str):
        return extract_legacy(ocr_data)

    raise ValueError(
        "Unsupported OCR data format."
    )


# ==========================================
# LEGACY TEXT EXTRACTION
# ==========================================

def extract_legacy(ocr_text: str) -> str:
    """
    Original line-based extraction for backward compatibility.
    """

    if not ocr_text.strip():
        raise ValueError(
            "OCR text is empty."
        )

    lines = [
        line.strip()
        for line in ocr_text.splitlines()
        if line.strip()
    ]

    heading_index = next(
        (
            index for index, line in enumerate(lines)
            if is_ingredient_heading(line)
        ),
        None,
    )

    if heading_index is None:
        raise ValueError(
            "Ingredient composition section was not found."
        )

    extracted_lines = []

    for index in range(
        heading_index,
        len(lines)
    ):

        line = lines[index]

        if index > heading_index:

            if ALLERGEN_PATTERN.search(line):
                break

            if STOP_PATTERN.search(line):
                break

        extracted_lines.append(line)

    composition = " ".join(
        extracted_lines
    )

    composition = remove_ingredient_heading(
        composition
    )

    if not composition:
        raise ValueError(
            "Ingredient composition could not be extracted."
        )

    return composition
