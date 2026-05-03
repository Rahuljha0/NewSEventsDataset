# news-events-remediation (Bonus Skill)

**Version**: 1.0  
**Status**: Proposed (extends news-events-quality-check)  

---

## Overview

Agentic skill for proposing remediation actions for news event records that fail quality checks.

Given a **flagged record** (from `news-events-quality-check` verdict = REJECT/REVIEW), this skill:
1. Diagnoses the specific quality issues
2. Proposes corrective actions (update field, merge with related record, reject)
3. Suggests confidence/credibility score for the proposed fix
4. Returns structured remediation plan for human review

---

## When to Use

After `news-events-quality-check` returns `verdict="REJECT"` or `verdict="REVIEW"`:
- Automatically generate remediation suggestions
- Route to human reviewer with pre-filled options
- (Future) Implement auto-remediation for high-confidence fixes

---

## Required Inputs

### `flagged_record` (dict, required)
The original record that failed quality checks:
```json
{
  "id": "evt_12345",
  "company_name": null,
  "event_type": "InvalidType",
  "title": "Short",
  "description": "",
  "date": "2020-01-32T00:00:00Z",
  "source": "UnknownBlog",
  "market": "INVALID",
  "url": "not_a_url"
}
```

### `quality_verdict` (dict, required)
The output from `news-events-quality-check`:
```json
{
  "record_id": "evt_12345",
  "verdict": "REJECT",
  "rule_result": {
    "passed": false,
    "rule_issues": [
      "MISSING_COMPANY_NAME",
      "INVALID_EVENT_TYPE",
      "MISSING_DESCRIPTION",
      "INVALID_DATE_FORMAT",
      "INVALID_URL"
    ]
  }
}
```

### `alternative_sources` (list, optional)
URLs or data sources to fetch alternative/corrected values:
```json
[
  {"source": "Crunchbase", "url": "api.crunchbase.com/..."},
  {"source": "GoogleNews", "url": "news.google.com/..."}
]
```

---

## Expected Output

Structured remediation plan:

```json
{
  "record_id": "evt_12345",
  "issues": ["MISSING_COMPANY_NAME", "INVALID_EVENT_TYPE", ...],
  "remediation_plan": [
    {
      "issue": "MISSING_COMPANY_NAME",
      "proposed_value": "TechCorp",
      "confidence": 0.72,
      "reasoning": "URL domain suggests TechCorp; news headline mentions CEO name found in TechCorp leadership",
      "evidence": ["domain: tech-corp-news.com", "CEO: Jane Smith (TechCorp CFO)"],
      "action": "ACCEPT|REVIEW|REJECT"
    },
    {
      "issue": "INVALID_EVENT_TYPE",
      "proposed_value": "Product Launch",
      "confidence": 0.88,
      "reasoning": "Description keywords: 'launches', 'new platform', 'available Q3' → Product Launch semantics",
      "evidence": ["keywords: ['launch', 'platform', 'available']"],
      "action": "ACCEPT|REVIEW|REJECT"
    },
    {
      "issue": "MISSING_DESCRIPTION",
      "proposed_value": "TechCorp announced its next-generation platform with AI/ML capabilities.",
      "confidence": 0.65,
      "reasoning": "Original title suggests product launch; LLM-generated description from title + URL context",
      "evidence": ["title: 'TechCorp Announces New AI Platform'"],
      "action": "REVIEW"  # Low confidence; needs human approval
    },
    {
      "issue": "INVALID_DATE_FORMAT",
      "proposed_value": "2026-03-15T09:00:00Z",
      "confidence": 0.45,
      "reasoning": "Original date invalid (2020-01-32). Web archive suggests publication Mar 15, 2026; exact time uncertain",
      "evidence": ["web_archive: mar 15, 2026", "news_feed: mar 14-16 2026"],
      "action": "REVIEW"  # Uncertain; ask human
    },
    {
      "issue": "INVALID_URL",
      "proposed_value": "https://news.google.com/article_12345",
      "confidence": 0.92,
      "reasoning": "Story found in Google News; canonical URL matches metadata",
      "evidence": ["google_news: https://news.google.com/article_12345"],
      "action": "ACCEPT"
    }
  ],
  "consolidated_verdict": {
    "recommended_action": "PARTIAL_ACCEPT",  # Some fixes auto-apply, others need review
    "auto_accept_count": 2,
    "review_needed_count": 3,
    "reject_recommended": false,
    "explanation": "Can fix URL directly; others require human judgment"
  },
  "cost_usd": 0.0125,
  "latency_ms": 2100
}
```

---

## Output Schema Fields

| Field | Type | Description |
|-------|------|-------------|
| `record_id` | str | Original record ID |
| `issues` | list | Quality issues needing remediation |
| `remediation_plan` | list[dict] | One entry per issue with proposed fix |
| — `issue` | str | Issue name |
| — `proposed_value` | any | Suggested corrected value |
| — `confidence` | float | 0.0–1.0 confidence in fix |
| — `reasoning` | str | Why this fix is proposed |
| — `evidence` | list[str] | Data sources / reasoning chain |
| — `action` | str | ACCEPT \| REVIEW \| REJECT |
| `consolidated_verdict` | dict | Overall remediation status |
| — `recommended_action` | str | FULL_ACCEPT \| PARTIAL_ACCEPT \| REJECT_ALL |
| — `auto_accept_count` | int | # of high-confidence fixes auto-applied |
| — `review_needed_count` | int | # of medium-confidence fixes needing human input |
| — `reject_recommended` | bool | True if record should be discarded |
| — `explanation` | str | Summary for human reviewer |
| `cost_usd` | float | Estimated API cost (LLM calls for each issue) |
| `latency_ms` | int | End-to-end latency |

---

## Remediation Strategy

### Issue-Specific Approaches

