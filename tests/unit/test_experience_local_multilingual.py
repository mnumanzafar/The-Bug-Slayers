"""
Tests for Phase 20 — Module 18 (Experience/Images), Module 19 (Local SEO),
Module 20 (Multilingual Urdu). Covers V-40 to V-46.
"""
from __future__ import annotations

from uuid import uuid4

import pytest

from contracts.v2_schemas import (
    CoreWebVitalsResult,
    ExperienceAuditResult,
    ImageIntelligenceItem,
    LocalSEOResult,
    MobileCheckResult,
    MultilingualConfig,
    NAPMismatchRow,
    NAPRecordSchema,
    UrduEvalResult,
)


# ── Test 1: M18.1 Mobile Auditor — viewport, overflow, fonts, taps, interstitials (V-40)
class TestMobileAuditor:

    def test_optimal_mobile_page_passes_all_checks(self) -> None:
        """A well-formed mobile page passes all M18.1 checks."""
        from core.experience_audit.mobile_auditor import MobileAuditor

        auditor = MobileAuditor()

        good_html = """
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <style>body { font-size: 16px; }</style>
        </head>
        <body>
            <h1>Test Page</h1>
            <p style="font-size: 18px;">Good readable text.</p>
            <a href="/link" style="padding: 12px; height: 48px; width: 200px;">Click</a>
        </body>
        </html>
        """
        result = auditor.audit_html(good_html)

        assert isinstance(result, MobileCheckResult)
        assert result.viewport_meta_present is True
        assert result.has_horizontal_overflow is False
        assert result.min_body_font_size_px >= 16.0
        assert result.small_tap_targets_count == 0
        assert result.has_fullscreen_interstitial is False
        assert result.desktop_mobile_parity is True
        assert result.evidence_label.value == "Rule"

    def test_defective_mobile_page_flags_issues(self) -> None:
        """Page with overflow, small font, small taps, and interstitial is flagged."""
        from core.experience_audit.mobile_auditor import MobileAuditor

        auditor = MobileAuditor()

        bad_html = """
        <html>
        <head><style>body { font-size: 10px; }</style></head>
        <body>
            <div style="width: 500px;">Too wide for mobile</div>
            <p style="font-size: 8px;">Tiny text</p>
            <button style="height: 20px; width: 30px;">Tiny button</button>
            <div style="position: fixed; top: 0; left: 0; width: 100%; height: 100%;
                        background: rgba(0,0,0,0.8); z-index: 999;">
                <p>Full screen popup!</p>
            </div>
        </body>
        </html>
        """
        result = auditor.audit_html(bad_html)

        assert result.viewport_meta_present is False
        assert result.has_horizontal_overflow is True
        assert result.min_body_font_size_px < 16.0
        assert result.small_tap_targets_count >= 1
        assert result.has_fullscreen_interstitial is True


# ── Test 2: M18.2 CWV Checker — thresholds evaluation (V-41)
class TestCWVChecker:

    def test_cwv_threshold_evaluation(self) -> None:
        """CWV thresholds correctly classify good/needs_improvement/poor."""
        from core.experience_audit.cwv_checker import CWVChecker

        checker = CWVChecker()

        # Good metrics
        good = checker.check_from_metrics(
            ttfb_seconds=0.3,
            lcp_seconds=1.5,
            inp_ms=100.0,
            cls_score=0.05,
            is_field_data=True,
        )
        assert isinstance(good, CoreWebVitalsResult)
        assert good.mode == "psi_api"
        verdicts = CWVChecker.evaluate_thresholds(good)
        assert verdicts["LCP"] == "good"
        assert verdicts["INP"] == "good"
        assert verdicts["CLS"] == "good"

        # Poor metrics
        poor = checker.check_from_metrics(
            ttfb_seconds=3.0,
            lcp_seconds=6.0,
            inp_ms=800.0,
            cls_score=0.5,
        )
        verdicts_poor = CWVChecker.evaluate_thresholds(poor)
        assert verdicts_poor["LCP"] == "poor"
        assert verdicts_poor["INP"] == "poor"
        assert verdicts_poor["CLS"] == "poor"

        # Unknown (no CWV data)
        no_data = checker.check_from_metrics(ttfb_seconds=1.0)
        verdicts_none = CWVChecker.evaluate_thresholds(no_data)
        assert verdicts_none["LCP"] == "unknown"
        assert verdicts_none["INP"] == "unknown"


