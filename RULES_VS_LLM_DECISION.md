
# Rule-Based vs. LLM-Based Quality Checks

## Decision Matrix

| Check Type | Why Rule-Based? | Why LLM-Based? |
|-----------|------------------|------------------|
| Null Field Validation | Deterministic; no ambiguity | N/A |
| Format Validity | Enums, regex, parsing = exact | N/A |
| Freshness Check | Hard cutoff (>90 days) = rule | Soft recency judgment = LLM |
| Semantic Accuracy | N/A | Requires language understanding |
| Entity Resolution | N/A | Edge cases, name variants, subsidiaries |
| Source Credibility | N/A | Requires external knowledge + tone |

## Rule-Based Checks (Always First)


### NULL_FIELD_VALIDATION
Deterministic, no ambiguity. Rules are fastest and most reliable.

### FORMAT_VALIDITY
Enumerated values (event_type, market) = rule-based. Dates parse/validate = rule-based.

### FRESHNESS_CHECK
Hard cutoff (>90 days) = rule-based. Soft recency judgment = LLM.

### TEXT_LENGTH_VALIDATION
Character counts = rule-based.

## LLM-Based Checks (When Rules Pass or Ambiguous)

### SEMANTIC_ACCURACY
Does 'Product Launch' description actually describe a launch? Requires language understanding.

### ENTITY_RESOLUTION
Is 'TechCorp' mentioned in description plausible? Edge cases (subsidiaries, name variants) = LLM.

### SOURCE_CREDIBILITY
Is Reuters article real news or syndicated/duplicate? Requires NLP + external knowledge.

### CONTEXTUAL_RELEVANCE
Is this event still relevant to current market? Requires understanding of business context.
