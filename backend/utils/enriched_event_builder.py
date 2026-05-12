"""
Enriched Event Builder — converts LogEvents into EnrichedEvents with full evidence trail.

This bridges the existing pipeline with the new evidence-based model.
"""

from __future__ import annotations

from models.schemas import EnrichedEvent, EventType, LogEvent, RelatedIdentifiers as SchemaRelatedIdentifiers
from utils.identifier_extractor import RelatedIdentifiers, extract_identifiers
from utils.pii_masker import MaskMap, hash_line, mask_line
from utils.evidence_builder import get_severity


def enrich_events(
    events: list[LogEvent],
    mask_map: MaskMap | None = None,
) -> list[EnrichedEvent]:
    """
    Convert a list of LogEvents into EnrichedEvents.
    Adds masking, hashing, severity, and identifier extraction.
    """
    if mask_map is None:
        mask_map = MaskMap()

    enriched: list[EnrichedEvent] = []

    for evt in events:
        # Extract identifiers from raw line
        ids = extract_identifiers(evt.raw_line)

        # Also pull from metadata if available
        if evt.metadata.get("call_id") and not ids.call_id:
            ids.call_id = evt.metadata["call_id"]
        if evt.metadata.get("room_name") and not ids.room_name:
            ids.room_name = evt.metadata["room_name"]

        # Mask and hash the raw line
        masked = mask_line(evt.raw_line, mask_map) if evt.raw_line else None
        line_hash = hash_line(evt.raw_line) if evt.raw_line else None

        # Determine severity
        evt_type_str = evt.event_type.value if isinstance(evt.event_type, EventType) else str(evt.event_type)
        severity = get_severity(evt_type_str)

        # Convert to schema RelatedIdentifiers
        schema_ids = SchemaRelatedIdentifiers(
            txn_id=ids.txn_id,
            call_id=ids.call_id,
            room_name=ids.room_name,
            jid=ids.jid,
            message_id=ids.message_id,
            uuid=ids.uuid,
        )

        enriched.append(EnrichedEvent(
            timestamp=evt.timestamp,
            event_type=evt.event_type,
            raw_line=evt.raw_line,
            metadata=evt.metadata,
            event_category=evt.event_category or "OTHER",
            source_file=evt.source_file,
            line_number=evt.line_number,
            raw_line_masked=masked,
            raw_line_hash=line_hash,
            matched_pattern_name=evt.matched_pattern_name,
            severity=severity,
            related_identifiers=schema_ids,
        ))

    return enriched
