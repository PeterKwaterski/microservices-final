import re

from schemas.context import ProposedFact

_MIN_CONFIDENCE = 0.75

_EPHEMERAL_SUMMARY = re.compile(
    r'\b('
    r'test(?:ing)?|for testing|this email|this message|'
    r'wants? (?:a )?reply|ask(?:ing|ed)? (?:for |to )?reply|'
    r'write (?:a )?reply|please reply|respond to (?:this|the) (?:email|message)'
    r')\b',
    re.I,
)


def filter_proposed_facts(facts: list[ProposedFact]) -> list[ProposedFact]:
    kept: list[ProposedFact] = []
    for fact in facts:
        if fact.confidence < _MIN_CONFIDENCE:
            continue
        if _EPHEMERAL_SUMMARY.search(fact.summary):
            continue
        if fact.evidence and _EPHEMERAL_SUMMARY.search(fact.evidence):
            continue
        kept.append(fact)
    return kept
