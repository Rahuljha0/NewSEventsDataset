"""
Part 6: Automated Monitoring (LLM-Aware)
Continuous monitoring of data quality and cost management.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List


class MonitoringConfiguration:
    """Configuration for quality monitoring."""
    
    # Which checks run where
    RUN_STRATEGY = {
        "rule_checks": {
            "frequency": "every_record",
            "cost": "negligible",
            "latency_ms": 2
        },
        "semantic_accuracy_check": {
            "frequency": "samples (10%)",
            "cost": "$0.0008/call",
            "latency_ms": 500,
            "model": "claude-3-haiku"
        },
        "entity_resolution_check": {
            "frequency": "samples (5%)",
            "cost": "$0.003/call",
            "latency_ms": 800,
            "model": "claude-3-sonnet"
        },
        "source_credibility_check": {
            "frequency": "samples (5%)",
            "cost": "$0.003/call",
            "latency_ms": 900,
            "model": "claude-3-sonnet"
        }
    }
    
    # Cost ceiling
    DAILY_COST_CEILING_USD = 5.00
    MONTHLY_COST_CEILING_USD = 100.00
    
    # Volume assumptions (per day)
    # Example: 50K records/day * 10% semantic = 5K calls
    EXPECTED_VOLUME_PER_DAY = 50000
    SAMPLE_RATES = {
        "semantic_accuracy": 0.10,  # 10% = 5K calls
        "entity_resolution": 0.05,  # 5% = 2.5K calls
        "source_credibility": 0.05  # 5% = 2.5K calls
    }


class CostCalculation:
    """Calculate API costs and stay within budget."""
    
    # Approximate costs per 1K tokens (as of April 2026)
    CLAUDE_HAIKU_INPUT = 0.80 / 1000  # $0.80 per 1M input tokens
    CLAUDE_HAIKU_OUTPUT = 2.40 / 1000  # $2.40 per 1M output tokens
    
    CLAUDE_SONNET_INPUT = 3.00 / 1000
    CLAUDE_SONNET_OUTPUT = 15.00 / 1000
    
    @classmethod
    def estimate_daily_cost(cls) -> Dict:
        """Estimate daily API cost based on volume and sampling."""
        config = MonitoringConfiguration()
        
        volume = config.EXPECTED_VOLUME_PER_DAY
        
        # Haiku-based checks (semantic accuracy)
        haiku_calls = int(volume * config.SAMPLE_RATES["semantic_accuracy"])
        haiku_cost = haiku_calls * 0.0008  # ~800 tokens per call, mixed input/output
        
        # Sonnet-based checks (entity resolution, credibility)
        sonnet_calls = int(volume * (config.SAMPLE_RATES["entity_resolution"] + config.SAMPLE_RATES["source_credibility"]))
        sonnet_cost = sonnet_calls * 0.003  # ~1200 tokens per call
        
        total_daily = haiku_cost + sonnet_cost
        
        return {
            "haiku_calls": haiku_calls,
            "haiku_daily_cost": round(haiku_cost, 4),
            "sonnet_calls": sonnet_calls,
            "sonnet_daily_cost": round(sonnet_cost, 4),
            "total_daily_cost": round(total_daily, 4),
            "ceiling_daily": config.DAILY_COST_CEILING_USD,
            "within_budget": total_daily <= config.DAILY_COST_CEILING_USD,
            "monthly_projection": round(total_daily * 30, 2)
        }


class DriftDetection:
    """Detect prompt drift and model regressions."""
    
    @staticmethod
    def detect_prompt_drift(current_eval: Dict, baseline_eval: Dict, 
                            threshold: float = 0.05) -> Dict:
        """
        Detect if prompt performance has drifted vs. baseline.
        
        Args:
            current_eval: Current eval results (precision, recall, F1)
            baseline_eval: Baseline eval results for comparison
            threshold: Alert if drift > threshold (e.g., 5%)
        
        Returns:
            Drift report with flags
        """
        drift_report = {
            "check_type": current_eval.get("check_type", "unknown"),
            "baseline_f1": baseline_eval.get("f1_score", 0),
            "current_f1": current_eval.get("f1_score", 0),
            "f1_drift": abs(baseline_eval.get("f1_score", 0) - current_eval.get("f1_score", 0)),
            "drift_detected": False,
            "severity": "none"
        }
        
        drift_pct = drift_report["f1_drift"]
        
        if drift_pct > threshold:
            drift_report["drift_detected"] = True
            if drift_pct > threshold * 2:
                drift_report["severity"] = "CRITICAL"
            else:
                drift_report["severity"] = "WARNING"
        
        return drift_report


class AlertingLogic:
    """Determine what alerts to raise and where."""
    
    ALERT_CHANNELS = {
        "CRITICAL": ["Slack", "PagerDuty", "Dashboard", "Email"],
        "WARNING": ["Slack", "Dashboard"],
        "INFO": ["Dashboard", "Log"]
    }
    
    @staticmethod
    def get_alert_rule(alert_type: str) -> Dict:
        """Get alert rule and routing."""
        rules = {
            "high_failure_rate": {
                "condition": "Rule-based failure rate > 20%",
                "severity": "CRITICAL",
                "message": "Incoming data quality degradation detected",
                "action": "Pause ingestion; investigate source"
            },
            "llm_cost_exceeded": {
                "condition": "Daily cost > budget ceiling",
                "severity": "CRITICAL",
                "message": "LLM costs exceed daily budget",
                "action": "Reduce sample rates; escalate to team lead"
            },
            "prompt_drift": {
                "condition": "Check performance drift > 10%",
                "severity": "WARNING",
                "message": "LLM check performance regression detected",
                "action": "Review eval results; consider prompt revision"
            },
            "low_confidence": {
                "condition": "LLM outputs avg confidence < 0.6",
                "severity": "WARNING",
                "message": "LLM checks showing low confidence",
                "action": "Increase human review threshold"
            },
            "review_queue_backlog": {
                "condition": "Review queue > 500 records",
                "severity": "INFO",
                "message": "Review backlog growing",
                "action": "Notify data team to prioritize review"
            }
        }
        
        return rules.get(alert_type, {})


def create_monitoring_architecture() -> str:
    """Create monitoring architecture diagram (ASCII)."""
    return """
    ┌─────────────────────────────────────────────────┐
    │        Incoming News Events Data Feed           │
    └──────────────────┬──────────────────────────────┘
                       │
                       ▼
    ┌──────────────────────────────────────┐
    │  RULE-BASED CHECKS (Every Record)    │
    │  - Null field validation              │
    │  - Format validity                   │
    │  - Freshness check                   │
    │  - Text length                       │
    └──────────┬───────────────────────────┘
               │
        ┌──────┴──────┐
        │             │
        ▼ (PASS)      ▼ (FAIL)
    ┌─────────────┐  ┌─────────────┐
    │  LLM Checks │  │   REJECT    │
    │  (Samples)  │  │   & LOG     │
    └─────┬───────┘  └─────────────┘
          │
    ┌─────┴─────────────┬────────────────┐
    ▼                   ▼                ▼
