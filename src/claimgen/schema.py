"""Pydantic models mirroring the ADR-0004 SummaryClaim + grounding shape.

These are the contract between this generator (JSON output) and the future
pycodegraph claim store (issue #94). The store's smoke-test schema is a subset;
the extra envelope fields here (target / generated_at_commit / generator) carry
cheap provenance the store can ignore.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ClaimType(str, Enum):
    """The collapsed taxonomy from ADR-0004 (one node kind + a discriminator)."""

    BEHAVIOR_CONTRACT = "behavior_contract"
    INTERFACE_SURFACE = "interface_surface"
    FEATURE_CONCEPT = "feature_concept"
    ARCHITECTURE_COMPONENT = "architecture_component"
    TASK_SHAPE_HINT = "task_shape_hint"


class GroundingRelation(str, Enum):
    SUBJECT = "subject"  # the code region the claim describes
    EVIDENCE = "evidence"  # the code region that proves the claim


class PromotionClass(str, Enum):
    # soft_validated: at least one grounding span verified against real source.
    # hypothesis: no grounding span could be verified (possible hallucination).
    SOFT_VALIDATED = "soft_validated"
    HYPOTHESIS = "hypothesis"


class Grounding(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    relation: GroundingRelation


class Claim(BaseModel):
    claim_type: ClaimType
    claim_text: str
    promotion_class: PromotionClass = PromotionClass.SOFT_VALIDATED
    groundings: list[Grounding] = Field(default_factory=list)


class Target(BaseModel):
    node_id: str
    qualified_name: str
    file_path: str


class GeneratorInfo(BaseModel):
    model: str
    prompt_version: str


class ClaimSet(BaseModel):
    """The generator's JSON output: an envelope around the ADR-0004 claims."""

    target: Target
    generated_at_commit: str | None = None
    generator: GeneratorInfo
    claims: list[Claim] = Field(default_factory=list)
