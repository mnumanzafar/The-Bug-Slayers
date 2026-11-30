"""
Module 16 — Entity & Knowledge-Graph View and Expert-Interview Question Generator (V-56, V-53).
- Entities: spaCy NER when installed (pinned in requirements.txt), otherwise a capitalised
  multi-word phrase fallback. Schema.org JSON-LD `@id` nodes and their references are merged in.
- Entity gaps: entities that competitors define clearly but the target does not.
- Named-but-undefined entities on the target are surfaced via `defined_on_target = False`.
- Expert questions are generated when first-hand evidence is absent (S6), information gain
  is low (S7), or entity gaps exist.
"""
from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from contracts.v2_schemas import EntityGraphEdge, EntityGraphNode, SectionInformationGain

try:
    import spacy  # type: ignore[import-untyped]

    HAS_SPACY = True
except ImportError:
    HAS_SPACY = False

SPACY_MODEL_NAME = "en_core_web_sm"
SPACY_ENTITY_LABELS: Set[str] = {"ORG", "PRODUCT", "PERSON", "GPE", "LOC", "WORK_OF_ART", "LAW", "NORP", "EVENT"}

FALLBACK_ENTITY_RE = re.compile(r"\b[A-Z][A-Za-z0-9\-\.]*[A-Za-z0-9](?:\s+[A-Z][A-Za-z0-9\-\.]*[A-Za-z0-9])*\b")
NON_ENTITY_WORDS: Set[str] = {
    "the", "this", "that", "these", "those", "a", "an", "it", "its", "our", "we", "you", "your",
    "in", "on", "for", "with", "and", "or", "but", "if", "when", "what", "why", "how", "where",
    "which", "who", "each", "every", "all", "most", "many", "some", "use", "using", "see",
    "first", "next", "then", "finally", "however", "moreover", "furthermore", "also", "step",
}
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?۔])\s+")

SHORTFALL_S6_THRESHOLD = 0.50
SHORTFALL_IG_THRESHOLD = 0.35
MAX_EXPERT_QUESTIONS = 10

EXPERT_QUESTION_TEMPLATES: Dict[str, str] = {
    "first_hand_experience": "Describe a real project where you applied {topic}: what did you do, and what went wrong at first?",
    "first_hand_metrics": "Which measured results (before/after numbers, dates, sample sizes) can you share from your own work on {topic}?",
    "first_hand_quote": "In one or two sentences, what is your expert opinion on the most misunderstood part of {topic}?",
    "first_hand_media": "Do you have original screenshots, diagrams or data exports from your {topic} work that we can publish?",
    "low_ig_section": "What do you know about '{heading}' that competitors' pages do not explain?",
    "entity_gap": "How would you define '{entity}' for our readers, and how does it relate to {topic} in your practice?",
}

_NLP_CACHE: Dict[str, Any] = {}


def _load_spacy_pipeline() -> Optional[Any]:
    """Load the spaCy English pipeline once; return None if spaCy or the model is unavailable."""
    if not HAS_SPACY:
        return None
    if SPACY_MODEL_NAME not in _NLP_CACHE:
        try:
            _NLP_CACHE[SPACY_MODEL_NAME] = spacy.load(SPACY_MODEL_NAME)
        except OSError:
            _NLP_CACHE[SPACY_MODEL_NAME] = None
    return _NLP_CACHE[SPACY_MODEL_NAME]


def _entity_id(label: str) -> str:
    return re.sub(r"[^a-z0-9\u0600-\u06ff]+", "-", label.lower()).strip("-")


def extract_entities(text: str) -> List[Tuple[str, str]]:
    """Return (label, entity_type) pairs in order of first appearance, deduplicated by entity id."""
    found: List[Tuple[str, str]] = []
    seen: Set[str] = set()
    nlp = _load_spacy_pipeline()
    if nlp is not None:
        candidates: Iterable[Tuple[str, str]] = (
            (ent.text.strip(), ent.label_) for ent in nlp(text).ents if ent.label_ in SPACY_ENTITY_LABELS
        )
    else:
        candidates = ((m.group(0).strip(), "Thing") for m in FALLBACK_ENTITY_RE.finditer(text))

    for label, etype in candidates:
        words = label.split()
        while words and words[0].lower() in NON_ENTITY_WORDS:
            words = words[1:]
        clean = " ".join(words)
        if len(clean) < 3 or clean.lower() in NON_ENTITY_WORDS:
            continue
        eid = _entity_id(clean)
        if eid and eid not in seen:
            seen.add(eid)
            found.append((clean, etype))
    return found


def is_entity_defined(entity: str, text: str) -> bool:
    """
    True if the text defines the entity within a 2-sentence window: the entity is followed by a
    definitional cue ("is a", "refers to", "means", "stands for", appositive "X, a ...").
    """
    sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(text) if s.strip()]
    ent = re.escape(entity)
    cue = re.compile(
        rf"\b{ent}\b\s*(?:\([^)]*\)\s*)?(?:is|are|was|refers\s+to|means|stands\s+for|is\s+defined\s+as)\b"
        rf"|\b{ent}\b\s*,\s*(?:a|an|the)\s+\w+",
        re.I,
    )
    for i in range(len(sentences)):
        window = " ".join(sentences[i : i + 2])
        if re.search(rf"\b{ent}\b", sentences[i], re.I) and cue.search(window):
            return True
    return False


