"""
Semantic Heading-Aware Chunker (Module 0 Part B — project_scope_and_dataset.md §2.5).
Splits webpages along H1–H6 DOM/Markdown boundaries, preserves full breadcrumb heading_path,
applies sliding-window word chunking (default 300 words, 50-word overlap) for long sections,
and extracts all 20 static chunk features into validated ContentChunk contracts.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Dict, List, Optional
from uuid import UUID, uuid4

from bs4 import BeautifulSoup, NavigableString, Tag

from contracts.core_schemas import ContentChunk, PageData
from core.chunker.chunk_features import (
    extract_chunk_features_1_to_20,
    split_sentences,
    split_words,
)
from core.chunker.chunk_validator import ChunkValidator

HEADING_TAGS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}
STRIP_DOM_TAGS = {
    "script",
    "style",
    "noscript",
    "svg",
    "canvas",
    "iframe",
    "nav",
    "footer",
    "aside",
    "form",
}


@dataclass
class RawSectionBlock:
    """Intermediate section extracted under a specific heading hierarchy."""

    heading_text: str
    heading_depth: int
    heading_path: str
    body_text: str
    has_list: bool = False
    has_table: bool = False
    has_code: bool = False
    link_count: int = 0


class HeadingAwareChunker:
    """
    Splits a PageData (or raw HTML / text) into semantic heading-bounded ContentChunk items
    with configurable chunk_size (default 300 words) and chunk_overlap (default 50 words).
    """

    def __init__(
        self,
        chunk_size: int = 300,
        chunk_overlap: int = 50,
        min_words: int = 5,
    ) -> None:
        if chunk_size < 20:
            raise ValueError("chunk_size must be at least 20 words.")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must satisfy 0 <= chunk_overlap < chunk_size.")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.validator = ChunkValidator(min_words=min_words)

    @staticmethod
    def _format_heading_path(stack: Dict[int, str]) -> str:
        parts: List[str] = []
        for level in sorted(stack.keys()):
            txt = stack[level].strip()
            if txt:
                parts.append(f"H{level}: {txt}")
        return " > ".join(parts)

    def _extract_sections_from_html(
        self, raw_html: str, fallback_title: str = ""
    ) -> List[RawSectionBlock]:
        """Traverse DOM headings and content blocks to build RawSectionBlock list."""
        soup = BeautifulSoup(raw_html, "lxml")
        for tag_name in STRIP_DOM_TAGS:
            for el in soup.find_all(tag_name):
                el.decompose()

        root = soup.find("main") or soup.find("article") or soup.find("body") or soup
        heading_stack: Dict[int, str] = {}
        if fallback_title.strip():
            heading_stack[1] = fallback_title.strip()

        sections: List[RawSectionBlock] = []
        current_heading = fallback_title.strip()
        current_depth = 1 if current_heading else 0
        current_path = self._format_heading_path(heading_stack)
        current_lines: List[str] = []
        has_list = False
        has_table = False
        has_code = False
        link_count = 0

        def _flush_section() -> None:
            nonlocal current_lines, has_list, has_table, has_code, link_count
            joined = "\n".join(line for line in current_lines if line.strip()).strip()
            if joined:
                sections.append(
                    RawSectionBlock(
                        heading_text=current_heading,
                        heading_depth=current_depth,
                        heading_path=current_path,
                        body_text=joined,
                        has_list=has_list,
                        has_table=has_table,
                        has_code=has_code,
                        link_count=link_count,
                    )
                )
            current_lines = []
            has_list = False
            has_table = False
            has_code = False
            link_count = 0

        block_tags = {
            "h1",
            "h2",
            "h3",
            "h4",
            "h5",
            "h6",
            "p",
            "ul",
            "ol",
            "table",
            "pre",
            "blockquote",
            "dl",
        }
        elements = root.find_all(block_tags)
        if not elements:
            plain = re.sub(r"\s+", " ", root.get_text(separator=" ")).strip()
            if plain:
                sections.append(
                    RawSectionBlock(
                        heading_text=current_heading,
                        heading_depth=current_depth,
                        heading_path=current_path,
                        body_text=plain,
                    )
                )
            return sections

        for el in elements:
            if not isinstance(el, Tag):
                continue
            # Skip nested block tags that are already inside another block tag we process (except inside section/div)
            parent_blocks = [
                p.name for p in el.parents if isinstance(p, Tag) and p.name in block_tags
            ]
            if parent_blocks:
                continue

            tag_name = el.name.lower()
            if tag_name in HEADING_TAGS:
                _flush_section()
                depth = HEADING_TAGS[tag_name]
                h_txt = re.sub(r"\s+", " ", el.get_text()).strip()
                # Clear deeper levels from stack
                for lvl in list(heading_stack.keys()):
                    if lvl >= depth:
                        del heading_stack[lvl]
                if h_txt:
                    heading_stack[depth] = h_txt
                current_heading = h_txt
                current_depth = depth
                current_path = self._format_heading_path(heading_stack)
                continue

            txt = re.sub(r"\s+", " ", el.get_text(separator=" ")).strip()
            if not txt:
                continue

            if tag_name in {"ul", "ol", "dl"}:
                has_list = True
                li_items = [
                    re.sub(r"\s+", " ", li.get_text()).strip()
                    for li in el.find_all(["li", "dt", "dd"])
                ]
                bullet_txt = "\n".join(f"- {item}" for item in li_items if item)
                current_lines.append(bullet_txt or txt)
            elif tag_name == "table":
                has_table = True
                current_lines.append(txt)
            elif tag_name == "pre" or el.find("code") is not None:
                has_code = True
                current_lines.append(txt)
            else:
                current_lines.append(txt)

            link_count += len(el.find_all("a"))

        _flush_section()
        return sections

    def _extract_sections_from_text(
        self, clean_text: str, fallback_title: str = ""
    ) -> List[RawSectionBlock]:
        """Parse Markdown/plain text into RawSectionBlock items."""
        heading_stack: Dict[int, str] = {}
        if fallback_title.strip():
            heading_stack[1] = fallback_title.strip()

        current_heading = fallback_title.strip()
        current_depth = 1 if current_heading else 0
        current_path = self._format_heading_path(heading_stack)
        current_lines: List[str] = []
        has_list = False
        has_table = False
        has_code = False
        sections: List[RawSectionBlock] = []

        def _flush() -> None:
            nonlocal current_lines, has_list, has_table, has_code
            joined = "\n".join(ln for ln in current_lines if ln.strip()).strip()
            if joined:
                sections.append(
                    RawSectionBlock(
                        heading_text=current_heading,
                        heading_depth=current_depth,
                        heading_path=current_path,
                        body_text=joined,
                        has_list=has_list,
                        has_table=has_table,
                        has_code=has_code,
                        link_count=len(re.findall(r"https?://\S+", joined)),
                    )
                )
            current_lines = []
            has_list = False
            has_table = False
            has_code = False

        for raw_line in clean_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            md_match = re.match(r"^(#{1,6})\s+(.+)$", line)
            if md_match:
                _flush()
                depth = len(md_match.group(1))
                h_txt = md_match.group(2).strip()
                for lvl in list(heading_stack.keys()):
                    if lvl >= depth:
                        del heading_stack[lvl]
                heading_stack[depth] = h_txt
                current_heading = h_txt
                current_depth = depth
                current_path = self._format_heading_path(heading_stack)
                continue

            if line.startswith(("- ", "* ", "• ")) or re.match(r"^\d+\.\s+", line):
                has_list = True
            if line.startswith("|") and line.endswith("|"):
                has_table = True
            if line.startswith("```"):
                has_code = True
            current_lines.append(line)

        _flush()
        return sections

    def _split_long_section(self, body_text: str) -> List[str]:
        """
        Split a section body exceeding self.chunk_size words into overlapping windows
        of self.chunk_size words with self.chunk_overlap words overlap.
        """
        words = split_words(body_text)
        if len(words) <= self.chunk_size:
            return [body_text.strip()]

        sentences = split_sentences(body_text)
        if len(sentences) > 1:
            windows: List[str] = []
            current_sents: List[str] = []
            current_word_count = 0

            for sent in sentences:
                sent_words = len(split_words(sent))
                if current_sents and (current_word_count + sent_words > self.chunk_size):
                    windows.append(" ".join(current_sents).strip())
                    # Build overlap from trailing sentences
                    overlap_sents: List[str] = []
                    overlap_wc = 0
                    for prev_sent in reversed(current_sents):
                        pw = len(split_words(prev_sent))
                        if overlap_wc + pw <= self.chunk_overlap or not overlap_sents:
                            overlap_sents.insert(0, prev_sent)
                            overlap_wc += pw
                        if overlap_wc >= self.chunk_overlap:
                            break
                    current_sents = overlap_sents
                    current_word_count = overlap_wc

                current_sents.append(sent)
                current_word_count += sent_words

            if current_sents:
                windows.append(" ".join(current_sents).strip())
            if windows:
                return windows

        # Fallback word-window split for a single giant run-on sentence
        raw_tokens = body_text.split()
        step = max(1, self.chunk_size - self.chunk_overlap)
        slices: List[str] = []
        for start in range(0, len(raw_tokens), step):
            window_tokens = raw_tokens[start : start + self.chunk_size]
            if not window_tokens:
                break
            slices.append(" ".join(window_tokens))
            if start + self.chunk_size >= len(raw_tokens):
                break
        return slices

    def chunk_page(
        self,
        page_data: PageData,
        topic: str = "",
        owner_id: Optional[str] = None,
    ) -> List[ContentChunk]:
        """
        Chunk a crawled PageData object along heading boundaries, extract Features 1–20,
        and return validated ContentChunk instances.
        """
        effective_owner = owner_id or page_data.owner_id or "local_user"
        fallback_title = (
            page_data.h1_tags[0]
            if page_data.h1_tags
            else (page_data.title or "")
        )

        sections: List[RawSectionBlock] = []
        if page_data.html_raw and page_data.html_raw.strip():
            sections = self._extract_sections_from_html(
                page_data.html_raw, fallback_title=fallback_title
            )
        if not sections and page_data.clean_text and page_data.clean_text.strip():
            sections = self._extract_sections_from_text(
                page_data.clean_text, fallback_title=fallback_title
            )

        raw_chunks: List[ContentChunk] = []
        for section in sections:
            sub_texts = self._split_long_section(section.body_text)
            for sub_text in sub_texts:
                clean_sub = sub_text.strip()
                if not clean_sub:
                    continue
                features = extract_chunk_features_1_to_20(
                    chunk_text=clean_sub,
                    heading_text=section.heading_text,
                    heading_depth=section.heading_depth,
                    heading_path=section.heading_path,
                    position_ratio=0.0,
                    has_list=section.has_list,
                    has_table=section.has_table,
                    has_code=section.has_code,
                    link_count=section.link_count,
                    topic=topic,
                )
                if features.word_count < 1:
                    continue

                content_hash = hashlib.sha256(
                    f"{section.heading_path}::{clean_sub}".encode("utf-8")
                ).hexdigest()
                chunk_uuid = uuid4()

                chunk = ContentChunk(
                    chunk_id=chunk_uuid,
                    page_id=page_data.page_id,
                    text=clean_sub,
                    heading_text=section.heading_text,
                    heading_depth=features.heading_depth,
                    heading_path=section.heading_path,
                    word_count=features.word_count,
                    sentence_count=features.sentence_count,
                    char_count=features.char_count,
                    position_ratio=0.0,
                    has_list=features.has_list,
                    has_table=features.has_table,
                    has_code=features.has_code,
                    has_question=features.has_question,
                    keyword_density=features.keyword_density,
                    avg_sentence_length=features.avg_sentence_length,
                    readability_score=features.readability_score,
                    unique_word_ratio=features.unique_word_ratio,
                    link_density=features.link_density,
                    content_hash=content_hash,
                    chroma_id=str(chunk_uuid),
                    source_url=page_data.final_url or page_data.url,
                    is_target=page_data.is_target,
                    modality="text",
                    features=features,
                    owner_id=effective_owner,
                )
                raw_chunks.append(chunk)

        return self.validator.filter_and_normalize(raw_chunks, keep_at_least_one=True)

    @staticmethod
    def create_visual_ocr_chunk(
        page_id: UUID,
        source_url: str,
        image_src: str,
        alt_text: str,
        ocr_text: str,
        heading_path: str = "",
        topic: str = "",
        is_target: bool = True,
        owner_id: str = "local_user",
    ) -> ContentChunk:
        """
        Create a JEV Pillar 3 Cross-Modal visual chunk (modality='visual_ocr')
        from an image's OCR text and alt attribute (Module 18 -> Module 4 bridge).
        """
        combined_text = f"[Visual Asset: {alt_text or image_src}] {ocr_text}".strip()
        features = extract_chunk_features_1_to_20(
            chunk_text=combined_text,
            heading_text=alt_text or "Visual Diagram",
            heading_depth=2,
            heading_path=heading_path or f"Visual > {alt_text or 'Image'}",
            position_ratio=0.5,
            topic=topic,
        )
        content_hash = hashlib.sha256(
            f"visual_ocr::{image_src}::{combined_text}".encode("utf-8")
        ).hexdigest()
        chunk_uuid = uuid4()

        return ContentChunk(
            chunk_id=chunk_uuid,
            page_id=page_id,
            text=combined_text,
            heading_text=alt_text or "Visual Diagram",
            heading_depth=features.heading_depth,
            heading_path=heading_path or f"Visual > {alt_text or 'Image'}",
            word_count=features.word_count,
            sentence_count=features.sentence_count,
            char_count=features.char_count,
            position_ratio=0.5,
            has_list=False,
            has_table=False,
            has_code=False,
            has_question=features.has_question,
            keyword_density=features.keyword_density,
            avg_sentence_length=features.avg_sentence_length,
            readability_score=features.readability_score,
            unique_word_ratio=features.unique_word_ratio,
            link_density=features.link_density,
            content_hash=content_hash,
            chroma_id=str(chunk_uuid),
            source_url=source_url,
            is_target=is_target,
            modality="visual_ocr",
            features=features,
            owner_id=owner_id,
        )

