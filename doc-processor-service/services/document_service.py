import os
from pathlib import Path
from io import BytesIO

import pymupdf
import re
import statistics
import httpx

from pypdf import PdfReader
import logging
logger = logging.getLogger("doc-processor")

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"


def get_lesson_titles_by_page(filename):
    logger.info("Starting lesson-title detection for PDF")    
    lesson_titles = []

    current_lesson_title = None

    with pymupdf.open(filename) as pdf:

        for page_number, page in enumerate(pdf, start=1):

            data = page.get_text("dict")

            lines = []

            # Step 1: Collect text and formatting information
            for block in data["blocks"]:

                if "lines" not in block:
                    continue

                for line in block["lines"]:

                    spans = line["spans"]

                    text = "".join(
                        span["text"] for span in spans
                    ).strip()

                    if not text:
                        continue

                    lines.append({
                        "text": text,
                        "x": line["bbox"][0],
                        "x1": line["bbox"][2],
                        "y": line["bbox"][1],
                        "bottom": line["bbox"][3],
                        "size": max(
                            span["size"] for span in spans
                        ),
                        "font": " ".join(
                            span["font"] for span in spans
                        ).lower()
                    })

            # Step 2: Calculate normal body font size
            font_sizes = [
                line["size"]
                for line in lines
                if line["size"] < 15
            ]

            body_font_size = (
                statistics.median(font_sizes)
                if font_sizes else 10
            )

            detected_title = None

            # Step 3: Detect special layout:
            # U N I T
            #     5       MOTION OF SYSTEM OF
            #             PARTICLES AND RIGID BODIES

            for unit_line in lines:

                normalized_unit = re.sub(
                    r"\s+",
                    "",
                    unit_line["text"]
                ).upper()

                if normalized_unit != "UNIT":
                    continue

                if unit_line["size"] < 16:
                    continue

                if unit_line["y"] > 200:
                    continue

                if "bold" not in unit_line["font"]:
                    continue

                # Find the separate unit number
                for number_line in lines:

                    if not re.fullmatch(
                        r"\d{1,2}",
                        number_line["text"]
                    ):
                        continue

                    if number_line["size"] < 25:
                        continue

                    if abs(
                        number_line["y"] - unit_line["y"]
                    ) > 50:
                        continue

                    # Find title lines beside the unit number
                    title_lines = []

                    for candidate in lines:

                        if candidate["size"] < 16:
                            continue

                        if candidate["x"] <= number_line["x1"]:
                            continue

                        if candidate["y"] >= number_line["bottom"]:
                            continue

                        if candidate["bottom"] <= unit_line["y"]:
                            continue

                        words = re.findall(
                            r"[A-Za-z][A-Za-z'-]*",
                            candidate["text"]
                        )

                        if words:
                            title_lines.append(candidate)

                    if title_lines:

                        title_lines.sort(
                            key=lambda item: item["y"]
                        )

                        detected_title = " ".join(
                            item["text"]
                            for item in title_lines
                        )

                        break

                if detected_title:
                    break

            # Step 4: Detect normal UNIT 1 / UNIT 2 layouts
            if not detected_title:

                for index, line in enumerate(lines):

                    match = re.match(
                        r"^\s*UNIT\s*(\d+)\b(.*)$",
                        line["text"],
                        re.IGNORECASE
                    )

                    if not match:
                        continue

                    # Ignore paragraph references and footers
                    if line["y"] > 200:
                        continue

                    if line["size"] <= body_font_size + 2:
                        continue

                    if "bold" not in line["font"]:
                        continue

                    # Check whether title is on the same line
                    same_line_title = match.group(2).strip()

                    words = re.findall(
                        r"[A-Za-z][A-Za-z'-]*",
                        same_line_title
                    )

                    if len(words) >= 3:
                        detected_title = same_line_title
                        break

                    # Search for a separate title below
                    candidates = []

                    for next_line in lines[index + 1:]:

                        vertical_distance = (
                            next_line["y"] - line["bottom"]
                        )

                        if vertical_distance < 0:
                            continue

                        if vertical_distance > 150:
                            break

                        if next_line["y"] > 300:
                            continue

                        if "bold" not in next_line["font"]:
                            continue

                        if next_line["size"] <= body_font_size + 2:
                            continue

                        words = re.findall(
                            r"[A-Za-z][A-Za-z'-]*",
                            next_line["text"]
                        )

                        if len(words) >= 3:
                            candidates.append(next_line)

                    if candidates:

                        title_line = min(
                            candidates,
                            key=lambda item: item["y"]
                        )

                        detected_title = title_line["text"]
                        break

            # Step 5: Update the current lesson title
            if detected_title:

                current_lesson_title = detected_title.strip()

            # Step 6: Assign title to the current page
            lesson_titles.append(current_lesson_title)

            logger.debug(
    "Lesson title detected | Page: %s | Title: %s",
    page_number,
    current_lesson_title or "Not identified"
)

    return lesson_titles




