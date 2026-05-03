"""
Part 5: Evaluation Harness and Observability
Measure LLM check accuracy against labeled eval sets.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple
from dataclasses import dataclass

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent))
from evals.eval_sets import (
    SEMANTIC_ACCURACY_EVALS,
    ENTITY_RESOLUTION_EVALS,
    SOURCE_CREDIBILITY_EVALS
)


@dataclass
class EvalMetrics:
    """Metrics for a single eval set."""
    check_type: str
    precision: float
    recall: float
    f1_score: float
    accuracy: float
    samples_correct: int
    samples_total: int
    
    def __str__(self) -> str:
        return f"""
{self.check_type}:
  Precision: {self.precision:.3f}
  Recall: {self.recall:.3f}
  F1 Score: {self.f1_score:.3f}
  Accuracy: {self.accuracy:.3f}
  Correct: {self.samples_correct}/{self.samples_total}
"""


class EvalHarness:
    """
    Harness for evaluating LLM quality checks.
    Compares prompt outputs against ground truth labels.
    """
    
    def __init__(self):
        self.results = {}
    
    def evaluate_semantic_accuracy(self, predictions: List[Dict]) -> EvalMetrics:
        """
        Evaluate semantic accuracy check.
        
        Args:
            predictions: List of [{"id": "...", "status": "PASS|FAIL|AMBIGUOUS"}]
        
        Returns:
            EvalMetrics object with precision, recall, F1, accuracy
        """
        return self._evaluate_check(
            "Semantic Accuracy",
            SEMANTIC_ACCURACY_EVALS,
            predictions
        )
    
    def evaluate_entity_resolution(self, predictions: List[Dict]) -> EvalMetrics:
        """Evaluate entity resolution check."""
        return self._evaluate_check(
            "Entity Resolution",
            ENTITY_RESOLUTION_EVALS,
            predictions
        )
    
    def evaluate_source_credibility(self, predictions: List[Dict]) -> EvalMetrics:
        """Evaluate source credibility check."""
        return self._evaluate_check(
            "Source Credibility",
            SOURCE_CREDIBILITY_EVALS,
            predictions
        )
    
    def _evaluate_check(self, check_name: str, eval_set: List[Dict], 
                       predictions: List[Dict]) -> EvalMetrics:
        """
        Generic evaluation logic.
        """
        # Create prediction dict keyed by ID for fast lookup
        pred_dict = {p["id"]: p.get("status", "UNKNOWN") for p in predictions}
        
        # Compare predictions to ground truth
        correct = 0
        true_positives = 0  # Correct pass predictions
        false_positives = 0  # Predicted pass, should fail
        false_negatives = 0  # Predicted fail, should pass
        
        for sample in eval_set:
            sample_id = sample.get("id")
            ground_truth = sample.get("ground_truth", "UNKNOWN")
            prediction = pred_dict.get(sample_id, "UNKNOWN")
            
            if prediction == ground_truth:
                correct += 1
                if prediction in ["PASS", "CREDIBLE_NOVEL"]:
                    true_positives += 1
            else:
                if prediction in ["PASS", "CREDIBLE_NOVEL"] and ground_truth not in ["PASS", "CREDIBLE_NOVEL"]:
                    false_positives += 1
                elif prediction not in ["PASS", "CREDIBLE_NOVEL"] and ground_truth in ["PASS", "CREDIBLE_NOVEL"]:
                    false_negatives += 1
        
        # Calculate metrics
        accuracy = correct / len(eval_set) if eval_set else 0
        precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0
        recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        return EvalMetrics(
            check_type=check_name,
            precision=precision,
            recall=recall,
            f1_score=f1,
            accuracy=accuracy,
            samples_correct=correct,
            samples_total=len(eval_set)
        )
    
    def run_all_evals(self, eval_results: Dict[str, List[Dict]]) -> Dict[str, EvalMetrics]:
        """
        Run all evaluations and return results.
        
        Args:
            eval_results: {
                "semantic_accuracy": [predictions],
                "entity_resolution": [predictions],
                "source_credibility": [predictions]
            }
        
        Returns:
            {check_name: EvalMetrics, ...}
        """
        results = {}
        
        if "semantic_accuracy" in eval_results:
            results["semantic_accuracy"] = self.evaluate_semantic_accuracy(
                eval_results["semantic_accuracy"]
            )
        
        if "entity_resolution" in eval_results:
            results["entity_resolution"] = self.evaluate_entity_resolution(
                eval_results["entity_resolution"]
            )
        
        if "source_credibility" in eval_results:
            results["source_credibility"] = self.evaluate_source_credibility(
                eval_results["source_credibility"]
            )
        
        return results
    
    def print_report(self, results: Dict[str, EvalMetrics]) -> None:
        """Print evaluation report."""
        print("\n" + "="*70)
        print("EVALUATION REPORT")
        print("="*70)
        
        for check_name, metrics in results.items():
            print(metrics)
        
        # Average metrics
        if results:
            avg_precision = sum(m.precision for m in results.values()) / len(results)
            avg_recall = sum(m.recall for m in results.values()) / len(results)
            avg_f1 = sum(m.f1_score for m in results.values()) / len(results)
            
            print("\nAverage Metrics Across All Checks:")
            print(f"  Precision: {avg_precision:.3f}")
            print(f"  Recall: {avg_recall:.3f}")
            print(f"  F1 Score: {avg_f1:.3f}")
        
        print("="*70 + "\n")


class FailureAnalysis:
    """Analyze worst failures from eval sets."""
    
    @staticmethod
    def get_worst_failures(check_name: str, predictions: List[Dict], 
                          eval_set: List[Dict], k: int = 5) -> List[Dict]:
        """
        Identify worst k failures.
        
        Args:
            check_name: Name of check (for display)
            predictions: List of predictions with confidence scores
            eval_set: List of labeled examples
            k: Number of worst failures to return
        
        Returns:
            List of failure cases with explanation slots
        """
        # Create prediction dict
        pred_dict = {p["id"]: p for p in predictions}
        
        # Find mismatches
        mismatches = []
        for sample in eval_set:
            sample_id = sample.get("id")
            ground_truth = sample.get("ground_truth")
            prediction = pred_dict.get(sample_id, {})
            pred_status = prediction.get("status", "UNKNOWN")
            pred_confidence = prediction.get("confidence", 0)
            
            if pred_status != ground_truth:
                mismatches.append({
                    "id": sample_id,
                    "ground_truth": ground_truth,
                    "predicted": pred_status,
                    "confidence": pred_confidence,
                    "sample": sample,
                    "error_severity": abs(pred_confidence - (1.0 if pred_status == ground_truth else 0.0))
                })
        
        # Sort by error severity and return top k
        worst = sorted(mismatches, key=lambda x: x["error_severity"], reverse=True)[:k]
        return worst


def generate_failure_analysis_report(worst_failures: List[Dict]) -> str:
    """Generate markdown report of failure analysis."""
    report = """
