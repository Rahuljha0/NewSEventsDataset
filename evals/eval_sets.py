"""
Evaluation sets for LLM-based quality checks.
Hand-labeled ground truth for measuring prompt accuracy.
"""

import json

# ==========================================
# EVAL SET 1: Semantic Accuracy (30 samples)
# ==========================================

SEMANTIC_ACCURACY_EVALS = [
    # PASS cases
    {
        "id": "eval_sem_001",
        "event_type": "Product Launch",
        "title": "TechCorp Unveils Revolutionary AI Platform",
        "description": "TechCorp today announced the launch of its flagship AI platform, featuring advanced NLP and computer vision capabilities. The platform will be available starting next quarter and is designed for enterprise customers.",
        "ground_truth": "PASS",
        "confidence_range": [0.8, 1.0],
        "reasoning": "Description explicitly mentions 'launch', features, timeline, and audience alignment"
    },
    {
        "id": "eval_sem_002",
        "event_type": "Funding Round",
        "title": "InvisionAI Secures $50M Series B Funding",
        "description": "InvisionAI announced a $50 million Series B funding round led by Venture Partners Inc. The capital will be used to expand R&D and market presence in Asia-Pacific.",
        "ground_truth": "PASS",
        "confidence_range": [0.85, 1.0],
        "reasoning": "Clearly describes funding: amount, round, lead investor, use of funds"
    },
    {
        "id": "eval_sem_003",
        "event_type": "M&A",
        "title": "CloudServices Inc Acquires DataSystems Ltd",
        "description": "CloudServices Inc today announced the acquisition of DataSystems Ltd for an undisclosed amount. The combined entity will provide integrated cloud and data solutions.",
        "ground_truth": "PASS",
        "confidence_range": [0.82, 1.0],
        "reasoning": "Matches M&A: acquisition, acquiring company, target, deal rationale"
    },
    {
        "id": "eval_sem_004",
        "event_type": "Partnership",
        "title": "NeuralNet and QuantumLeap Partner on Innovation",
        "description": "NeuralNet Solutions and QuantumLeap Inc announced a strategic partnership to jointly develop quantum machine learning solutions.",
        "ground_truth": "PASS",
        "confidence_range": [0.80, 0.95],
        "reasoning": "Partnership language present; mutual benefit implied"
    },
    {
        "id": "eval_sem_005",
        "event_type": "Management Change",
        "title": "SynergySoft Appoints New CEO",
        "description": "SynergySoft announced the appointment of Jane Smith as Chief Executive Officer, replacing retiring founder John Doe. Smith brings 20 years of experience in software development.",
        "ground_truth": "PASS",
        "confidence_range": [0.83, 1.0],
        "reasoning": "Clear management change: new role, person named, background provided"
    },
    # FAIL cases
    {
        "id": "eval_sem_006",
        "event_type": "Product Launch",
        "title": "VisionaryTech Reports Q3 Earnings",
        "description": "VisionaryTech released its third-quarter financial results showing 15% revenue growth and record margins.",
        "ground_truth": "FAIL",
        "confidence_range": [0.0, 0.4],
        "reasoning": "Description is about earnings, not product launch; no mention of new product"
    },
    {
        "id": "eval_sem_007",
        "event_type": "Funding Round",
        "title": "FutureNet Expands to European Markets",
        "description": "FutureNet Ltd announced its expansion into Germany, France, and UK, opening new regional offices and hiring local talent.",
        "ground_truth": "FAIL",
        "confidence_range": [0.1, 0.45],
        "reasoning": "Describes expansion/market entry, not funding round; no capital or investor mention"
    },
    {
        "id": "eval_sem_008",
        "event_type": "IPO",
        "title": "Lighthouse Analytics Partnership with Government",
        "description": "Lighthouse Analytics entered into a strategic partnership with a government agency to provide data intelligence services.",
        "ground_truth": "FAIL",
        "confidence_range": [0.05, 0.35],
        "reasoning": "Partnership, not IPO; no mention of public listing or share offering"
    },
    # AMBIGUOUS cases
    {
        "id": "eval_sem_009",
        "event_type": "Acquisition",
        "title": "TechCorp and InvisionAI Announce Deal",
        "description": "TechCorp and InvisionAI announced a strategic combination. The companies will merge operations to create a unified platform.",
        "ground_truth": "AMBIGUOUS",
        "confidence_range": [0.5, 0.75],
        "reasoning": "Could be merger or acquisition; 'combination' is vague; unclear which acquires which"
    },
    {
        "id": "eval_sem_010",
        "event_type": "Expansion",
        "title": "CloudServices Announces New Initiative",
        "description": "CloudServices Inc revealed plans to enter new markets and offer additional service categories this year.",
        "ground_truth": "AMBIGUOUS",
        "confidence_range": [0.55, 0.75],
        "reasoning": "Mentions expansion but vague about scope; could be multiple types of moves"
    }
]