**MISSING_COMPANY_NAME**:
- Extract domain from URL → guess company
- Check headline/title for named entities
- Cross-reference with company registry (Crunchbase API)
- Confidence: 0.6–0.9 depending on source

**INVALID_EVENT_TYPE**:
- Re-run semantic accuracy LLM check on title + description
- Map NLP predictions to valid event types
- If ambiguous, propose top 2 and ask human
- Confidence: 0.75–1.0 if description is strong

**MISSING_DESCRIPTION**:
- Generate from title + metadata using LLM (low confidence, always REVIEW)
- Fetch from web archive if available (higher confidence)
- If none available, recommend REJECT
- Confidence: 0.3–0.8

**INVALID_DATE**:
- Parse with lenient date parser (accept partial dates)
- Check web archive or news feed meta-timestamp
- If multiple sources differ, flag for review
- Confidence: 0.5–0.95

**INVALID_URL**:
- Validate/normalize URL format
- Check URL resolution (does it 404?)
- Cross-reference with alternative news feeds
- Confidence: 0.8–0.99

**INVALID_MARKET**:
- Extract from event content (geographic keywords)
- Infer from company HQ location + business scope
- If ambiguous, default to "Global"
- Confidence: 0.6–0.9

---

## Worked Example

### Input
```python
flagged_record = {
  "id": "evt_bad_001",
  "company_name": None,
  "event_type": "InvalidType",
  "title": "TechCorp Launches Revolutionary New Platform Today, Available for Pre-Order",
  "description": "",
  "date": "2020-01-32T10:30:00Z",
  "source": "TechCrunch",
  "market": None,
  "url": "techcrunch.com/2026/05/04/..."
}

quality_verdict = {
  "record_id": "evt_bad_001",
  "verdict": "REJECT",
  "rule_result": {
    "passed": false,
    "rule_issues": [
      "MISSING_COMPANY_NAME",
      "INVALID_EVENT_TYPE",
      "MISSING_DESCRIPTION",
      "INVALID_DATE",
      "INVALID_MARKET"
    ]
  }
}

remediation = NewsEventsRemediation().propose_fixes(flagged_record, quality_verdict)
```

### Output
```json
{
  "record_id": "evt_bad_001",
  "issues": ["MISSING_COMPANY_NAME", "INVALID_EVENT_TYPE", "MISSING_DESCRIPTION", "INVALID_DATE", "INVALID_MARKET"],
  "remediation_plan": [
    {
      "issue": "MISSING_COMPANY_NAME",
      "proposed_value": "TechCorp",
      "confidence": 0.92,
      "reasoning": "Title explicitly mentions 'TechCorp'; TechCrunch (credible source) is publishing",
      "evidence": ["title contains 'TechCorp'", "source: TechCrunch (industry media)"],
      "action": "ACCEPT"
    },
    {
      "issue": "INVALID_EVENT_TYPE",
      "proposed_value": "Product Launch",
      "confidence": 0.95,
      "reasoning": "Title keywords: 'Launches', 'New Platform', 'Available' → classic Product Launch semantics",
      "evidence": ["keywords: ['launches', 'platform', 'available']"],
      "action": "ACCEPT"
    },
    {
      "issue": "MISSING_DESCRIPTION",
      "proposed_value": "TechCorp announced the launch of its next-generation platform featuring advanced capabilities, available for pre-order starting today.",
      "confidence": 0.70,
      "reasoning": "Generated from title and URL context; template-based generation (not LLM, to save cost)",
      "evidence": ["title + URL metadata"],
      "action": "REVIEW"
    },
    {
      "issue": "INVALID_DATE",
      "proposed_value": "2026-05-04T10:30:00Z",
      "confidence": 0.88,
      "reasoning": "URL path contains '05/04'; this date is valid and recent. Assumed original typo (2020 → 2026)",
      "evidence": ["URL: /2026/05/04/...", "TechCrunch publication date"],
      "action": "REVIEW"  # Slight uncertainty on time component
    },
    {
      "issue": "INVALID_MARKET",
      "proposed_value": "Global",
      "confidence": 0.75,
      "reasoning": "Title mentions no specific market; TechCorp is global company; no geographic constraints in description",
      "evidence": ["no market keywords in text", "TechCorp is multinational"],
      "action": "ACCEPT"
    }
  ],
  "consolidated_verdict": {
    "recommended_action": "PARTIAL_ACCEPT",
    "auto_accept_count": 3,
    "review_needed_count": 2,
    "reject_recommended": false,
    "explanation": "Strong high-confidence fixes for company name, event type, and market. Description and date require human review due to generation/parsing uncertainty. Record likely salvageable."
  },
  "cost_usd": 0.0008,
  "latency_ms": 650
}
```

---

## Implementation Notes

1. **High-Confidence Fixes Auto-Apply**: `confidence >= 0.85` marked ACCEPT (fast path)
2. **Medium-Confidence**: `0.60–0.85` marked REVIEW (human decides)
3. **Low-Confidence**: `< 0.60` marked REJECT or use default (e.g., `market="Global"`)
4. **Cost Optimization**: Reuse LLM predictions from quality check if available
5. **Fallbacks**: For each issue, have rule-based fallback (avoid LLM when possible)

---

## Related Skills

- `news-events-quality-check`: Identifies issues; this skill fixes them
- `news-events-monitoring`: Tracks remediation success rate over time

---

## Versioning

**Current**: v1 (rule-based + template generation)  
**Future**: v2 (LLM-based generation for complex fields like descriptions)

**v2 Enhancements**:
- Use Claude Short-Context for per-issue LLM generation (cost +$0.001 per record)
- A/B test auto-fixes vs. manual; tune confidence thresholds based on human agreement
- Track remediation success (did the fix actually solve the problem?)

---