# Failure Analysis: LLM Check Misclassifications

## Worst Failures (Top 5)

"""
    
    for i, failure in enumerate(worst_failures, 1):
        report += f"""
### Failure {i}: {failure['id']}

**Ground Truth**: {failure['ground_truth']}  
**Predicted**: {failure['predicted']}  
**Confidence**: {failure['confidence']:.2f}  
**Error Severity**: {failure['error_severity']:.2f}

**Analysis**:  
Why did the model get this wrong?
- Consider the sample characteristics
- Was the prompt ambiguous for this edge case?
- Should this sample be marked AMBIGUOUS instead?

**Recommendation**:  
- Revise prompt to better capture this edge case
- Add similar examples to training/eval set
- Consider higher confidence thresholds
- Escalate to human review for this category
"""
    
    return report


if __name__ == "__main__":
    harness = EvalHarness()
    
    # Mock predictions (in production, these come from LLM)
    mock_predictions_semantic = [
        {"id": f"eval_sem_{i:03d}", "status": "PASS", "confidence": 0.9}
        for i in range(1, 6)
    ]
    
    # Run evaluation
    results = harness.run_all_evals({
        "semantic_accuracy": mock_predictions_semantic
    })
    
    harness.print_report(results)
    print("✓ Eval harness ready for integration with LLM checks")
