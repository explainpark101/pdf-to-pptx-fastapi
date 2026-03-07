"""PDF to PPTX conversion using DocLayout-YOLO for layout analysis."""

import io
import tempfile
from pathlib import Path
from typing import Callable

import cv2
import fitz
import numpy as np
from doclayout_yolo import YOLOv10
from huggingface_hub import hf_hub_download
from pptx import Presentation
from pptx.util import Inches
import torch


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

    # PDF to images
    images = pdf_to_images(pdf_bytes)
    total_pages = len(images)
    if progress_callback:
        progress_callback("pdf", f"Converted {total_pages} pages to images", 10)

    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]  # blank layout

    for idx, (page_num, img_bytes) in enumerate(images):
        if progress_callback:
            pct = 10 + int(70 * idx / total_pages)
            progress_callback("page", f"Processing page {page_num}/{total_pages}", pct)

        # Decode image
        nparr = np.frombuffer(img_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            continue

        h, w = img.shape[:2]

        # Save temp image for YOLO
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
            pic = slide.shapes.add_picture(
                io.BytesIO(img_bytes),
                Inches(0),
                Inches(0),
                width=Inches(10),
            )
            continue

        result = det_res[0]
        if result.boxes is None or len(result.boxes) == 0:
            slide = prs.slides.add_slide(blank_layout)
            pic = slide.shapes.add_picture(
                io.BytesIO(img_bytes),
                Inches(0),
                Inches(0),
                width=Inches(10),
            )
            continue

        # Sort by position: top to bottom, then left to right
        boxes_data = result.boxes.data.cpu().numpy()
        sorted_indices = np.lexsort((boxes_data[:, 0], boxes_data[:, 1]))

        slide = prs.slides.add_slide(blank_layout)

        scale_x = 10 / w
        scale_y = 7.5 / h

        for i in sorted_indices:
            row = boxes_data[i]
            x1, y1, x2, y2 = row[:4]
            crop_bytes = crop_region(img, (x1, y1, x2, y2))
            if len(crop_bytes) < 100:
                continue

            left_in = x1 * scale_x
            top_in = y1 * scale_y
            width_in = (x2 - x1) * scale_x
            height_in = (y2 - y1) * scale_y

            if width_in < 0.1 or height_in < 0.1:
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

    if progress_callback:
        progress_callback("done", "Conversion complete", 100)

    buf = io.BytesIO()
    prs.save(buf)
    buf.seek(0)
    return buf.read()
