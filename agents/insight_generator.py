"""
InsightGeneratorAgent
----------------------
Uses Claude (Anthropic LLM) to generate:
- Lead score (High / Medium / Low)
- Why this company is a good target
- Suggested sales approach

This is the AI brain of the system.
"""

import os
import json
import anthropic
from typing import Dict


class InsightGeneratorAgent:
    """
    AI-powered agent that scores leads and writes sales insights.
    Uses Claude via Anthropic API.
    """

    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not set! "
                "Add it to your .env file or pass api_key= parameter."
            )
        self.client = anthropic.Anthropic(api_key=self.api_key)
        self.model  = "claude-sonnet-4-20250514"
        print("[InsightGeneratorAgent] Initialized with Claude AI")

    def generate(self, company: Dict) -> Dict:
        """
        Calls Claude to generate lead insights for one company.
        
        Args:
            company: Enriched company dict (with employee_count, machines_recommended, etc.)
            
        Returns:
            Company dict with lead_score, why_good_target, sales_approach added
        """
        prompt = self._build_prompt(company)
        
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=600,
                messages=[{"role": "user", "content": prompt}]
            )
            
            raw_text = response.content[0].text
            parsed   = self._parse_response(raw_text)
            
            company["lead_score"]      = parsed.get("lead_score", "Medium")
            company["why_good_target"] = parsed.get("why_good_target", "Large corporate office with regular chai consumption.")
            company["sales_approach"]  = parsed.get("sales_approach", "Contact HR Manager with a free trial offer.")
            
            print(f"  [InsightGenerator] {company['name']}: Score={company['lead_score']}")
            return company

        except Exception as e:
            # Fallback if API call fails
            print(f"  [InsightGenerator] API error for {company['name']}: {e}")
            company["lead_score"]      = self._rule_based_score(company)
            company["why_good_target"] = f"{company.get('industry','Corporate')} office in {company.get('city','India')} with approx {company.get('employee_count',100)} employees — high daily chai demand."
            company["sales_approach"]  = "Reach out to the Admin/HR Manager. Offer 1-week free trial to demonstrate machine ROI."
            return company

    def _build_prompt(self, company: Dict) -> str:
        """Constructs the prompt sent to Claude."""
        return f"""You are a B2B sales analyst for Chai Point, India's leading chai brand.
Chai Point installs tea vending machines in corporate offices.

Analyze this company and generate a sales lead profile:

Company: {company.get('name')}
City: {company.get('city')}
Industry: {company.get('industry')}
Website: {company.get('website')}
Estimated Employees: {company.get('employee_count')}
Recommended Vending Machines: {company.get('machines_recommended')}
Best Contact: {company.get('contact_name')} ({company.get('contact_role')})

Respond ONLY with a valid JSON object — no markdown, no extra text:
{{
  "lead_score": "High" or "Medium" or "Low",
  "why_good_target": "2-3 sentence explanation of why this company is a great lead",
  "sales_approach": "2-3 sentence actionable sales strategy for the sales rep"
}}

Scoring guide:
- High: >500 employees, IT/Finance/BPO industry, major city
- Medium: 150-500 employees, any corporate office
- Low: <150 employees or uncertain industry fit"""

    def _parse_response(self, text: str) -> Dict:
        """Parses Claude's JSON response safely."""
        # Strip any accidental markdown fences
        clean = text.strip()
        if clean.startswith("```"):
            clean = clean.split("```")[1]
            if clean.startswith("json"):
                clean = clean[4:]
        clean = clean.strip().rstrip("```")
        
        return json.loads(clean)

    def _rule_based_score(self, company: Dict) -> str:
        """Fallback scoring without LLM."""
        employees = company.get("employee_count", 0)
        if employees >= 500:
            return "High"
        elif employees >= 150:
            return "Medium"
        else:
            return "Low"