# ── Test 3: M18.3 Image Intelligence — alt quality, text-in-image, format (V-42)
class TestImageIntelligence:

    def test_image_analysis_flags_missing_alt_and_legacy_format(self) -> None:
        """Image analyzer detects missing alt, legacy format, oversized images."""
        from core.experience_audit.image_intelligence import ImageIntelligenceAnalyzer

        analyzer = ImageIntelligenceAnalyzer()

        # Image with issues
        result = analyzer.analyze_image(
            src="https://example.com/images/banner-text.png",
            current_alt="",
            width=1200,
            height=800,
            weight_kb=500.0,
        )

        assert isinstance(result, ImageIntelligenceItem)
        assert result.format_ext == "png"
        assert any("Missing alt" in i for i in result.issues)
        assert any("modern format" in i.lower() for i in result.issues)
        assert any("too large" in i.lower() for i in result.issues)
        assert result.has_text_only_in_image is True  # "banner" in filename
        assert result.suggested_alt != ""

    def test_good_image_has_no_critical_issues(self) -> None:
        """Well-optimized image with good alt passes checks."""
        from core.experience_audit.image_intelligence import ImageIntelligenceAnalyzer

        analyzer = ImageIntelligenceAnalyzer()
        result = analyzer.analyze_image(
            src="https://example.com/hero.webp",
            current_alt="Company dashboard showing SEO analytics and metrics",
            width=800,
            height=400,
            weight_kb=50.0,
        )

        assert result.format_ext == "webp"
        # No missing alt issue
        assert not any("Missing alt" in i for i in result.issues)
        # No format issue for webp
        assert not any("modern format" in i.lower() for i in result.issues)

    def test_page_images_batch_analysis(self) -> None:
        """Batch analysis processes multiple images."""
        from core.experience_audit.image_intelligence import ImageIntelligenceAnalyzer

        analyzer = ImageIntelligenceAnalyzer()
        images = [
            {"src": "logo.webp", "alt": "Company Logo"},
            {"src": "photo.jpg", "alt": ""},
            {"src": "chart-infographic.png", "alt": "image1"},
        ]
        results = analyzer.analyze_page_images(images)
        assert len(results) == 3
        assert all(isinstance(r, ImageIntelligenceItem) for r in results)


# ── Test 4: M19 NAP Auditor — extraction, E.164, consistency, schema (V-44)
class TestNAPAuditor:

    def test_nap_consistency_scoring_and_mismatch_detection(self) -> None:
        """NAP auditor scores consistency and detects mismatches."""
        from core.local_seo.nap_auditor import NAPAuditor, normalize_phone_e164

        auditor = NAPAuditor(fuzzy_threshold=90.0)

        # Phone normalization
        assert normalize_phone_e164("(555) 123-4567") == "+15551234567"
        assert normalize_phone_e164("+44 20 7946 0958") is not None

        # Consistent records
        records = [
            NAPRecordSchema(
                source_label="schema",
                raw_name="Bug Slayers Inc",
                raw_address="123 Main St, New York, NY 10001",
                raw_phone="(555) 123-4567",
                normalized_phone_e164="+15551234567",
                normalized_address="123 main st new york ny 10001",
            ),
            NAPRecordSchema(
                source_label="footer",
                raw_name="Bug Slayers Inc",
                raw_address="123 Main Street, New York, NY 10001",
                raw_phone="555-123-4567",
                normalized_phone_e164="+15551234567",
                normalized_address="123 main street new york ny 10001",
            ),
        ]

        result = auditor.audit(
            job_id=uuid4(),
            nap_records=records,
            local_schema={
                "@type": "LocalBusiness",
                "name": "Bug Slayers Inc",
                "address": {"streetAddress": "123 Main St"},
                "telephone": "+15551234567",
                "url": "https://bugslayers.com",
            },
            page_title="Bug Slayers SEO Services in New York",
            h1_text="Bug Slayers - New York SEO",
            city_name="New York",
        )

        assert isinstance(result, LocalSEOResult)
        assert result.nap_consistency_score > 50.0  # Mostly consistent
        assert result.canonical_nap is not None
        assert result.canonical_nap.source_label == "schema"
        assert result.local_business_schema_valid is True
        assert result.city_keywords_in_title_h1 is True

    def test_nap_mismatch_flagged_for_different_phones(self) -> None:
        """Different phone numbers across records are flagged as mismatches."""
        from core.local_seo.nap_auditor import NAPAuditor

        auditor = NAPAuditor()

        records = [
            NAPRecordSchema(
                source_label="schema",
                raw_name="Test Biz",
                raw_address="456 Oak Ave",
                raw_phone="(555) 111-2222",
                normalized_phone_e164="+15551112222",
                normalized_address="456 oak ave",
            ),
            NAPRecordSchema(
                source_label="directory",
                raw_name="Test Biz LLC",
                raw_address="456 Oak Ave",
                raw_phone="(555) 999-8888",
                normalized_phone_e164="+15559998888",
                normalized_address="456 oak ave",
            ),
        ]

        result = auditor.audit(job_id=uuid4(), nap_records=records)

        assert len(result.mismatches) >= 1
        phone_mismatches = [m for m in result.mismatches if m.field_name == "phone"]
        assert len(phone_mismatches) == 1
        assert result.nap_consistency_score < 100.0

    def test_local_business_schema_validation(self) -> None:
        """LocalBusiness schema validation catches missing required fields."""
        from core.local_seo.nap_auditor import validate_local_business_schema

        # Complete schema
        valid, missing = validate_local_business_schema({
            "@type": "LocalBusiness",
            "name": "Test Biz",
            "address": {"streetAddress": "123 Main St"},
            "telephone": "+15551234567",
        })
        assert valid is True

        # Missing required field
        invalid, missing2 = validate_local_business_schema({
            "@type": "LocalBusiness",
            "name": "Test Biz",
        })
        assert invalid is False
        assert any("telephone" in m for m in missing2)


