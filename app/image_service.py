"""Image handling: validation, safe storage, compression, RGB conversion, OCR.

Heavy lifting (AI vision) lives in ``ai_service``; this module prepares images
and provides an optional local OCR fallback.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .config import load_settings
from .utils.file_utils import safe_filename

SUPPORTED_FORMATS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".gif", ".tiff"}
MAX_DIMENSION = 1600  # px on the longest side


class ImageServiceError(Exception):
    """Raised for unsupported / unreadable images."""


def validate_image(path: str | Path) -> Path:
    """Validate that ``path`` is a readable, supported image. Returns the Path."""
    p = Path(path)
    if not p.exists():
        raise ImageServiceError(f"图片不存在：{p}")
    if p.suffix.lower() not in SUPPORTED_FORMATS:
        raise ImageServiceError(
            f"不支持的图片格式：{p.suffix}。支持：{', '.join(sorted(SUPPORTED_FORMATS))}"
        )
    try:
        with Image.open(p) as img:
            img.verify()
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageServiceError(f"无法读取图片（文件可能损坏）：{p.name}") from exc
    return p


def to_rgb(img: Image.Image) -> Image.Image:
    """Convert any image mode to RGB on a white background."""
    if img.mode in ("RGBA", "LA", "P"):
        background = Image.new("RGB", img.size, (255, 255, 255))
        converted = img.convert("RGBA")
        background.paste(converted, mask=converted.split()[-1])
        return background
    if img.mode != "RGB":
        return img.convert("RGB")
    return img


def save_upload(path: str | Path, *, compress: bool = True, quality: int = 85) -> Path:
    """Validate, optionally compress, convert to RGB, and store under uploads/.

    Returns the absolute path to the stored copy.
    """
    src = validate_image(path)
    settings = load_settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    dest = settings.upload_dir / safe_filename(src.name, default_ext=".jpg")

    try:
        with Image.open(src) as img:
            img = to_rgb(img)
            if compress and max(img.size) > MAX_DIMENSION:
                ratio = MAX_DIMENSION / max(img.size)
                new_size = (int(img.width * ratio), int(img.height * ratio))
                img = img.resize(new_size, Image.LANCZOS)
            # Always store as JPEG for predictable size; keep .jpg extension.
            dest = dest.with_suffix(".jpg")
            img.save(dest, format="JPEG", quality=quality, optimize=True)
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageServiceError(f"保存图片失败：{exc}") from exc
    return dest


def ocr_image(path: str | Path, lang: str = "eng+chi_sim") -> str:
    """Local OCR fallback using pytesseract. Returns extracted text.

    Raises ImageServiceError with a clear message if Tesseract is unavailable.
    """
    try:
        import pytesseract  # type: ignore
    except ImportError as exc:
        raise ImageServiceError(
            "未安装 pytesseract。请运行 pip install pytesseract 并安装 Tesseract 引擎。"
        ) from exc
    p = validate_image(path)
    try:
        with Image.open(p) as img:
            img = to_rgb(img)
            return pytesseract.image_to_string(img, lang=lang)
    except pytesseract.TesseractNotFoundError as exc:  # type: ignore[attr-defined]
        raise ImageServiceError(
            "未找到 Tesseract OCR 引擎。请先安装：\n"
            "  Windows: 下载安装 tesseract-ocr\n"
            "  Linux: sudo apt-get install tesseract-ocr tesseract-ocr-chi-sim"
        ) from exc
    except Exception as exc:
        raise ImageServiceError(f"OCR 识别失败：{exc}") from exc
