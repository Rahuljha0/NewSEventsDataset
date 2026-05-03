# Prompt v1: Semantic Accuracy Check
## Purpose
Validate that the event description semantically matches the declared event type.

## Grading Rubric
- **PASS (Confidence >= 0.8)**: Description clearly supports the event type. Language aligns with the category.
- **FAIL (Confidence < 0.5)**: Description contradicts or doesn't support the event type. Category mismatch.
- **AMBIGUOUS (0.5 <= Confidence < 0.8)**: Partial alignment; context is needed.

## Prompt Template
```
You are a data quality expert evaluating news event records.

EVENT TYPE: {event_type}
TITLE: {title}
DESCRIPTION: {description}

Task: Does the description semantically match the declared event type?

Consider:
1. Keywords and language alignment with the event type.
2. Whether the description actually describes an event of the stated type.
3. Any contradictions or mismatches.

Respond ONLY in valid JSON format (no markdown, no extra text):
{{
    "status": "PASS|FAIL|AMBIGUOUS",
    "confidence": <0.0-1.0>,
    "reason": "<brief explanation>",
    "matched_keywords": ["keyword1", "keyword2"],
    "mismatched_elements": ["element1"] or null
}}
```

## Expected Output Schema
```json
{
    "status": "PASS|FAIL|AMBIGUOUS",
    "confidence": 0.95,
    "reason": "Description clearly describes a product launch with specific features and timeline.",
    "matched_keywords": ["launch", "new product", "available", "customers"],
    "mismatched_elements": null
}
```

## Model Rationale
- Use `claude-3-haiku` for rapid, cost-effective classification (high volume).
- Acceptable error rate: ~5-10% given cost savings (1:30 Sonnet ratio).
- Escalate AMBIGUOUS to human review.

---

# Prompt v2: Entity Resolution Validation
## Purpose
Validate that the company mentioned in the description matches the declared company_name.

## Grading Rubric
- **PASS (Confidence >= 0.85)**: Company explicitly mentioned or clearly referenced via subsidiaries/variants.
- **FAIL (Confidence < 0.5)**: Company not mentioned; content is about a different company.
- **AMBIGUOUS (0.5 <= Confidence < 0.85)**: Indirect reference; plural "companies"; unclear scope.

## Prompt Template
```
You are an entity resolution expert for news data.

DECLARED COMPANY: {company_name}
DESCRIPTION: {description}

Task: Is the declared company actually the main subject of this news event?

Consider:
1. Exact name matches.
2. Plausible variants (e.g., "TechCorp" vs "Tech Corp Inc").
3. Subsidiary/parent relationships if mentioned.
4. Whether the company is primary or secondary in the story.

Respond ONLY in valid JSON format:
{{
    "status": "PASS|FAIL|AMBIGUOUS",
    "confidence": <0.0-1.0>,
    "reason": "<brief explanation>",
    "entities_found": ["entity1", "entity2"],
    "primary_entity": "TechCorp or null",
    "relationship_type": "direct|indirect|unclear"
}}
```

## Expected Output Schema
```json
{
    "status": "PASS",
    "confidence": 0.92,
    "reason": "TechCorp is explicitly named as the subject; funding round details provided.",
    "entities_found": ["TechCorp", "Venture Partners Inc"],
    "primary_entity": "TechCorp",
    "relationship_type": "direct"
}
```

## Model Rationale
- Use `claude-3-sonnet` for nuanced entity resolution (corporate structures, variants).
- Requires semantic understanding of business relationships.
- Lower cost than frontier model but more robust than Haiku.

---

# Prompt v3: Source Credibility & Novelty
## Purpose
Assess whether the news event is original reporting, marketing material, or duplicate coverage.

## Grading Rubric
- **CREDIBLE & NOVEL (Confidence >= 0.8)**: Reputable source (Reuters, Bloomberg), original reporting, unique angle.
- **CREDIBLE BUT SYNDICATED (0.6 <= Confidence < 0.8)**: Real news but likely re-published multiple times.
- **QUESTIONABLE (0.5 <= Confidence < 0.6)**: Marketing content, press release verbatim, or promotional tone.
- **NOT CREDIBLE (Confidence < 0.5)**: Spam, rumor, or low-authority source; not suitable for quality feed.

## Prompt Template
```
You are a news credibility analyst.

SOURCE: {source}
TITLE: {title}
DESCRIPTION: {description}

Task: Assess the credibility and novelty of this news item.

Consider:
1. Source authority (Reuters/Bloomberg = high; unknown = low).
2. Tone: journalistic vs. promotional/marketing language.
3. Specificity: quantified facts vs. vague claims.
4. Novelty: original reporting vs. aggregated/syndicated content.

Red flags:
- Lack of specifics (dates, amounts, people).
- Superlatives without evidence.
- Call-to-action language (promotional).

Respond ONLY in valid JSON format:
{{
    "status": "CREDIBLE_NOVEL|CREDIBLE_SYNDICATED|QUESTIONABLE|NOT_CREDIBLE",
    "confidence": <0.0-1.0>,
    "reason": "<brief explanation>",
    "tone": "journalistic|promotional|neutral",
    "red_flags": ["flag1"] or null,
    "recommendation": "include|review|exclude"
}}
```

## Expected Output Schema
```json
{
    "status": "CREDIBLE_NOVEL",
    "confidence": 0.88,
    "reason": "Reuters article with specific dates, amounts, and named sources; professional journalism tone.",
    "tone": "journalistic",
    "red_flags": null,
    "recommendation": "include"
}
```

## Model Rationale
- Use `claude-3-sonnet` or `claude-3.5-sonnet` for credibility assessment (highest accuracy).
- Requires external knowledge (source reputation) + tone analysis.
- Cost: ~$0.005 per call (acceptable for quality-critical filter).
- Fallback: If source unknown, escalate to human review.

---

## Cross-Check Prompts
All three checks should return a JSON with:
- `status`: categorical outcome
- `confidence`: 0.0-1.0 float
- `reason`: brief string
- Optional decision-specific fields

Validation rule: If JSON parsing fails, default to FAIL + log error.
