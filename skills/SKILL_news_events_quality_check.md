# news-events-quality-check

**Version**: 1.0  
**Last Updated**: 2026-05-04  
**Status**: Production-Ready  

---

## Overview

Skill for evaluating the quality of news event records using a hybrid rule-based and LLM-driven approach.

This skill executes deterministic rule checks first (fast, cheap, reliable), then escalates ambiguous records to LLM-based semantic evaluation for areas where rules underperform.

---

## When to Use

- **Ingesting** new news events from external feeds
- **Validating** incoming data before downstream processing
- **Monitoring** quality drift in a data pipeline
- **Triaging** records that need human review vs. automated remediation

**Trigger conditions**:
- Every ingestion batch (recommended: on-schedule or event-driven)
- When source changes or new data feed onboards
- Periodic monitoring (hourly/daily/weekly)

---

## Required Inputs

### `event_record` (dict, required)
A single news event record with structure:
```json
{
  "id": "evt_12345",
  "company_name": "TechCorp",
  "event_type": "Product Launch",
  "title": "TechCorp Launches AI Platform",
  "description": "...",
  "date": "2026-05-04T10:30:00Z",
  "source": "Reuters",
  "market": "ANZ",
  "url": "https://...",
  "confidence_score": 0.85
}
```

### `include_llm_checks` (bool, default=True)
Whether to run expensive LLM checks. Set `False` for high-throughput runs where speed is critical.

### `llm_model` (str, default="claude-3-haiku")
LLM model for semantic checks. Options:
- `"claude-3-haiku"`: Fast, cost-effective (best for high volume)
- `"claude-3-sonnet"`: Balanced accuracy/cost (entity resolution, credibility)
- `"claude-3.5-sonnet"`: Highest accuracy (complex edge cases)

### `openai_api_key` (str, optional)
Your OpenAI API key. If not provided, checks `OPENAI_API_KEY` environment variable.

---

## Expected Output

Returns a structured quality verdict:

```json
{
  "record_id": "evt_12345",
  "verdict": "PASS|REVIEW|REJECT",
  "rule_result": {
    "passed": false,
    "issues": ["MISSING_MARKET", "STALE_EVENT"],
    "issue_count": 2
  },
  "llm_results": {
    "semantic_accuracy": {
      "status": "PASS",
      "confidence": 0.92,
      "reason": "Description clearly matches event_type"
    },
    "entity_resolution": {
      "status": "PASS",
      "confidence": 0.88,
      "reason": "Company name clearly mentioned"
    },
    "source_credibility": {
      "status": "CREDIBLE_NOVEL",
      "confidence": 0.85,
      "reason": "Reuters article with specific details"
    }
  },
  "final_score": 0.88,
  "recommendation": "Accept record; archive after 90 days",
  "cost_usd": 0.0045,
  "latency_ms": 1250
}
```

### Verdict Logic

| Rule Result | LLM Consensus | Verdict  | Action                         |
|-----------|-------------|----------|--------------------------------|
| PASS      | N/A         | PASS     | Ingest as-is                   |
| FAIL      | N/A         | REJECT   | Log; offer remediation         |
| PASS      | All PASS    | PASS     | Ingest; high confidence        |
| PASS      | 1+ FAIL     | REVIEW   | Human review (conflicting sigs) |
| PASS      | 1+ AMBIG    | REVIEW   | Human review (needs context)    |

---

## Output Schema Fields

| Field | Type | Description |
|-------|------|-------------|
| `record_id` | str | Original record ID for tracking |
| `verdict` | str | PASS \| REVIEW \| REJECT |
| `rule_result` | dict | Output from rule-based checks |
| `llm_results` | dict | Keyed by check type (semantic_accuracy, entity_resolution, source_credibility) |
| `final_score` | float | Weighted confidence (0.0–1.0) |
| `recommendation` | str | Human-readable action |
| `cost_usd` | float | Estimated API cost |
| `latency_ms` | int | End-to-end latency |

---

## Worked Example

### Input
```json
{
  "id": "evt_99999",
  "company_name": "TechCorp",
  "event_type": "Product Launch",
  "title": "TechCorp Announces New AI Platform",
  "description": "TechCorp today revealed its next-generation AI platform, featuring advanced machine learning and natural language processing capabilities. The platform will be available starting Q3 for enterprise customers.",
  "date": "2026-05-04T09:00:00Z",
  "source": "TechCrunch",
  "market": "Global",
  "url": "https://techcrunch.com/article/tecor-ai",
  "confidence_score": 0.82
}
```