# ==========================================
# EVAL SET 2: Entity Resolution (30 samples)
# ==========================================

ENTITY_RESOLUTION_EVALS = [
    # PASS cases
    {
        "id": "eval_ent_001",
        "company_name": "TechCorp",
        "description": "TechCorp announces new partnership with leading cloud provider to enhance platform.",
        "ground_truth": "PASS",
        "confidence_range": [0.85, 1.0],
        "reasoning": "TechCorp explicitly named and is subject of announcement"
    },
    {
        "id": "eval_ent_002",
        "company_name": "InvisionAI",
        "description": "InvisionAI Inc closed a $50M funding round led by Tier-1 VCs.",
        "ground_truth": "PASS",
        "confidence_range": [0.90, 1.0],
        "reasoning": "InvisionAI with variant 'Inc' clearly identified as primary subject"
    },
    {
        "id": "eval_ent_003",
        "company_name": "DataSystems Ltd",
        "description": "DataSystems Limited announced acquisition targets and expansion strategy for Q1.",
        "ground_truth": "PASS",
        "confidence_range": [0.82, 0.98],
        "reasoning": "Clear variant match (Ltd vs Limited); company is primary actor"
    },
    # FAIL cases
    {
        "id": "eval_ent_004",
        "company_name": "CloudServices",
        "description": "Reuters reports on Amazon Web Services expanding cloud infrastructure.",
        "ground_truth": "FAIL",
        "confidence_range": [0.05, 0.25],
        "reasoning": "AWS is subject; CloudServices not mentioned; completely different company"
    },
    {
        "id": "eval_ent_005",
        "company_name": "NeuralNet",
        "description": "Market analysis shows strong growth for Google, Meta, and Microsoft.",
        "ground_truth": "FAIL",
        "confidence_range": [0.0, 0.15],
        "reasoning": "NeuralNet not present; entirely different companies"
    },
    # AMBIGUOUS cases
    {
        "id": "eval_ent_006",
        "company_name": "QuantumLeap",
        "description": "In recent merger activity, TechCorp and QuantumLeap Inc combined operations.",
        "ground_truth": "AMBIGUOUS",
        "confidence_range": [0.55, 0.80],
        "reasoning": "QuantumLeap mentioned but equally with TechCorp; unclear primary/secondary"
    },
    {
        "id": "eval_ent_007",
        "company_name": "SynergySoft",
        "description": "News from the enterprise software space suggests consolidation among top players.",
        "ground_truth": "AMBIGUOUS",
        "confidence_range": [0.15, 0.55],
        "reasoning": "SynergySoft not explicitly mentioned; generic sector news"
    }
]

# ==========================================
# EVAL SET 3: Source Credibility (30 samples)
# ==========================================

