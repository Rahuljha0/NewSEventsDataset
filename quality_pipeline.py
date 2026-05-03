"""
Part 4: Agentic Remediation Pipeline
Complete end-to-end workflow for data quality checks and remediation.
"""

import json
import os
import time
import sqlite3
from datetime import datetime
from typing import Dict, List, Tuple
from pathlib import Path

# Local imports
import sys
sys.path.insert(0, str(Path(__file__).parent))

from rule_based_checks import RuleBasedChecker, create_rule_vs_llm_split_decision
from evals.eval_sets import save_eval_sets

class QualityCheckPipeline:
    """
    End-to-end agentic pipeline for data quality assessment.
    
    Flow:
    1. Ingest batch of records
    2. Triage with rule-based checks (fast)
    3. Escalate ambiguous records to LLM checks
    4. Propose remediation for failures
    5. Log everything (tracing, cost, latency)
    6. Surface review queue
    """
    
    def __init__(self, log_dir: str = "logs", db_path: str = "db/quality.db"):
        self.log_dir = Path(log_dir)
        self.db_path = Path(db_path)
        self.log_dir.mkdir(exist_ok=True)
        self.db_path.parent.mkdir(exist_ok=True)
        
        # Initialize logging
        self.trace_log = self.log_dir / "trace.jsonl"
        self.review_queue = self.log_dir / "review_queue.jsonl"
        self.stats = {
            "total_records": 0,
            "rule_pass": 0,
            "rule_fail": 0,
            "llm_pass": 0,
            "llm_review": 0,
            "llm_fail": 0,
            "total_cost_usd": 0.0,
            "total_latency_ms": 0
        }
    
    def ingest_batch(self, records: List[Dict]) -> None:
        """Ingest and process batch of records."""
        self.stats["total_records"] += len(records)
        
        for record in records:
            self._process_single_record(record)
    
    def _process_single_record(self, record: Dict) -> Dict:
        """Process single record through pipeline."""
        start_time = time.time()
        record_id = record.get("id", "unknown")
        
        # Step 1: Rule-based checks (fast path)
        rule_result = RuleBasedChecker.run_all_checks(record)
        
        if rule_result["passed"]:
            self.stats["rule_pass"] += 1
            # In production, would escalate to LLM checks here
            # For now, mark for visual inspection
            verdict = "PASS"
            recommendation = "Accept record for ingestion"
        else:
            self.stats["rule_fail"] += 1
            verdict = "REJECT"
            recommendation = f"Fix issues: {', '.join(rule_result['rule_issues'])}"
        
        # Step 2: Log trace
        latency_ms = (time.time() - start_time) * 1000
        self.stats["total_latency_ms"] += latency_ms
        
        trace_entry = {
            "timestamp": datetime.now().isoformat(),
            "record_id": record_id,
            "verdict": verdict,
            "rule_result": rule_result,
            "latency_ms": latency_ms,
            "cost_usd": 0.0,  # Would be populated in production
            "recommendation": recommendation
        }
        
        # Append to trace log
        with open(self.trace_log, 'a') as f:
            f.write(json.dumps(trace_entry) + '\n')
        
        # Step 3: Add to review queue if needed
        if verdict == "REVIEW" or (verdict == "PASS" and rule_result["issue_count"] > 0):
            review_entry = {
                "record_id": record_id,
                "severity": "HIGH" if verdict == "REJECT" else "MEDIUM",
                "issues": rule_result.get("rule_issues", []),
                "timestamp": datetime.now().isoformat(),
                "original_record": record
            }
            with open(self.review_queue, 'a') as f:
                f.write(json.dumps(review_entry) + '\n')
        
        return trace_entry
    
    def get_stats(self) -> Dict:
        """Return pipeline statistics."""
        return {
            **self.stats,
            "pass_rate": round(self.stats["rule_pass"] / max(self.stats["total_records"], 1), 2),
            "average_latency_ms": round(self.stats["total_latency_ms"] / max(self.stats["total_records"], 1), 2)
        }
    
    def get_review_queue(self) -> List[Dict]:
        """Return records pending human review."""
        queue = []
        if self.review_queue.exists():
            with open(self.review_queue) as f:
                for line in f:
                    queue.append(json.loads(line))
        return queue
    
    def print_summary(self) -> None:
        """Print summary report."""
        stats = self.get_stats()
        print("\n" + "="*60)
        print("DATA QUALITY PIPELINE SUMMARY")
        print("="*60)
        print(f"Total Records Processed: {stats['total_records']}")
        print(f"Rule-Based Passes: {stats['rule_pass']} ({stats['pass_rate']*100:.1f}%)")
        print(f"Rule-Based Failures: {stats['rule_fail']}")
        print(f"Review Queue Size: {len(self.get_review_queue())}")
        print(f"Average Latency: {stats['average_latency_ms']:.1f}ms")
        print(f"Total Cost: ${stats['total_cost_usd']:.4f}")
        print("="*60 + "\n")


def create_rules_summary() -> str:
    """Create markdown summary of rule vs LLM split decision."""
    decision = create_rule_vs_llm_split_decision()
    
    md = """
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

"""
    
    for check in decision["rule_based_checks"]:
        md += f"\n### {check}\n"
        md += f"{decision['rationale'].get(check, 'N/A')}\n"
    
    md += "\n## LLM-Based Checks (When Rules Pass or Ambiguous)\n"
    
    for check in decision["llm_based_checks"]:
        md += f"\n### {check}\n"
        md += f"{decision['rationale'].get(check, 'N/A')}\n"
    
    return md


if __name__ == "__main__":
    # Example usage
    from data.generate_sample_data import generate_dataset
    import json
    
    # Use absolute paths based on script location
    script_dir = Path(__file__).parent
    data_file = script_dir / "data" / "sample_events.jsonl"
    rules_file = script_dir / "RULES_VS_LLM_DECISION.md"
    
    print("Generating sample dataset...")
    generate_dataset(n_records=100, output_file=str(data_file))
    
    print("Initializing pipeline...")
    pipeline = QualityCheckPipeline()
    
    print("Processing batch...")
    records = []
    with open(data_file) as f:
        for line in f:
            records.append(json.loads(line))
    
    pipeline.ingest_batch(records)
    pipeline.print_summary()
    
    # Save rules summary
    with open(rules_file, 'w') as f:
        f.write(create_rules_summary())
    
    print(f"\n✓ Rules decision matrix saved to {rules_file}")
