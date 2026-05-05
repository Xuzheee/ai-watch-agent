from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha1
from typing import Literal

from pydantic import BaseModel, Field, field_validator


TargetCategory = Literal["model", "agent", "app", "framework", "company", "unknown"]
TargetStatus = Literal["active", "removed"]
SourcePlatform = Literal["x", "reddit", "github", "huggingface", "official_blog", "web"]
SourceType = Literal["official", "community", "media", "benchmark", "user_feedback", "unknown"]
QueryPurpose = Literal["product_info", "community", "benchmark", "release", "risk"]
Priority = Literal["high", "medium", "low"]
Sentiment = Literal["positive", "neutral", "negative", "mixed", "unknown"]
ConfidenceLevel = Literal["high", "medium_high", "medium", "low"]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def stable_id(prefix: str, value: str) -> str:
    digest = sha1(value.strip().lower().encode("utf-8")).hexdigest()[:12]
    return f"{prefix}_{digest}"


def clean_non_empty(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("must be a non-empty string")
    return value


class TrackingTarget(BaseModel):
    target_id: str
    canonical_name: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)
    category: TargetCategory = "unknown"
    added_at: datetime
    status: TargetStatus = "active"

    @field_validator("canonical_name")
    @classmethod
    def canonical_name_must_be_non_empty(cls, value: str) -> str:
        return clean_non_empty(value)

    @classmethod
    def new(cls, canonical_name: str, aliases: list[str] | None = None) -> "TrackingTarget":
        clean_name = canonical_name.strip()
        return cls(
            target_id=stable_id("target", clean_name),
            canonical_name=clean_name,
            aliases=aliases or [],
            added_at=utc_now(),
        )


class QueryPlan(BaseModel):
    query_id: str
    product_name: str = Field(min_length=1)
    source: SourcePlatform
    query: str = Field(min_length=1)
    purpose: QueryPurpose
    max_results: int = Field(default=20, ge=1)
    priority: Priority = "medium"
    created_at: datetime

    @field_validator("product_name", "query")
    @classmethod
    def text_fields_must_be_non_empty(cls, value: str) -> str:
        return clean_non_empty(value)


class SourceItem(BaseModel):
    source_id: str
    product_name: str = Field(min_length=1)
    platform: SourcePlatform
    source_type: SourceType
    url: str | None
    title: str | None
    author: str | None
    published_at: datetime | None
    collected_at: datetime
    content: str = Field(min_length=1)
    raw_content: str | None
    engagement: dict | None
    language: str | None
    query_id: str

    @field_validator("product_name", "content")
    @classmethod
    def text_fields_must_be_non_empty(cls, value: str) -> str:
        return clean_non_empty(value)


class ClassifiedItem(SourceItem):
    topics: list[str]
    sentiment: Sentiment
    sentiment_score: float = Field(ge=-1.0, le=1.0)
    relevance_score: float = Field(ge=0.0, le=1.0)
    credibility_score: float = Field(ge=0.0, le=1.0)
    is_noise: bool
    noise_reason: str | None


class EvidenceGroup(BaseModel):
    evidence_group_id: str
    product_name: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    claim: str = Field(min_length=1)
    sentiment: Sentiment
    source_ids: list[str] = Field(min_length=1)
    source_count: int = Field(ge=1)
    source_types: list[str] = Field(min_length=1)
    representative_sources: list[dict]
    credibility_score: float = Field(ge=0.0, le=1.0)
    confidence_level: ConfidenceLevel
    first_seen_at: datetime | None
    latest_seen_at: datetime | None
    should_include_in_report: bool

    @field_validator("product_name", "topic", "claim")
    @classmethod
    def text_fields_must_be_non_empty(cls, value: str) -> str:
        return clean_non_empty(value)