┌─────────────┐  ┌──────────────┐  ┌──────────────┐
│ Semantic    │  │ Entity       │  │ Source       │
│ Accuracy    │  │ Resolution   │  │ Credibility  │
│ (Haiku)     │  │ (Sonnet)     │  │ (Sonnet)     │
│ Cost: $0001 │  │ Cost: $0003  │  │ Cost: $0003  │
└──────┬──────┘  └──────┬───────┘  └──────┬───────┘
       │                │                 │
       └────────────────┼─────────────────┘
                        │
                ┌───────▼────────┐
                │ AGGREGATE      │
                │ SCORE & VERDICT│
                └───────┬────────┘
                        │
             ┌──────────┼──────────┐
             │          │          │
             ▼          ▼          ▼
        ┌────────┐ ┌────────┐ ┌────────────────┐
        │ PASS   │ │REVIEW  │ │ REJECT/REMEDIATE
        │ Ingest │ │Human   │ │ Fix Proposed
        │        │ │Check   │ │
        └────────┘ └────────┘ └────────────────┘

    ┌──────────────────────────────────────────────────┐
    │         MONITORING & OBSERVABILITY LAYER         │
    ├──────────────────────────────────────────────────┤
    │ • Trace log (JSONL): every LLM call              │
    │ • Cost tracking: daily/monthly budgets           │
    │ • Drift detection: eval set re-runs (weekly)     │
    │ • Alerting: Slack, dashboard, PagerDuty         │
    │ • Review queue: backlog visible to team          │
    └──────────────────────────────────────────────────┘
"""


if __name__ == "__main__":
    # Print monitoring architecture
    print(create_monitoring_architecture())
    
    # Show cost calculation
    print("\n" + "="*70)
    print("COST CALCULATION & BUDGET ANALYSIS")
    print("="*70)
    
    cost = CostCalculation.estimate_daily_cost()
    for key, value in cost.items():
        print(f"{key}: {value}")
    
    # Show drift detection example
    print("\n" + "="*70)
    print("DRIFT DETECTION EXAMPLE")
    print("="*70)
    
    baseline = {"check_type": "semantic_accuracy", "f1_score": 0.92}
    current = {"check_type": "semantic_accuracy", "f1_score": 0.87}
    
    drift = DriftDetection.detect_prompt_drift(current, baseline)
    print(json.dumps(drift, indent=2))
    
    # Show alert rules
    print("\n" + "="*70)
    print("SAMPLE ALERT RULE: High Failure Rate")
    print("="*70)
    alert = AlertingLogic.get_alert_rule("high_failure_rate")
    print(json.dumps(alert, indent=2))
    
    print("\n✓ Monitoring configuration complete")