def _iter_jsonld_objects(blocks: Sequence[Dict[str, Any]]) -> Iterable[Dict[str, Any]]:
    for block in blocks:
        if isinstance(block.get("@graph"), list):
            yield from (item for item in block["@graph"] if isinstance(item, dict))
        else:
            yield block


def build_entity_graph(
    target_text: str,
    competitor_texts: Sequence[str],
    target_jsonld: Optional[Sequence[Dict[str, Any]]] = None,
) -> Tuple[List[EntityGraphNode], List[EntityGraphEdge], List[str]]:
    """
    Build the target entity graph (text entities + schema @id nodes), sentence co-occurrence
    and schema reference edges, and the list of competitor entity gaps.
    """
    nodes: Dict[str, EntityGraphNode] = {}
    edges: List[EntityGraphEdge] = []
    edge_keys: Set[Tuple[str, str, str]] = set()

    def add_edge(src: str, dst: str, relation: str) -> None:
        key = (src, dst, relation)
        if src != dst and key not in edge_keys:
            edge_keys.add(key)
            edges.append(EntityGraphEdge(source_entity_id=src, target_entity_id=dst, relation=relation))

    competitor_defined: Dict[str, str] = {}
    for comp_text in competitor_texts:
        for label, _ in extract_entities(comp_text):
            eid = _entity_id(label)
            if eid not in competitor_defined and is_entity_defined(label, comp_text):
                competitor_defined[eid] = label

    for label, etype in extract_entities(target_text):
        eid = _entity_id(label)
        nodes[eid] = EntityGraphNode(
            entity_id=eid,
            label=label,
            entity_type=etype,
            defined_on_target=is_entity_defined(label, target_text),
            defined_by_competitors=eid in competitor_defined,
        )

    schema_id_to_eid: Dict[str, str] = {}
    objects = list(_iter_jsonld_objects(target_jsonld or []))
    for obj in objects:
        name = str(obj.get("name") or obj.get("headline") or "").strip()
        sid = obj.get("@id")
        if not name:
            continue
        eid = _entity_id(name)
        stype = obj.get("@type")
        etype = stype if isinstance(stype, str) else "Thing"
        existing = nodes.get(eid)
        nodes[eid] = EntityGraphNode(
            entity_id=eid,
            label=existing.label if existing else name,
            entity_type=etype,
            defined_on_target=True,
            defined_by_competitors=eid in competitor_defined,
            schema_id_linked=isinstance(sid, str) and bool(sid.strip()),
        )
        if isinstance(sid, str) and sid.strip():
            schema_id_to_eid[sid.strip()] = eid

    for obj in objects:
        src_name = str(obj.get("name") or obj.get("headline") or "").strip()
        if not src_name:
            continue
        for prop, value in obj.items():
            refs = value if isinstance(value, list) else [value]
            for ref in refs:
                if isinstance(ref, dict) and isinstance(ref.get("@id"), str):
                    dst = schema_id_to_eid.get(ref["@id"].strip())
                    if dst:
                        add_edge(_entity_id(src_name), dst, f"schema:{prop}")

    for sentence in SENTENCE_SPLIT_RE.split(target_text):
        ids = [eid for eid in (_entity_id(lbl) for lbl, _ in extract_entities(sentence)) if eid in nodes]
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                add_edge(ids[i], ids[j], "co_occurs_in_sentence")

    gaps = [
        label
        for eid, label in competitor_defined.items()
        if eid not in nodes or not nodes[eid].defined_on_target
    ]
    return list(nodes.values()), edges, sorted(gaps)


def generate_expert_interview_questions(
    topic: str,
    s6_first_hand_absence: float,
    mean_information_gain: float,
    section_gains: Sequence[SectionInformationGain],
    entity_gaps: Sequence[str],
) -> List[str]:
    """
    Generate targeted SME interview questions for E-E-A-T / first-hand evidence gaps (V-53).
    Returns an empty list when no shortfall is detected.
    """
    questions: List[str] = []
    if s6_first_hand_absence >= SHORTFALL_S6_THRESHOLD:
        for key in ("first_hand_experience", "first_hand_metrics", "first_hand_quote", "first_hand_media"):
            questions.append(EXPERT_QUESTION_TEMPLATES[key].format(topic=topic))
    if mean_information_gain < SHORTFALL_IG_THRESHOLD:
        weakest = sorted(section_gains, key=lambda s: s.information_gain)[:3]
        for sec in weakest:
            questions.append(EXPERT_QUESTION_TEMPLATES["low_ig_section"].format(heading=sec.heading))
    for entity in entity_gaps[:3]:
        questions.append(EXPERT_QUESTION_TEMPLATES["entity_gap"].format(entity=entity, topic=topic))
    return questions[:MAX_EXPERT_QUESTIONS]

