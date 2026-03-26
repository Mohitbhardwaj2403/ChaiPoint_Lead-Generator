"""
agents/pipeline.py
-------------------
LeadGenerationPipeline
-----------------------
Orchestrates all 6 agents including the new LangChain AI Agent.

Pipeline flow:
  LeadFinderAgent         <- SerpAPI (live) or sample dataset
        |
  EmployeeEstimatorAgent
        |
  MachinePredictorAgent
        |
  ContactFinderAgent      <- Hunter.io (live) or synthetic
        |
  LangChain AI Agent      <- NEW: generate_full_lead_score()
        |
  InsightGeneratorAgent   <- Claude AI final scoring
        |
  Final LeadResponse
"""

import os
import time
from typing import List
from models.schemas import CompanyLead, LeadRequest, LeadResponse, LeadScore

# Import the correct LeadFinderAgent based on available API keys
import os as _os
if _os.environ.get('SERPAPI_KEY', '') and _os.environ.get('USE_LIVE_DATA', 'true').lower() == 'true':
    from agents.lead_finder_agent import LeadFinderAgent
else:
    from agents.lead_finder import LeadFinderAgent
from agents.employee_estimator_agent import EmployeeEstimatorAgent
from agents.machine_predictor_agent  import MachinePredictorAgent
from agents.contact_finder_agent     import ContactFinderAgent
from agents.insight_generator_agent  import InsightGeneratorAgent
from agents.ai_agent                 import generate_ai_insight, generate_full_lead_score


class LeadGenerationPipeline:
    """
    Runs all agents in sequence to produce a complete LeadResponse.
    Automatically uses live APIs when keys are present in .env
    """

    def __init__(self, use_sample_data: bool = None):
        if use_sample_data is None:
            has_serpapi = bool(os.environ.get("SERPAPI_KEY", ""))
            use_live    = os.environ.get("USE_LIVE_DATA", "true").lower() == "true"
            use_sample_data = not (has_serpapi and use_live)

        has_hunter    = bool(os.environ.get("HUNTER_API_KEY", ""))
        has_anthropic = bool(os.environ.get("ANTHROPIC_API_KEY", ""))

        print("\n" + "="*56)
        print("  Chai Point Lead Generation Pipeline")
        print("="*56)
        print(f"  Mode     : {'LIVE (SerpAPI + Hunter.io)' if not use_sample_data else 'Sample Data'}")
        print(f"  SerpAPI  : {'Connected' if not use_sample_data else 'Off'}")
        print(f"  Hunter.io: {'Connected' if has_hunter else 'Off'}")
        print(f"  LangChain: Connected")
        print(f"  Claude AI: {'Connected' if has_anthropic else 'Fallback mode'}")
        print("="*56)

        self.lead_finder        = LeadFinderAgent()
        self.employee_estimator = EmployeeEstimatorAgent()
        self.machine_predictor  = MachinePredictorAgent()
        self.contact_finder     = ContactFinderAgent()
        self.insight_generator  = InsightGeneratorAgent()

    def run(self, request: LeadRequest) -> LeadResponse:
        t0 = time.time()

        # Stage 1: Discover companies
        leads: List[CompanyLead] = self.lead_finder.find_leads(request)
        if not leads:
            return LeadResponse(
                total_leads=0,
                leads=[],
                summary="No companies found. Try broadening your filters.",
            )

        # Stage 2: Validate employee counts
        leads = self.employee_estimator.estimate(leads)

        # Stage 3: Calculate machines needed
        leads = self.machine_predictor.predict(leads)

        # Stage 4: Find real contacts via Hunter.io
        leads = self.contact_finder.find_contacts(leads)

        # Stage 5a: LangChain AI Agent enrichment
        print("\n LangChain AI Agent: Enriching leads...")
        for lead in leads:
            try:
                lc = generate_full_lead_score(
                    company     = lead.company_name,
                    employees   = lead.estimated_employees,
                    location    = lead.location,
                    industry    = lead.industry.value,
                    website     = lead.website or "",
                    description = lead.description or "",
                )
                if lc.get("selling_points"):
                    lead.key_selling_points = lc["selling_points"]
                print(f"   {lead.company_name}: LangChain score={lc['lead_score']} | machines={lc['machines']}")
            except Exception as e:
                print(f"   LangChain skipped for {lead.company_name}: {e}")

        # Stage 5b: Claude InsightGenerator final scoring
        leads = self.insight_generator.generate_insights(leads)

        # Sort: High -> Medium -> Low
        order = {LeadScore.HIGH: 0, LeadScore.MEDIUM: 1, LeadScore.LOW: 2}
        leads.sort(key=lambda l: order[l.lead_score])

        # Batch summary
        summary = self.insight_generator.generate_batch_summary(leads)

        elapsed = time.time() - t0
        print(f"\nPipeline complete in {elapsed:.1f}s - {len(leads)} leads")
        print("="*56 + "\n")

        return LeadResponse(
            total_leads=len(leads),
            leads=leads,
            summary=summary,
        )