# ── Test 5: M20 Multilingual — language detection, Urdu normalization, Roman Urdu (V-45, V-46)
class TestMultilingual:

    def test_language_detection_english_urdu_roman_urdu(self) -> None:
        """Language detector correctly identifies English, Urdu, and Roman Urdu."""
        from core.multilingual.language_support import LanguageDetector

        detector = LanguageDetector()

        # English
        lang_en, conf_en = detector.detect(
            "Search engine optimization is important for modern websites."
        )
        assert lang_en == "en"
        assert conf_en > 0.3

        # Urdu (Arabic script)
        lang_ur, conf_ur = detector.detect(
            "سرچ انجن آپٹیمائزیشن جدید ویب سائٹس کے لیے اہم ہے۔"
        )
        assert lang_ur == "ur"
        assert conf_ur > 0.3

        # Roman Urdu
        lang_roman, conf_roman = detector.detect(
            "SEO bahut zaroori hai aur yeh kaam karna mushkil nahi hai lekin mehnat chahiye"
        )
        assert lang_roman == "roman_ur"
        assert conf_roman > 0.0

    def test_urdu_unicode_normalization(self) -> None:
        """Urdu normalizer standardizes character variants and strips diacritics."""
        from core.multilingual.language_support import UrduNormalizer

        # Arabic Kaf (U+0643) → Urdu Keheh (U+06A9)
        text_with_arabic_kaf = "كتاب"  # With Arabic Kaf
        normalized = UrduNormalizer.normalize(text_with_arabic_kaf)
        assert "\u0643" not in normalized  # Arabic Kaf should be replaced

        # Arabic Yeh (U+064A) → Urdu Farsi Yeh (U+06CC)
        text_with_arabic_yeh = "يہ"
        normalized2 = UrduNormalizer.normalize(text_with_arabic_yeh)
        assert "\u064a" not in normalized2

        # Search normalization: lowercase + whitespace collapse
        search_norm = UrduNormalizer.normalize_for_search("  اردو   متن  ")
        assert "  " not in search_norm

    def test_roman_urdu_variant_normalization(self) -> None:
        """Roman Urdu handler normalizes spelling variants."""
        from core.multilingual.language_support import RomanUrduHandler

        assert RomanUrduHandler.normalize_token("nhi") == "nahi"
        assert RomanUrduHandler.normalize_token("bohot") == "bahut"
        assert RomanUrduHandler.normalize_token("kia") == "kya"
        assert RomanUrduHandler.normalize_token("ap") == "aap"

        text = "yeh bohot acha hai aur nhi hai"
        normalized = RomanUrduHandler.normalize_text(text)
        assert "bahut" in normalized
        assert "nahi" in normalized

    def test_multilingual_config_from_detection(self) -> None:
        """MultilingualConfig is correctly populated from language detection."""
        from core.multilingual.language_support import LanguageDetector

        detector = LanguageDetector()

        # English config
        config_en = detector.detect_for_config("This is English text about SEO.")
        assert isinstance(config_en, MultilingualConfig)
        assert config_en.detected_language == "en"
        assert config_en.is_rtl is False
        assert config_en.is_experimental_roman_urdu is False

        # Urdu config
        config_ur = detector.detect_for_config("سرچ انجن آپٹیمائزیشن بہت اہم ہے")
        assert config_ur.detected_language == "ur"
        assert config_ur.is_rtl is True
        assert config_ur.unicode_normalized is True
        assert "m3" in config_ur.embedding_model_used.lower() or "multilingual" in config_ur.embedding_model_used.lower()

    def test_embedder_selector_picks_multilingual_for_urdu(self) -> None:
        """Embedder selector chooses multilingual model for Urdu."""
        from core.multilingual.language_support import MultilingualEmbedderSelector

        selector = MultilingualEmbedderSelector()

        en_model = selector.select_model("en")
        assert "bge-small-en" in en_model

        ur_model = selector.select_model("ur")
        assert ur_model != "BAAI/bge-small-en-v1.5"  # Should pick multilingual

