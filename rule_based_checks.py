"""
Rule-based data quality checks for news events.
Part 1 & 2 integration: Deterministic checks before LLM escalation.
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

class RuleBasedChecker:
    """Deterministic quality checks that don't require LLM."""
    
    # Valid markets
    VALID_MARKETS = {"ANZ", "SEA", "APAC", "Global"}
    
    # Valid event types
    VALID_EVENT_TYPES = {
        "Funding Round", "M&A", "Product Launch", "Partnership", "Acquisition",
        "IPO", "Bankruptcy", "Management Change", "Regulatory Action", "Expansion"
    }
    
    # Max age for "fresh" events (days)
    MAX_EVENT_AGE = 90
    
    @staticmethod
    def check_null_fields(record: Dict) -> Tuple[bool, List[str]]:
        """Check for missing critical fields."""
        issues = []
        required_fields = ["id", "company_name", "title", "description", "date", "event_type", "market"]
        
        for field in required_fields:
            if not record.get(field):
                issues.append(f"MISSING_{field.upper()}")
        
        return len(issues) == 0, issues
    
    @staticmethod
    def check_format_validity(record: Dict) -> Tuple[bool, List[str]]:
        """Check field format validity."""
        issues = []
        
        # Event type validation
        if record.get("event_type") and record["event_type"] not in RuleBasedChecker.VALID_EVENT_TYPES:
            issues.append("INVALID_EVENT_TYPE")
        
        # Market validation
        if record.get("market") and record["market"] not in RuleBasedChecker.VALID_MARKETS:
            issues.append("INVALID_MARKET")
        
        # Date validation
        if record.get("date"):
            try:
                event_date = datetime.fromisoformat(record["date"].replace('Z', '+00:00'))
                if event_date > datetime.now():
                    issues.append("FUTURE_DATE")
            except (ValueError, AttributeError):
                issues.append("INVALID_DATE_FORMAT")
        
        # URL validation
        if record.get("url") and not record["url"].startswith(("http://", "https://")):
            issues.append("INVALID_URL")
        
        return len(issues) == 0, issues
    
    @staticmethod
    def check_freshness(record: Dict) -> Tuple[bool, List[str]]:
        """Check if event is stale."""
        issues = []
        
        if record.get("date"):
            try:
                event_date = datetime.fromisoformat(record["date"].replace('Z', '+00:00'))
                age_days = (datetime.now() - event_date).days
                
                if age_days > RuleBasedChecker.MAX_EVENT_AGE:
                    issues.append("STALE_EVENT")
            except (ValueError, AttributeError):
                pass
        
        return len(issues) == 0, issues
    
    @staticmethod
    def check_text_length(record: Dict) -> Tuple[bool, List[str]]:
        """Check title and description length."""
        issues = []
        
        title = record.get("title", "")
        description = record.get("description", "")
        
        if title and len(title) < 10:
            issues.append("TITLE_TOO_SHORT")
        if description and len(description) < 20:
            issues.append("DESCRIPTION_TOO_SHORT")
        if title and len(title) > 500:
            issues.append("TITLE_TOO_LONG")
        if description and len(description) > 5000:
            issues.append("DESCRIPTION_TOO_LONG")
        
        return len(issues) == 0, issues
    
    @staticmethod
    def run_all_checks(record: Dict) -> Dict:
        """Run all rule-based checks and return comprehensive result."""
        all_issues = []
        
        _, issues = RuleBasedChecker.check_null_fields(record)
        all_issues.extend(issues)
        
        _, issues = RuleBasedChecker.check_format_validity(record)
        all_issues.extend(issues)
        
        _, issues = RuleBasedChecker.check_freshness(record)
        all_issues.extend(issues)
        
        _, issues = RuleBasedChecker.check_text_length(record)
        all_issues.extend(issues)
        
        return {
            "record_id": record.get("id"),
            "passed": len(all_issues) == 0,
            "rule_issues": all_issues,
            "issue_count": len(all_issues),
            "check_type": "rule-based"
        }


def create_rule_vs_llm_split_decision() -> Dict:
    """
    Decision matrix: which checks are rule-based vs LLM-based.
    
    RULE-BASED (deterministic, always use):
    - Null checks: missing critical fields
    - Format validation: invalid event_type, market, date, URL
    - Freshness: stale events (>90 days)
    - Text length: too short/long
    
    LLM-BASED (semantic, contextual):
    - Semantic accuracy: does description match event_type?
    - Entity resolution: is company_name plausible given content?
    - Source credibility: is this real news or marketing/duplicate?
    - Contextual freshness: is old data being re-surfaced?
    """
    return {
        "rule_based_checks": [
            "NULL_FIELD_VALIDATION",
            "FORMAT_VALIDITY",
            "FRESHNESS_CHECK",
            "TEXT_LENGTH_VALIDATION"
        ],
        "llm_based_checks": [
            "SEMANTIC_ACCURACY",
            "ENTITY_RESOLUTION",
            "SOURCE_CREDIBILITY",
            "CONTEXTUAL_RELEVANCE"
        ],
        "rationale": {
            "NULL_FIELD_VALIDATION": "Deterministic, no ambiguity. Rules are fastest and most reliable.",
            "FORMAT_VALIDITY": "Enumerated values (event_type, market) = rule-based. Dates parse/validate = rule-based.",
            "FRESHNESS_CHECK": "Hard cutoff (>90 days) = rule-based. Soft recency judgment = LLM.",
            "TEXT_LENGTH_VALIDATION": "Character counts = rule-based.",
            "SEMANTIC_ACCURACY": "Does 'Product Launch' description actually describe a launch? Requires language understanding.",
            "ENTITY_RESOLUTION": "Is 'TechCorp' mentioned in description plausible? Edge cases (subsidiaries, name variants) = LLM.",
            "SOURCE_CREDIBILITY": "Is Reuters article real news or syndicated/duplicate? Requires NLP + external knowledge.",
            "CONTEXTUAL_RELEVANCE": "Is this event still relevant to current market? Requires understanding of business context."
        }
    }
