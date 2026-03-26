"""
ChaiPoint Lead Generation Pipeline
------------------------------------
Orchestrates all 5 agents in sequence:
1. LeadFinderAgent → finds companies
2. EmployeeEstimatorAgent → estimates headcount
3. MachinePredictorAgent → recommends machines
4. ContactFinderAgent → identifies decision maker
5. InsightGeneratorAgent → AI scoring + sales insights

Then saves results to database.
"""

import time
from typing import List, Dict, Optional
from agents.lead_finder import LeadFinderAgent
from agents.employee_estimator import EmployeeEstimatorAgent
from agents.machine_predictor import MachinePredictorAgent
from agents.contact_finder import ContactFinderAgent
from agents.insight_generator import InsightGeneratorAgent
from database.models import Company, get_engine, get_session, init_db


class LeadGenerationPipeline:
    """
    Full pipeline that runs all agents and saves results.
    
    Usage:
        pipeline = LeadGenerationPipeline()
        results = pipeline.run(cities=["Delhi", "Bangalore"], limit=10)
    """

    def __init__(self, anthropic_api_key: str = None, use_ai: bool = True):
        """
        Args:
            anthropic_api_key: Your Anthropic API key
            use_ai: Set False to skip LLM calls (uses rule-based scoring instead)
        """
        self.use_ai = use_ai
        
        # Initialize all agents
        self.lead_finder    = LeadFinderAgent()
        self.emp_estimator  = EmployeeEstimatorAgent()
        self.machine_pred   = MachinePredictorAgent()
        self.contact_finder = ContactFinderAgent()
        
        if use_ai:
            try:
                self.insight_gen = InsightGeneratorAgent(api_key=anthropic_api_key)
            except ValueError as e:
                print(f"Warning: {e}. Falling back to rule-based scoring.")
                self.insight_gen = None
                self.use_ai = False
        else:
            self.insight_gen = None

        # Setup database
        self.engine  = get_engine()
        init_db(self.engine)

    def run(self, cities: List[str] = None, limit: int = None) -> List[Dict]:
        """
        Runs the complete pipeline end-to-end.
        
        Args:
            cities: Which cities to search (default: all configured cities)
            limit: Max companies to process (useful for testing)
            
        Returns:
            List of fully enriched company dicts
        """
        print("\n" + "="*60)
        print("  CHAI POINT LEAD GENERATION PIPELINE STARTED")
        print("="*60 + "\n")

        # ── Step 1: Find companies ──────────────────────────────
        print("STEP 1/5: Finding Companies...")
        if cities:
            self.lead_finder.cities = cities
        companies = self.lead_finder.find_companies(limit=limit)
        print(f"         Found: {len(companies)} companies\n")

        # ── Process each company through remaining agents ───────
        results = []
        for i, company in enumerate(companies, 1):
            print(f"--- Processing [{i}/{len(companies)}]: {company['name']} ---")
            
            # Step 2: Estimate employees
            company = self.emp_estimator.estimate(company)
            
            # Step 3: Predict machines needed
            company = self.machine_pred.predict(company)
            
            # Step 4: Find contact person
            company = self.contact_finder.find_contact(company)
            
            # Step 5: Generate AI insights
            if self.use_ai and self.insight_gen:
                company = self.insight_gen.generate(company)
                time.sleep(0.5)  # Rate limiting
            else:
                company = self._fallback_insights(company)
            
            results.append(company)
            print()

        # ── Save to database ────────────────────────────────────
        print("Saving results to database...")
        self._save_to_db(results)
        
        print("\n" + "="*60)
        print(f"  PIPELINE COMPLETE! Processed {len(results)} leads.")
        print("="*60 + "\n")
        
        return results

    def _fallback_insights(self, company: Dict) -> Dict:
        """Rule-based insights when LLM is not available."""
        employees = company.get("employee_count", 0)
        industry  = company.get("industry", "Corporate")
        city      = company.get("city", "India")
        machines  = company.get("machines_recommended", 1)

        if employees >= 500:
            score = "High"
        elif employees >= 150:
            score = "Medium"
        else:
            score = "Low"

        company["lead_score"]      = score
        company["why_good_target"] = (
            f"{company['name']} is a {industry} company in {city} with "
            f"~{employees} employees. With {machines} vending machine(s), "
            f"they represent a strong opportunity for daily chai consumption at scale."
        )
        company["sales_approach"]  = (
            f"Contact {company.get('contact_name','the Admin Manager')} "
            f"({company.get('contact_role','Admin Manager')}) via LinkedIn. "
            f"Lead with a free 1-week trial offer and ROI calculator showing cost savings vs. "
            f"canteen/delivery alternatives."
        )
        return company

    def _save_to_db(self, companies: List[Dict]):
        """Saves all processed companies to the database."""
        session = get_session(self.engine)
        saved   = 0
        
        try:
            for c in companies:
                # Check if company already exists (avoid duplicates)
                existing = session.query(Company).filter_by(name=c["name"]).first()
                if existing:
                    # Update existing record
                    for key, val in c.items():
                        if hasattr(existing, key):
                            setattr(existing, key, val)
                else:
                    # Create new record
                    db_company = Company(
                        name                 = c.get("name"),
                        city                 = c.get("city"),
                        industry             = c.get("industry"),
                        website              = c.get("website"),
                        address              = c.get("address"),
                        linkedin_url         = c.get("linkedin_url"),
                        employee_count       = c.get("employee_count", 0),
                        employee_source      = c.get("employee_source"),
                        machines_recommended = c.get("machines_recommended", 1),
                        contact_name         = c.get("contact_name"),
                        contact_role         = c.get("contact_role"),
                        contact_linkedin     = c.get("contact_linkedin"),
                        lead_score           = c.get("lead_score"),
                        why_good_target      = c.get("why_good_target"),
                        sales_approach       = c.get("sales_approach"),
                    )
                    session.add(db_company)
                    saved += 1
            
            session.commit()
            print(f"Saved {saved} new records to database.")
        
        except Exception as e:
            session.rollback()
            print(f"Database error: {e}")
        finally:
            session.close()

    def get_all_leads(self) -> List[Dict]:
        """Retrieves all saved leads from the database."""
        session = get_session(self.engine)
        try:
            companies = session.query(Company).all()
            return [c.to_dict() for c in companies]
        finally:
            session.close()