### Execution
```python
from news_events_quality import NewsEventsQualityCheck

skill = NewsEventsQualityCheck()
result = skill.check_event(event_record)
```

### Output
```json
{
  "record_id": "evt_99999",
  "verdict": "PASS",
  "rule_result": {
    "passed": true,
    "issues": [],
    "issue_count": 0
  },
  "llm_results": {
    "semantic_accuracy": {
      "status": "PASS",
      "confidence": 0.95,
      "reason": "Description clearly describes product launch with features and timeline",
      "matched_keywords": ["launch", "platform", "available", "Q3"],
      "mismatched_elements": null
    },
    "entity_resolution": {
      "status": "PASS",
      "confidence": 0.93,
      "reason": "TechCorp explicitly named and is primary subject",
      "entities_found": ["TechCorp"],
      "primary_entity": "TechCorp",
      "relationship_type": "direct"
    },
    "source_credibility": {
      "status": "CREDIBLE_NOVEL",
      "confidence": 0.87,
      "reason": "TechCrunch is reputable tech news source with specific product details",
      "tone": "journalistic",
      "red_flags": null,
      "recommendation": "include"
    }
  },
  "final_score": 0.92,
  "recommendation": "Accept record for ingestion; high-confidence quality verdict",
  "cost_usd": 0.0042,
  "latency_ms": 1832
}
```

---

## Internal Implementation

### Rule-Based Checks (Always Run)
1. **Null field validation**: Checks for missing `id`, `company_name`, `title`, `description`, `date`, `event_type`, `market`.
2. **Format validity**: Validates event_type enum, market enum, ISO date, URL format.
3. **Freshness**: Flags events older than 90 days.
4. **Text length**: Checks title (10–500 chars) and description (20–5000 chars).

Cost: **~0.001 ms / record** (negligible).

### LLM Checks (If `include_llm_checks=True` and rule result is PASS)
1. **Semantic accuracy**: Does the description match the declared event_type? (Haiku)
2. **Entity resolution**: Is the company plausibly the subject? (Sonnet)
3. **Source credibility**: Is this real news or marketing/spam? (Sonnet)

Cost: **~$0.004–0.008 per record** (Haiku+Sonnet combo).

### Decision Logic
- Rule FAIL → **REJECT** (fast path)
- Rule PASS + LLM PASS → **PASS**
- Rule PASS + LLM AMBIG or CONFLICT → **REVIEW**

---

## Troubleshooting

### "OPENAI_API_KEY not found"
Set your API key:
```bash
export OPENAI_API_KEY="sk-..."
```

### Slow performance
- Set `include_llm_checks=False` for speed (rule checks only).
- Use `llm_model="claude-3-haiku"` for cheaper/faster semantic checks.
- Batch records and parallelize.

### LLM failures or parsing errors
- Check that your API key is valid.
- Ensure response matches expected JSON schema.
- Logs saved to `logs/quality_check.log` for debugging.

### High false negative rate
- Review `evals/` folder for eval set performance.
- Adjust confidence thresholds in decision logic.
- Retrain/revise prompts (see `prompts/llm_checks_v1.md`).

---

## Versioning & Evaluation

**Current Prompt Version**: v1  
**Evaluation**: Run `python evals/run_evals.py` to measure precision/recall on labeled sets.

**Expected Performance** (on eval sets):
- Semantic Accuracy: ~92% precision, ~88% recall
- Entity Resolution: ~90% precision, ~87% recall
- Source Credibility: ~85% precision, ~80% recall

Monitor via:
```bash
python evals/run_evals.py --prompt-version v1 --output-dir logs/eval_results
```

---

## Dependencies

- `openai` >= 1.0
- `python` >= 3.9

## Related Skills

- `news-events-remediation`: Proposes fixes for flagged records.
- `news-events-monitoring`: Tracks quality metrics over time.

---

## Support & Feedback

For issues, enhancements, or questions:
1. Check `logs/quality_check.log` for error context.
2. Review eval results in `evals/results/`.
3. Re-run specific checks with `debug=True`.
4. Contact the data quality team.
