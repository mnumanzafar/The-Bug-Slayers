"""
Module 3 (B-03): Topic Decomposer & Semantic Deduplicator package (`core/topic_decomposer/`).
"""
from core.topic_decomposer.decomposer import (
    TopicDecomposer,
    classify_question_intent,
    deduplicate_sub_questions,
    extract_salient_noun_phrases,
)

__all__ = [
    "TopicDecomposer",
    "classify_question_intent",
    "deduplicate_sub_questions",
    "extract_salient_noun_phrases",
]

