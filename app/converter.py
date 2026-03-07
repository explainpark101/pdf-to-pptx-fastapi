"""PDF to PPTX conversion using DocLayout-YOLO for layout analysis."""

import io
import tempfile
from pathlib import Path
from typing import Callable

import cv2
import fitz
import numpy as np
from doclayout_yolo import YOLOv10

try:
    import pytesseract
except ImportError:
    pytesseract = None
from huggingface_hub import hf_hub_download
from pptx import Presentation
from pptx.util import Inches, Pt
import torch

# 16:9 widescreen slide dimensions (inches)
SLIDE_WIDTH = 13.333
SLIDE_HEIGHT = 7.5

# DPI used for PDF-to-image rendering (for coord conversion to PDF points)
RENDER_DPI = 150


def get_device() -> str:
    """Return best available device: cuda > mps > cpu."""
    if torch.cuda.is_available():
        return "cuda:0"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def pdf_to_images(pdf_bytes: bytes, dpi: int = 150) -> list[tuple[int, bytes]]:
    """Convert PDF to list of (page_num, image_bytes) tuples."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    images = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")
        images.append((page_num + 1, img_bytes))
    doc.close()
    return images


def crop_region(img_arr: np.ndarray, xyxy: tuple[float, float, float, float]) -> bytes:
    """Crop image region (x1,y1,x2,y2) and return as PNG bytes."""
    x1, y1, x2, y2 = map(int, xyxy)
    x1, y1 = max(0, x1), max(0, y1)
    cropped = img_arr[y1:y2, x1:x2]
    _, buf = cv2.imencode(".png", cropped)
    return buf.tobytes()


def _img_to_pdf_rect(
    x1: float, y1: float, x2: float, y2: float, dpi: int = RENDER_DPI, pad: float = 2.0
) -> tuple[float, float, float, float]:
    """Convert image pixel coords to PDF clip rect (points, 72 DPI). Adds padding for edge text."""
    scale = 72 / dpi
    return (
        max(0, x1 * scale - pad),
        max(0, y1 * scale - pad),
        x2 * scale + pad,
        y2 * scale + pad,
    )


def extract_text_from_pdf(
    page: fitz.Page, x1: float, y1: float, x2: float, y2: float
) -> str:
    """Extract text from PDF page region (image coords). Returns stripped text or empty string."""
    clip = _img_to_pdf_rect(x1, y1, x2, y2)
    try:
        text = page.get_text("text", clip=clip)
        return (text or "").strip()
    except Exception:
        return ""


def extract_text_from_image_ocr(img_crop: np.ndarray) -> str:
    """Run OCR on cropped image. Returns stripped text or empty string."""
    if pytesseract is None:
        return ""
    try:
        # pytesseract expects RGB; cv2 uses BGR
        rgb = cv2.cvtColor(img_crop, cv2.COLOR_BGR2RGB)
        text = pytesseract.image_to_string(rgb, lang="kor+eng")
        return (text or "").strip()
    except Exception:
        return ""


def convert_pdf_to_pptx(
    pdf_bytes: bytes,
    model_path: str | None = None,
    progress_callback: Callable[[str, str, int], None] | None = None,
) -> bytes:
    """
    Convert PDF to PPTX with layout elements separated using DocLayout-YOLO.

    Args:
        pdf_bytes: Raw PDF file content.
        model_path: Path to DocLayout-YOLO model. If None, loads from HuggingFace.
        progress_callback: Optional callback(step, message, progress_pct) for progress updates.

    Returns:
        PPTX file as bytes.
    """
    device = get_device()
    if progress_callback:
        progress_callback("init", f"Using device: {device}", 0)

    # Load model
    if model_path:
        model = YOLOv10(model_path)
    else:
        model_file = hf_hub_download(
            repo_id="juliozhao/DocLayout-YOLO-DocStructBench",
            filename="doclayout_yolo_docstructbench_imgsz1024.pt",
        )
        model = YOLOv10(model_file)

    if progress_callback:
        progress_callback("model", "Model loaded", 5)

    pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(pdf_doc)
    if progress_callback:
        progress_callback("pdf", f"Loaded {total_pages} pages", 10)

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_WIDTH)
    prs.slide_height = Inches(SLIDE_HEIGHT)

    blank_layout = prs.slide_layouts[6]  # blank layout

    for idx in range(total_pages):
        page_num = idx + 1
        if progress_callback:
            pct = 10 + int(70 * idx / total_pages)
            progress_callback("page", f"Processing page {page_num}/{total_pages}", pct)

        page = pdf_doc[idx]
        mat = fitz.Matrix(RENDER_DPI / 72, RENDER_DPI / 72)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img_bytes = pix.tobytes("png")

        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            continue

        h, w = img.shape[:2]

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(img_bytes)
            tmp_path = tmp.name

        try:
            det_res = model.predict(
                tmp_path,
                imgsz=1024,
                conf=0.2,
                device=device,
            )
        finally:
            Path(tmp_path).unlink(missing_ok=True)

        if not det_res or len(det_res) == 0:
            # No detections - add full page as single element
            slide = prs.slides.add_slide(blank_layout)
            slide.shapes.add_picture(
                io.BytesIO(img_bytes),
                Inches(0),
                Inches(0),
                width=Inches(SLIDE_WIDTH),
            )
            continue

        result = det_res[0]
        if result.boxes is None or len(result.boxes) == 0:
            slide = prs.slides.add_slide(blank_layout)
            slide.shapes.add_picture(
                io.BytesIO(img_bytes),
                Inches(0),
                Inches(0),
                width=Inches(SLIDE_WIDTH),
            )
            continue

        # Sort by position: top to bottom, then left to right
        boxes_data = result.boxes.data.cpu().numpy()
        sorted_indices = np.lexsort((boxes_data[:, 0], boxes_data[:, 1]))

        slide = prs.slides.add_slide(blank_layout)

        scale_x = SLIDE_WIDTH / w
        scale_y = SLIDE_HEIGHT / h

        for i in sorted_indices:
            row = boxes_data[i]
            x1, y1, x2, y2 = row[:4]

            left_in = x1 * scale_x
            top_in = y1 * scale_y
            width_in = (x2 - x1) * scale_x
            height_in = (y2 - y1) * scale_y

            if width_in < 0.1 or height_in < 0.1:
                continue

            # Try text extraction for every region (PDF first, then OCR)
            text = extract_text_from_pdf(page, x1, y1, x2, y2)
            if not text:
                cropped = img[
                    max(0, int(y1)) : int(y2),
                    max(0, int(x1)) : int(x2),
                ]
                if cropped.size > 0:
                    text = extract_text_from_image_ocr(cropped)
            if text:
                try:
                    txbox = slide.shapes.add_textbox(
                        Inches(left_in),
                        Inches(top_in),
                        Inches(width_in),
                        Inches(height_in),
                    )
                    tf = txbox.text_frame
                    tf.word_wrap = True
                    p = tf.paragraphs[0]
                    p.text = text
                    if p.runs:
                        p.runs[0].font.size = Pt(10)
                    continue
                except Exception:
                    pass

            crop_bytes = crop_region(img, (x1, y1, x2, y2))
            if len(crop_bytes) < 100:
                continue

            try:
                slide.shapes.add_picture(
                    io.BytesIO(crop_bytes),
                    Inches(left_in),
                    Inches(top_in),
                    width=Inches(width_in),
                    height=Inches(height_in),
                )
            except Exception:
                pass

    pdf_doc.close()
    if progress_callback:
        progress_callback("done", "Conversion complete", 100)

    buf = io.BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.read()