def get_printed_page_numbers_by_page(filename):
    """
    Detect printed page numbers from the bottom footer area.

    Returns one value per physical PDF page.
    Uncertain or missing numbers are returned as None.
    """
    logger.info("Starting printed-page-number detection")

    printed_numbers = []

    with pymupdf.open(filename) as pdf:
        for physical_page_number, page in enumerate(pdf, start=1):
            page_height = page.rect.height
            data = page.get_text("dict")

            candidates = []

            for block in data.get("blocks", []):
                if "lines" not in block:
                    continue

                for line in block["lines"]:
                    spans = line.get("spans", [])
                    line_text = "".join(
                        span.get("text", "")
                        for span in spans
                    ).strip()

                    if not line_text:
                        continue

                    y_top = line["bbox"][1]

                    # Only inspect the bottom 12% of the page.
                    # This avoids chapter/unit numbers in page headers
                    # and ordinary numbers in the main page content.
                    if y_top < page_height * 0.88:
                        continue

                    normalized = re.sub(r"\s+", " ", line_text).strip()

                    match = re.search(
                        r"(?<![A-Za-z0-9])"
                        r"([0-9]{1,4}|[IVXLCDM]{1,12})\s*$",
                        normalized,
                        re.IGNORECASE
                    )

                    if not match:
                        continue

                    number = match.group(1)

                    # Avoid mistaking chapter/unit/lesson labels
                    # for printed page numbers.
                    prefix = normalized[:match.start()].strip()
                    if re.search(
                        r"\b(chapter|unit|lesson)\s*$",
                        prefix,
                        re.IGNORECASE
                    ):
                        continue

                    # A standalone footer number or a number following
                    # footer text is acceptable.
                    candidates.append({
                        "number": number.upper(),
                        "y": y_top,
                        "text": normalized
                    })

            if not candidates:
                printed_numbers.append(None)
                continue

            # Prefer the lowest matching footer line.
            candidates.sort(key=lambda item: item["y"], reverse=True)
            selected = candidates[0]

            printed_numbers.append(selected["number"])

            logger.debug(
                "Printed page detected | PDF page: %d | Printed page: %s | Footer: %s",
                physical_page_number,
                selected["number"],
                selected["text"]
            )

    logger.info(
        "Printed-page detection completed | PDF pages: %d | Detected: %d",
        len(printed_numbers),
        sum(number is not None for number in printed_numbers)
    )

    return printed_numbers


# --------------------------------------------------
# SEND EXTRACTED PDF PAGES TO RAG SERVICE
# --------------------------------------------------

