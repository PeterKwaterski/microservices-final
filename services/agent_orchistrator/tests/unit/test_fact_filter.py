from schemas.context import ProposedFact
from services.fact_filter import filter_proposed_facts


def test_drops_ephemeral_reply_test_facts():
    facts = [
        ProposedFact(
            fact_type='preference',
            summary='User wants a reply for testing purposes',
            confidence=0.95,
        )
    ]
    assert filter_proposed_facts(facts) == []


def test_keeps_high_confidence_durable_fact():
    facts = [
        ProposedFact(
            fact_type='relationship',
            summary='Works closely with Acme Corp procurement',
            confidence=0.9,
        )
    ]
    assert len(filter_proposed_facts(facts)) == 1
