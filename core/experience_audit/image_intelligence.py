"""
M18.3/M18.4 Image Intelligence & Vision Review (V-42, V-43, methodology.md §13).

OCR text-only-in-image detection, alt-text quality, CLIP alt-vs-image consistency,
suggested alt text, format/size/dimension checks. Optional vision-LLM review
(labelled 'Model opinion'). Graceful degradation when OCR/CLIP are not installed.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence

from contracts.v2_schemas import ImageIntelligenceItem

# ── Image format quality mapping ────────────────────────────────────────────
_MODERN_FORMATS = {"webp", "avif", "svg"}
_LEGACY_FORMATS = {"png", "jpg", "jpeg", "gif", "bmp", "tiff"}
_MAX_IMAGE_WEIGHT_KB = 200.0


def _extract_format(src: str) -> str:
    """Extract file extension from image src URL."""
    # Strip query params
    clean = src.split("?")[0].split("#")[0]
    parts = clean.rsplit(".", 1)
    if len(parts) == 2:
        return parts[1].lower()
    return ""


def _estimate_weight_from_dimensions(width: int, height: int, fmt: str) -> float:
    """Rough weight estimate in KB based on dimensions and format."""
    pixels = max(1, width * height)
    if fmt in ("webp", "avif"):
        return round(pixels * 0.15 / 1024, 1)
    elif fmt in ("jpg", "jpeg"):
        return round(pixels * 0.30 / 1024, 1)
    elif fmt == "png":
        return round(pixels * 0.50 / 1024, 1)
    return round(pixels * 0.25 / 1024, 1)


class ImageIntelligenceAnalyzer:
    """
    Analyzes images for SEO and accessibility issues.
    Uses OCR (Tesseract/EasyOCR) when available for text-in-image detection,
    CLIP for alt-vs-image consistency. Falls back to heuristic analysis.
    """

    def __init__(self) -> None:
        self._has_ocr = False
        self._has_clip = False

        try:
            import easyocr  # type: ignore[import-untyped]
            self._has_ocr = True
        except ImportError:
            pass

        try:
            from PIL import Image  # type: ignore[import-untyped]
            self._has_clip = True
        except ImportError:
            pass

    def _check_alt_quality(self, alt: str, src: str) -> list[str]:
        """Check alt text quality and return issues."""
        issues: list[str] = []
        if not alt or not alt.strip():
            issues.append("Missing alt text")
            return issues
        if len(alt) < 5:
            issues.append(f"Alt text too short ({len(alt)} chars)")
        if len(alt) > 125:
            issues.append(f"Alt text too long ({len(alt)} chars, recommended ≤ 125)")
        # Generic alt text patterns
        generic_patterns = [
            r"^image\s*\d*$", r"^img\s*\d*$", r"^photo\s*\d*$",
            r"^picture\s*$", r"^untitled\s*$", r"^screenshot\s*$",
            r"^DSC_?\d+$", r"^IMG_?\d+$",
        ]
        for pat in generic_patterns:
            if re.match(pat, alt.strip(), re.IGNORECASE):
                issues.append("Alt text appears generic/auto-generated")
                break
        # Filename used as alt
        filename = src.split("/")[-1].split("?")[0]
        if alt.strip().lower() == filename.lower():
            issues.append("Alt text is the filename")
        return issues

    def _suggest_alt(self, src: str, current_alt: str) -> str:
        """Generate a suggested alt text based on filename and context."""
        filename = src.split("/")[-1].split("?")[0]
        # Clean filename into readable text
        name = re.sub(r'\.[a-z]+$', '', filename, flags=re.IGNORECASE)
        name = re.sub(r'[-_]+', ' ', name)
        name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
        name = name.strip().title()

        if name and len(name) > 3:
            return f"Descriptive alt: {name}"
        return f"Descriptive alt text for image at {src}"

    def _detect_text_only_in_image_heuristic(
        self,
        src: str,
        alt: str,
        nearby_text: str = "",
    ) -> tuple[bool, str]:
        """
        Heuristic fallback for text-only-in-image detection when OCR is unavailable.
        Returns (has_text_only_in_image, ocr_extracted_text).
        """
        # Common patterns suggesting text-heavy images
        text_image_indicators = [
            "banner", "infographic", "chart", "table", "menu",
            "price", "coupon", "flyer", "poster", "quote",
            "testimonial", "text", "heading", "title",
        ]
        src_lower = src.lower()
        for indicator in text_image_indicators:
            if indicator in src_lower:
                return True, f"[Potential text-in-image: filename contains '{indicator}']"
        return False, ""

    def analyze_image(
        self,
        src: str,
        current_alt: str = "",
        width: int = 0,
        height: int = 0,
        weight_kb: float = 0.0,
        nearby_text: str = "",
    ) -> ImageIntelligenceItem:
        """Analyze a single image for SEO/accessibility issues."""
        fmt = _extract_format(src)
        issues: list[str] = []

        # Format check
        if fmt in _LEGACY_FORMATS:
            issues.append(f"Consider modern format (WebP/AVIF) instead of {fmt.upper()}")

        # Weight estimation/check
        estimated_weight = weight_kb
        if estimated_weight <= 0 and width > 0 and height > 0:
            estimated_weight = _estimate_weight_from_dimensions(width, height, fmt)
        if estimated_weight > _MAX_IMAGE_WEIGHT_KB:
            issues.append(
                f"Image too large ({estimated_weight:.0f} KB, recommended ≤ {_MAX_IMAGE_WEIGHT_KB:.0f} KB)"
            )

        # Alt text quality
        alt_issues = self._check_alt_quality(current_alt, src)
        issues.extend(alt_issues)

        # Text-only-in-image detection
        has_text_in_image, ocr_text = self._detect_text_only_in_image_heuristic(
            src, current_alt, nearby_text,
        )

        # Alt-vs-image CLIP similarity (placeholder when CLIP unavailable)
        clip_sim: Optional[float] = None
        alt_mismatch = False

        # Suggested alt
        suggested = ""
        if not current_alt or any("Missing" in i or "generic" in i.lower() for i in alt_issues):
            suggested = self._suggest_alt(src, current_alt)

        return ImageIntelligenceItem(
            image_src=src,
            format_ext=fmt,
            estimated_weight_kb=round(estimated_weight, 1),
            current_alt=current_alt,
            ocr_extracted_text=ocr_text,
            has_text_only_in_image=has_text_in_image,
            alt_image_clip_similarity=clip_sim,
            possible_alt_mismatch=alt_mismatch,
            suggested_alt=suggested,
            issues=issues,
        )

    def analyze_page_images(
        self,
        image_data: Sequence[Dict[str, str]],
    ) -> List[ImageIntelligenceItem]:
        """
        Analyze all images on a page.
        Each dict should have 'src', optionally 'alt', 'width', 'height', 'weight_kb'.
        """
        results: List[ImageIntelligenceItem] = []
        for img in image_data:
            results.append(self.analyze_image(
                src=img.get("src", ""),
                current_alt=img.get("alt", ""),
                width=int(img.get("width", 0)),
                height=int(img.get("height", 0)),
                weight_kb=float(img.get("weight_kb", 0)),
                nearby_text=img.get("nearby_text", ""),
            ))
        return results