def process_document(file_bytes, filename, user_id, authorization, collection_id):
    logger.info("Starting PDF processing | Filename: %s | Size: %s bytes", filename, len(file_bytes))
    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    safe_filename = Path(filename).name

    # Save the original PDF in Document Processor.
    # The PDF is not deleted after ingestion.
    # The document ID is assigned by RAG Service.
    temporary_id = __import__("uuid").uuid4()
    stored_filename = f"{temporary_id}_{safe_filename}"
    file_path = UPLOAD_DIR / stored_filename

    with open(file_path, "wb") as pdf_file:
        pdf_file.write(file_bytes)

    logger.info("Original PDF saved successfully")
    
    reader = PdfReader(BytesIO(file_bytes))

    total_pages = len(reader.pages)
    logger.info("PDF page count: %s", total_pages)
    
    if total_pages == 0:
        logger.warning("PDF contains no pages")
        raise ValueError("The PDF contains no pages.")

    # Keep the existing lesson-title detection algorithm.
    lesson_titles = get_lesson_titles_by_page(file_path)
    logger.info("Lesson-title detection completed for uploaded PDF")

    # Detect printed textbook page numbers independently of PDF page numbers.
    printed_page_numbers = get_printed_page_numbers_by_page(file_path)

    if len(printed_page_numbers) != total_pages:
        raise ValueError(
            "Printed-page detection returned an unexpected number of pages."
        )

    pages = []
    has_readable_text = False

    for page_number, page in enumerate(reader.pages, start=1):

        page_text = (page.extract_text() or "").strip()

        if page_text:
            has_readable_text = True

        lesson_title = (
            lesson_titles[page_number - 1]
            if page_number <= len(lesson_titles)
            else None
        )

        # Include blank pages so RAG receives every page number.
        pages.append({
            "page_number": page_number,
            "printed_page_number": printed_page_numbers[page_number - 1],
            "lesson_title": lesson_title,
            "page_text": page_text
        })

    if not has_readable_text:
        logger.warning("PDF contains no readable text")
        raise ValueError(
            "No readable text was found in this PDF."
        )

    first_lesson_title = next(
        (
            title
            for title in lesson_titles
            if title
        ),
        "Not identified"
    )

    rag_service_url = os.getenv(
        "RAG_SERVICE_URL",
        "http://localhost:8002"
    ).rstrip("/")

    headers = {
        "Authorization": authorization
    }

    timeout = httpx.Timeout(120.0, connect=15.0)

    try:
        
        with httpx.Client(timeout=timeout) as client:
            logger.info("Sending ingestion job request to RAG Search Service")
            # 1. Create an ingestion job in RAG Service.
            create_response = client.post(
                f"{rag_service_url}/ingestion/jobs",
                json={
                    "filename": safe_filename,
                    "total_pages": total_pages,
                    "collection_id": str(collection_id)
                },
                headers=headers
            )

            create_response.raise_for_status()
            job = create_response.json()

            job_id = job["job_id"]
            logger.info("RAG ingestion job created successfully | Job ID: %s", job_id)
            document_id = job["document_id"]

            # 2. Send pages in batches of 10.
            batch_size = 10

            for start in range(0, len(pages), batch_size):

                batch = pages[start:start + batch_size]

                batch_response = client.post(
                    f"{rag_service_url}/ingestion/jobs/{job_id}/pages",
                    json={"pages": batch},
                    headers=headers
                )

                batch_response.raise_for_status()
                logger.info("Page batch sent to RAG Service | First page: %s | Last page: %s", batch[0]["page_number"], batch[-1]["page_number"])
                

            # 3. Tell RAG Service that all pages were uploaded.
            complete_response = client.post(
                f"{rag_service_url}/ingestion/jobs/{job_id}/complete",
                headers=headers
            )
            logger.info("All PDF pages submitted successfully | Job ID: %s", job_id)
            complete_response.raise_for_status()

    except httpx.HTTPStatusError as error:
        logger.error(
            "RAG Service returned an error:",
            error.response.status_code
        )
        raise ValueError(
            "RAG Service could not accept the PDF pages. "
            "Please check that RAG Service is running."
        )

    except httpx.RequestError:
        logger.exception("Unable to connect to RAG Search Service")
        raise ValueError(
            "Unable to connect to RAG Service. "
            "Please check that it is running on port 8002."
        )

    logger.info("Document ID: %s", document_id)
    logger.info("Job ID: %s", job_id)
    logger.info("Filename: %s", safe_filename)
    logger.info("Lesson title: %s", first_lesson_title)
    logger.info("Total pages: %s", total_pages)
    logger.info("Status: queued")

    return {
        "document_id": document_id,
        "job_id": job_id,
        "filename": safe_filename,
        "lesson_title": first_lesson_title,
        "total_pages": total_pages,
        "total_chunks": 0,
        "status": "queued"
    }
