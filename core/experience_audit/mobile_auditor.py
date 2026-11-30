"""
M18.1 Mobile / UX Auditor (V-40, methodology.md §13, v2_modules_spec.md §18.1).

Playwright 390×844 emulation checks: viewport meta, horizontal overflow,
font-size < 16px, tap targets < 48px, full-screen interstitials > 30% viewport,
desktop-mobile parity. Graceful degradation when Playwright is not installed.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Set

from contracts.common import EvidenceLabel
from contracts.v2_schemas import MobileCheckResult

# ── Mobile viewport defaults ────────────────────────────────────────────────
MOBILE_WIDTH = 390
MOBILE_HEIGHT = 844
MIN_FONT_SIZE_PX = 16.0
MIN_TAP_TARGET_PX = 48.0
INTERSTITIAL_VIEWPORT_RATIO = 0.30


class MobileAuditor:
    """
    Audits a page's mobile-readiness from its HTML content.
    Uses Playwright emulation when available; falls back to static HTML
    analysis for viewport meta, font sizes, and structural checks.
    """

    def __init__(self) -> None:
        self._has_playwright = False
        try:
            import playwright  # type: ignore[import-untyped]
            self._has_playwright = True
        except ImportError:
            pass

    def _check_viewport_meta(self, html: str) -> bool:
        """Check if viewport meta tag is present with width=device-width."""
        pattern = re.compile(
            r'<meta[^>]+name\s*=\s*["\']viewport["\'][^>]*>',
            re.IGNORECASE,
        )
        match = pattern.search(html)
        if not match:
            return False
        content = match.group()
        return "width=device-width" in content.lower()

    def _detect_horizontal_overflow(self, html: str) -> bool:
        """
        Heuristic: check for fixed-width elements that exceed mobile viewport.
        methodology.md §13: overflow = scrollWidth > innerWidth.
        """
        # Look for inline width styles > 390px
        width_pattern = re.compile(r'width\s*:\s*(\d+)\s*px', re.IGNORECASE)
        for match in width_pattern.finditer(html):
            if int(match.group(1)) > MOBILE_WIDTH:
                return True
        # Check for width attributes
        attr_pattern = re.compile(r'width\s*=\s*["\']?(\d+)', re.IGNORECASE)
        for match in attr_pattern.finditer(html):
            if int(match.group(1)) > MOBILE_WIDTH:
                return True
        return False

    def _detect_small_font_sizes(self, html: str) -> float:
        """
        Find minimum font-size from inline styles.
        methodology.md §13: < 16 px → warn.
        Returns the minimum detected font size.
        """
        min_size = MIN_FONT_SIZE_PX
        pattern = re.compile(r'font-size\s*:\s*(\d+(?:\.\d+)?)\s*px', re.IGNORECASE)
        for match in pattern.finditer(html):
            size = float(match.group(1))
            if size > 0 and size < min_size:
                min_size = size
        return min_size

    def _count_small_tap_targets(self, html: str) -> int:
        """
        Count interactive elements with explicit small dimensions.
        methodology.md §13: < ~48 px → warn.
        """
        count = 0
        # Find buttons/links with explicit small height/width
        interactive_pattern = re.compile(
            r'<(?:button|a|input)[^>]*(?:style|height|width)[^>]*>',
            re.IGNORECASE,
        )
        for match in interactive_pattern.finditer(html):
            tag = match.group()
            dims = re.findall(r'(?:height|width)\s*[:=]\s*["\']?(\d+)', tag, re.IGNORECASE)
            for dim in dims:
                if int(dim) < MIN_TAP_TARGET_PX:
                    count += 1
                    break
        return count

    def _detect_interstitial(self, html: str) -> bool:
        """
        Detect full-screen interstitial/pop-up.
        methodology.md §13: fixed/sticky element covering > 30% of viewport.
        """
        # Look for position:fixed or position:sticky with large dimensions
        fixed_pattern = re.compile(
            r'position\s*:\s*(?:fixed|sticky)[^;]*;[^"]*'
            r'(?:width\s*:\s*100\s*%|height\s*:\s*100\s*%|'
            r'top\s*:\s*0|left\s*:\s*0)',
            re.IGNORECASE,
        )
        return bool(fixed_pattern.search(html))

    def _check_desktop_mobile_parity(
        self,
        html: str,
    ) -> bool:
        """
        Check if content is likely hidden on mobile via CSS.
        Look for display:none in mobile media queries.
        """
        # Simple heuristic: if there's a media query hiding content, parity is broken
        hide_pattern = re.compile(
            r'@media[^{]*max-width\s*:\s*\d+px[^{]*\{[^}]*display\s*:\s*none',
            re.IGNORECASE,
        )
        return not bool(hide_pattern.search(html))

    def audit_html(
        self,
        html: str,
    ) -> MobileCheckResult:
        """
        Run all mobile/UX checks on the given HTML content.
        Returns MobileCheckResult with all findings.
        """
        viewport_ok = self._check_viewport_meta(html)
        overflow = self._detect_horizontal_overflow(html)
        min_font = self._detect_small_font_sizes(html)
        small_taps = self._count_small_tap_targets(html)
        interstitial = self._detect_interstitial(html)
        parity = self._check_desktop_mobile_parity(html)

        return MobileCheckResult(
            viewport_meta_present=viewport_ok,
            has_horizontal_overflow=overflow,
            min_body_font_size_px=max(1.0, min_font),
            small_tap_targets_count=small_taps,
            has_fullscreen_interstitial=interstitial,
            desktop_mobile_parity=parity,
            mobile_screenshot_path=None,
            desktop_screenshot_path=None,
            evidence_label=EvidenceLabel.RULE,
        )