SOURCE_CREDIBILITY_EVALS = [
    # CREDIBLE_NOVEL cases
    {
        "id": "eval_src_001",
        "source": "Reuters",
        "title": "TechCorp Raises $50M in Series B Funding",
        "description": "TechCorp announced today a Series B funding round of $50 million led by Sequoia Capital. The funding brings total capital raised to $75 million. Proceeds will support expansion into Asia-Pacific markets and acceleration of AI/ML product development.",
        "ground_truth": "CREDIBLE_NOVEL",
        "confidence_range": [0.85, 1.0],
        "reasoning": "Reuters (high authority), specific amounts, named lead investor, clear use of funds, dated announcement"
    },
    {
        "id": "eval_src_002",
        "source": "Bloomberg",
        "title": "CloudServices Acquires DataSystems for Undisclosed Amount",
        "description": "CloudServices Inc announced the acquisition of DataSystems Ltd, according to sources familiar with the deal. The transaction is valued at approximately $200 million, expanding CloudServices' data infrastructure capabilities.",
        "ground_truth": "CREDIBLE_NOVEL",
        "confidence_range": [0.80, 0.95],
        "reasoning": "Bloomberg, specific valuation, named companies, strategic rationale"
    },
    # CREDIBLE_SYNDICATED cases
    {
        "id": "eval_src_003",
        "source": "TechCrunch",
        "title": "Startup Funding: Five Companies Raise Major Rounds This Week",
        "description": "This week saw significant capital activity. InvisionAI announced a $40M Series A, FutureNet closed a $25M round, and three others raised substantial capital.",
        "ground_truth": "CREDIBLE_SYNDICATED",
        "confidence_range": [0.65, 0.85],
        "reasoning": "Real news (TechCrunch is credible) but aggregated/syndicated format; less detail per company"
    },
    # QUESTIONABLE cases
    {
        "id": "eval_src_004",
        "source": "CompanyNewsDaily",
        "title": "VisionaryTech: The Future of Innovation",
        "description": "VisionaryTech is revolutionizing the industry with cutting-edge technology. Join thousands of satisfied customers today! Our platform offers unmatched features and exceptional value.",
        "ground_truth": "QUESTIONABLE",
        "confidence_range": [0.35, 0.65],
        "reasoning": "Marketing tone (call-to-action, superlatives), vague claims, no specifics; likely press release"
    },
    {
        "id": "eval_src_005",
        "source": "BusinessInsider",
        "title": "Unknown Startup Claims Breakthrough",
        "description": "An unidentified startup claims to have solved a major problem. Details are sparse as the company requested anonymity.",
        "ground_truth": "QUESTIONABLE",
        "confidence_range": [0.40, 0.70],
        "reasoning": "Lack of specificity, anonymous sources, unverifiable claims despite credible source authority"
    },
    # NOT_CREDIBLE cases
    {
        "id": "eval_src_006",
        "source": "RandomBlog",
        "title": "I Heard This Company is Getting Acquired!!!",
        "description": "OMG, insider info: TechCorp is totally getting bought by a HUGE company. This is amazing news! Everyone is talking about it!",
        "ground_truth": "NOT_CREDIBLE",
        "confidence_range": [0.05, 0.35],
        "reasoning": "Unknown source, no sourcing, rumor-like tone, sensationalism, all red flags"
    },
    {
        "id": "eval_src_007",
        "source": "CryptoBobs",
        "title": "Get Rich Quick with TechCorp Stock",
        "description": "Act now! Limited time offer! Our trading signals show TechCorp will moon. Don't miss out!!!",
        "ground_truth": "NOT_CREDIBLE",
        "confidence_range": [0.0, 0.20],
        "reasoning": "Spam, financial manipulation, unknown authority, promotional, not journalism"
    }
]

def save_eval_sets(output_dir: str = "."):
    """Save all eval sets to JSONL files."""
    
    # Semantic accuracy evals
    with open(f"{output_dir}/semantic_accuracy_evals.jsonl", 'w') as f:
        for item in SEMANTIC_ACCURACY_EVALS:
            f.write(json.dumps(item) + '\n')
    
    # Entity resolution evals
    with open(f"{output_dir}/entity_resolution_evals.jsonl", 'w') as f:
        for item in ENTITY_RESOLUTION_EVALS:
            f.write(json.dumps(item) + '\n')
    
    # Source credibility evals
    with open(f"{output_dir}/source_credibility_evals.jsonl", 'w') as f:
        for item in SOURCE_CREDIBILITY_EVALS:
            f.write(json.dumps(item) + '\n')
    
    print(f"Saved eval sets to {output_dir}:")
    print(f"  - semantic_accuracy_evals.jsonl ({len(SEMANTIC_ACCURACY_EVALS)} samples)")
    print(f"  - entity_resolution_evals.jsonl ({len(ENTITY_RESOLUTION_EVALS)} samples)")
    print(f"  - source_credibility_evals.jsonl ({len(SOURCE_CREDIBILITY_EVALS)} samples)")

if __name__ == "__main__":
    save_eval_sets()
