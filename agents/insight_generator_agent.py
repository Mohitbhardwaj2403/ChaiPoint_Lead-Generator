"""
agents/insight_generator_agent.py
-----------------------------------
InsightGeneratorAgent — OpenAI GPT-4o Edition
(switched from Claude to OpenAI since Anthropic key is invalid)
"""

import os
import json
import time
from typing import List
from openai import OpenAI
from models.schemas import CompanyLead, LeadScore


class InsightGeneratorAgent:

    def __init__(self):
        self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
        self.model  = "gpt-4o"
        print("✅ InsightGeneratorAgent initialized (using OpenAI GPT-4o)")

    def generate_insights(self, leads: List[CompanyLead]) -> List[CompanyLead]:
        print(f"\n🤖 InsightGeneratorAgent: Generating AI insights for {len(leads)} companies")
        for i, lead in enumerate(leads):
            print(f"   [{i+1}/{len(leads)}] Analyzing {lead.company_name}...")
            try:
                self._generate_for_lead(lead)
            except Exception as e:
                print(f"   ⚠️  OpenAI error for {lead.company_name}: {e}")
                self._fallback_scoring(lead)
            time.sleep(0.3)
        return leads

    def _generate_for_lead(self, lead: CompanyLead) -> None:
        contacts_str = ", ".join([f"{c.name} ({c.role})" for c in lead.contacts]) or "Unknown"

        prompt = f"""
You are a senior B2B sales strategist for Chai Point India tea vending machines.
Analyze this company and return ONLY valid JSON, no extra text.

COMPANY:
- Name: {lead.company_name}
- Location: {lead.location}
- Industry: {lead.industry.value}
- Employees: ~{lead.estimated_employees}
- Machines Recommended: {lead.machines_required}
- Contacts: {contacts_str}

SCORING RULES:
- High:   400+ employees, Tech/Consulting/Finance industry
- Medium: 100-400 employees, any corporate industry
- Low:    under 100 employees or unclear company

Return this JSON:
{{
  "lead_score": "High" | "Medium" | "Low",
  "lead_score_reason": "1-2 sentence explanation",
  "sales_approach": "Specific pitch strategy for this company (2-3 sentences)",
  "key_selling_points": ["point 1", "point 2", "point 3"]
}}
"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.3,
        )
        raw  = response.choices[0].message.content.strip()
        raw  = raw.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)

        score_map = {"High": LeadScore.HIGH, "Medium": LeadScore.MEDIUM, "Low": LeadScore.LOW}
        lead.lead_score          = score_map.get(data.get("lead_score", "Medium"), LeadScore.MEDIUM)
        lead.lead_score_reason   = data.get("lead_score_reason", "")
        lead.sales_approach      = data.get("sales_approach", "")
        lead.key_selling_points  = data.get("key_selling_points", [])
        print(f"      → {lead.lead_score.value}: {lead.lead_score_reason[:60]}...")

    def _fallback_scoring(self, lead: CompanyLead) -> None:
        n = lead.estimated_employees
        if n >= 400:
            lead.lead_score        = LeadScore.HIGH
            lead.lead_score_reason = f"Large workforce of {n:,} employees ensures high daily chai demand."
        elif n >= 100:
            lead.lead_score        = LeadScore.MEDIUM
            lead.lead_score_reason = f"Mid-sized company with {n:,} employees, good revenue potential."
        else:
            lead.lead_score        = LeadScore.LOW
            lead.lead_score_reason = f"Smaller office with {n:,} employees, lower volume."

        lead.sales_approach     = "Contact Admin/HR Manager. Offer 2-week free trial. Highlight zero maintenance."
        lead.key_selling_points = [
            f"Save Rs.{n*15:,}/month vs external tea vendors",
            "Zero maintenance — Chai Point handles everything",
            "Improves employee productivity and satisfaction",
        ]

    def generate_batch_summary(self, leads: List[CompanyLead]) -> str:
        high   = sum(1 for l in leads if l.lead_score == LeadScore.HIGH)
        medium = sum(1 for l in leads if l.lead_score == LeadScore.MEDIUM)
        low    = sum(1 for l in leads if l.lead_score == LeadScore.LOW)
        total_machines = sum(l.machines_required for l in leads)
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": f"""
Write a 2-sentence executive summary for Chai Point sales team.
Data: {len(leads)} companies analyzed, {high} high-priority, {medium} medium, {low} low leads.
Total vending machines opportunity: {total_machines}.
Be specific and action-oriented.
"""}],
                max_tokens=150,
                temperature=0.3,
            )
            return response.choices[0].message.content.strip()
        except Exception:
            return (f"Analyzed {len(leads)} companies. Found {high} high-priority leads "
                    f"representing {total_machines} total vending machine installations.")
