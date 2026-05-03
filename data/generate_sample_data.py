"""
Generate synthetic news events dataset for quality assessment.
"""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

COMPANIES = [
    "TechCorp", "InvisionAI", "CloudServices Inc", "DataSystems Ltd",
    "NeuralNet Solutions", "QuantumLeap Inc", "SynergySoft", "VisionaryTech",
    "FutureNet Ltd", "Lighthouse Analytics"
]

EVENT_TYPES = [
    "Funding Round", "M&A", "Product Launch", "Partnership", "Acquisition",
    "IPO", "Bankruptcy", "Management Change", "Regulatory Action", "Expansion"
]

MARKETS = ["ANZ", "SEA", "APAC", "Global"]

SOURCES = ["Reuters", "Bloomberg", "TechCrunch", "VentureBeat", "WSJ", "Financial Times"]

def generate_event():
    """Generate a single news event record."""
    is_valid = random.random() > 0.3  # 70% valid, 30% with issues
    
    if is_valid:
        return {
            "id": f"evt_{random.randint(10000, 99999)}",
            "company_name": random.choice(COMPANIES),
            "event_type": random.choice(EVENT_TYPES),
            "title": f"{random.choice(COMPANIES)} announces {random.choice(['new partnership', 'funding', 'expansion', 'acquisition'])}",
            "description": f"Details about recent business developments and strategic initiatives from {random.choice(COMPANIES)}.",
            "date": (datetime.now() - timedelta(days=random.randint(0, 90))).isoformat(),
            "source": random.choice(SOURCES),
            "market": random.choice(MARKETS),
            "url": f"https://news.example.com/events/{random.randint(1000, 9999)}",
            "confidence_score": round(random.uniform(0.7, 1.0), 2)
        }
    else:
        # Introduce various data quality issues
        issues = random.sample([
            "missing_title",
            "missing_description",
            "invalid_event_type",
            "invalid_market",
            "invalid_date",
            "duplicate",
            "stale"
        ], k=random.randint(1, 3))
        
        event = {
            "id": f"evt_{random.randint(10000, 99999)}" if "duplicate" not in issues else f"evt_{random.randint(10000, 15000)}",
            "company_name": random.choice(COMPANIES) if random.random() > 0.2 else None,
            "event_type": random.choice(EVENT_TYPES) if "invalid_event_type" not in issues else "InvalidType",
            "title": f"{random.choice(COMPANIES)} announces..." if "missing_title" not in issues else "",
            "description": "Event details." if "missing_description" not in issues else "",
            "date": (datetime.now() - timedelta(days=random.randint(200, 500))).isoformat() if "stale" in issues else (datetime.now() - timedelta(days=random.randint(0, 90))).isoformat() if "invalid_date" not in issues else "2020-01-32",
            "source": random.choice(SOURCES),
            "market": random.choice(MARKETS) if "invalid_market" not in issues else "INVALID",
            "url": f"https://news.example.com/events/{random.randint(1000, 9999)}",
            "confidence_score": round(random.uniform(0.3, 0.6), 2),
            "quality_issues": issues
        }
        return event

def generate_dataset(n_records: int = 1000, output_file: str = "news_events.jsonl"):
    """Generate dataset and save to JSONL."""
    # Ensure output directory exists
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w') as f:
        for _ in range(n_records):
            event = generate_event()
            f.write(json.dumps(event) + '\n')
    
    print(f"Generated {n_records} records in {output_file}")

if __name__ == "__main__":
    generate_dataset(n_records=500)
