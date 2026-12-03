import base64
from dataclasses import dataclass
from io import BytesIO
from PIL import Image, ImageEnhance, ImageOps, UnidentifiedImageError

from app.config import get_settings

SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}
SUPPORTED_MIME_TYPES = {
    "image/jpeg": "JPEG",
    "image/jpg": "JPEG",
    "image/png": "PNG",
    "image/webp": "WEBP",
}


class ImageValidationError(ValueError):
    """Raised when an uploaded image fails type, size, or integrity validation."""


@dataclass
class ProcessedImage:
    original_bytes: bytes
    enhanced_bytes: bytes
    mime_type: str
    width: int
    height: int
    preview_data_url: str


def validate_and_preprocess_image(
    raw_bytes: bytes,
    content_type: str | None = None,
    filename: str | None = None,
    enhance_for_ocr: bool = True,
) -> ProcessedImage:
    settings = get_settings()

    if not raw_bytes:
        raise ImageValidationError("Uploaded file is empty.")

    if len(raw_bytes) > settings.max_image_bytes:
        raise ImageValidationError(
            f"Image exceeds maximum allowed size of {settings.max_image_size_mb} MB."
        )

    if content_type:
        normalized_ct = content_type.split(";")[0].strip().lower()
        if normalized_ct not in SUPPORTED_MIME_TYPES:
            raise ImageValidationError(
                "Unsupported file type. Please upload a JPEG, PNG, or WEBP image."
            )

    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            img.verify()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError(
            f"Invalid or corrupted image file{f' ({filename})' if filename else ''}. "
            "Please upload a valid JPEG, PNG, or WEBP photograph."
        ) from exc

    with Image.open(BytesIO(raw_bytes)) as img:
        img_format = (img.format or "").upper()
        if img_format not in SUPPORTED_FORMATS:
            raise ImageValidationError(
                f"Unsupported image format '{img_format}'. Supported formats: JPEG, PNG, WEBP."
            )

        # Normalize EXIF orientation from phone cameras and convert to RGB
        normalized = ImageOps.exif_transpose(img).convert("RGB")
        width, height = normalized.size

        if width < 16 or height < 16:
            raise ImageValidationError("Image resolution is too small to read mathematics clearly.")

        # Build clean preview thumbnail for UI display
        preview_img = normalized.copy()
        preview_img.thumbnail((960, 960), Image.Resampling.LANCZOS)
        preview_buf = BytesIO()
        preview_img.save(preview_buf, format="JPEG", quality=85)
        preview_b64 = base64.b64encode(preview_buf.getvalue()).decode("ascii")
        preview_data_url = f"data:image/jpeg;base64,{preview_b64}"

        # Enhance image contrast/sharpness for handwritten OCR if requested
        working = normalized.copy()
        if max(working.size) > 2048:
            working.thumbnail((2048, 2048), Image.Resampling.LANCZOS)

        if enhance_for_ocr:
            working = ImageOps.autocontrast(working, cutoff=1)
            working = ImageEnhance.Contrast(working).enhance(1.25)
            working = ImageEnhance.Sharpness(working).enhance(1.3)

        enhanced_buf = BytesIO()
        working.save(enhanced_buf, format="PNG")

        mime = f"image/{img_format.lower()}"
        return ProcessedImage(
            original_bytes=raw_bytes,
            enhanced_bytes=enhanced_buf.getvalue(),
            mime_type=mime,
            width=width,
            height=height,
            preview_data_url=preview_data_url,
        )
