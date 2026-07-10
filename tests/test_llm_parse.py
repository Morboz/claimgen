"""LLM JSON parsing tests (no network)."""

import pytest

from claimgen.llm import LLMError, _parse_claims


def test_parses_valid_claims_payload():
    raw = (
        '{"claims": [{"claim_type": "behavior_contract", "claim_text": "x", '
        '"groundings": [{"file_path": "a.py", "start_line": 1, "end_line": 2, '
        '"relation": "evidence"}]}]}'
    )
    claims = _parse_claims(raw)
    assert len(claims) == 1
    assert claims[0].claim_type.value == "behavior_contract"
    assert len(claims[0].groundings) == 1


def test_missing_claims_key_raises():
    with pytest.raises(LLMError):
        _parse_claims('{"foo": 1}')


def test_invalid_json_raises():
    with pytest.raises(LLMError):
        _parse_claims("not json")


def test_invalid_claim_shape_is_skipped():
    raw = '{"claims": [{"claim_type": "bogus", "claim_text": "x"}]}'
    # Per-claim resilience: malformed claims are skipped, not fatal.
    assert _parse_claims(raw) == []


def test_valid_claims_survive_alongside_malformed():
    raw = (
        '{"claims": ['
        '{"claim_type": "bogus", "claim_text": "x"},'
        '{"claim_type": "behavior_contract", "claim_text": "y"}'
        "]}"
    )
    claims = _parse_claims(raw)
    assert len(claims) == 1
    assert claims[0].claim_text == "y"
