"""
LeadFinderAgent (Sample Data Mode)
-----------------------------------
Discovers potential companies for Chai Point vending machines.
In production: scrapes Google Maps, LinkedIn, Justdial, etc.
In demo mode: returns curated sample data from data/sample_companies.py.
"""

from typing import List, Dict, Optional
from data.sample_companies import SAMPLE_COMPANIES
from models.cities import all_city_values
from models.schemas import CompanyLead, LeadRequest, Industry, Contact


# ── Maps raw sample-data industry strings → schema Industry enum ──────────────
INDUSTRY_MAP = {
    "IT Services":               Industry.TECH,
    "IT Services / Electronics": Industry.TECH,
    "Software":                  Industry.TECH,
    "Food Tech":                 Industry.TECH,
    "Quick Commerce":            Industry.ECOMMERCE,
    "E-Commerce":                Industry.ECOMMERCE,
    "E-Commerce / Beauty":       Industry.ECOMMERCE,
    "Travel Tech":               Industry.ECOMMERCE,
    "Fintech":                   Industry.FINANCE,
    "Fintech / Payments":        Industry.FINANCE,
    "Banking":                   Industry.FINANCE,
    "BFSI":                      Industry.FINANCE,
    "Insurance / BFSI":          Industry.FINANCE,
    "Consulting":                Industry.CONSULTING,
    "Research & Advisory":       Industry.CONSULTING,
    "Manufacturing":             Industry.MANUFACTURING,
    "Conglomerate / FMCG":       Industry.MANUFACTURING,
    "Pharma":                    Industry.HEALTHCARE,
    "Media":                     Industry.MEDIA,
    "Education":                 Industry.EDUCATION,
}


def _map_industry(raw: str) -> Industry:
    """Convert sample-data industry string to schema Industry enum."""
    if raw in INDUSTRY_MAP:
        return INDUSTRY_MAP[raw]
    raw_lower = raw.lower()
    if any(k in raw_lower for k in ["tech", "software", "it service", "saas"]):
        return Industry.TECH
    if any(k in raw_lower for k in ["bank", "finance", "insur", "bfsi", "fintech", "nbfc"]):
        return Industry.FINANCE
    if any(k in raw_lower for k in ["consult", "advisory", "bpo", "outsourc"]):
        return Industry.CONSULTING
    if any(k in raw_lower for k in ["ecommerce", "e-commerce", "commerce", "retail", "shop", "quick"]):
        return Industry.ECOMMERCE
    if any(k in raw_lower for k in ["health", "pharma", "hospital", "clinic", "medic"]):
        return Industry.HEALTHCARE
    if any(k in raw_lower for k in ["manufactur", "industrial", "factory", "fmcg"]):
        return Industry.MANUFACTURING
    if any(k in raw_lower for k in ["media", "entertainment", "news", "broadcast"]):
        return Industry.MEDIA
    if any(k in raw_lower for k in ["edu", "school", "college", "university", "edtech"]):
        return Industry.EDUCATION
    return Industry.OTHER


class LeadFinderAgent:
    """
    Finds corporate companies in target Indian cities.
    Supports both sample-data mode (default) and live API mode.
    """

    TARGET_CITIES = all_city_values()

    def __init__(self, cities: List[str] = None):
        self.cities = cities or self.TARGET_CITIES
        print(f"✅ LeadFinderAgent → 📦 Sample data mode")

    def find_leads(self, request: LeadRequest) -> List[CompanyLead]:
        """
        Main entry point used by the new pipeline (agents/pipeline.py).
        Returns CompanyLead objects filtered by city, industry and min_employees.
        """
        print(f"\n🔍 LeadFinderAgent: Searching {[c.value for c in request.cities]}")
        if request.industries:
            print(f"   🏢 Filtering by industries: {[i.value for i in request.industries]}")

        city_values = [c.value for c in request.cities]

        results = []
        for c in SAMPLE_COMPANIES:
            if c["city"] not in city_values:
                continue

            mapped_industry = _map_industry(c.get("industry", ""))
            employees = c.get("employee_hint", 300)

            # Apply industry filter (empty list = all industries allowed)
            if request.industries and mapped_industry not in request.industries:
                continue

            # Apply minimum employee filter
            if employees < request.min_employees:
                continue

            lead = CompanyLead(
                company_name=c["name"],
                location=c.get("address", c["city"]),
                industry=mapped_industry,
                website=c.get("website"),
                description=f"{c['name']} — {c.get('industry', 'Corporate')} company in {c['city']}.",
                estimated_employees=employees,
                employee_source="sample_data",
                machines_required=0,
                contacts=[],
                data_confidence=0.85,
            )
            results.append(lead)

            if len(results) >= request.max_leads:
                break

        if request.industries and not results:
            print(f"   ⚠️  No companies matched the selected industries. Try selecting more or choose 'All'.")
        else:
            print(f"   ✅ {len(results)} companies found in sample data")
        return results

    def find_companies(self, limit: int = None) -> List[Dict]:
        """
        Legacy entry point used by utils/pipeline.py.
        Returns raw dicts for backward compatibility.
        """
        print(f"[LeadFinderAgent] Searching for companies...")
        results = [c for c in SAMPLE_COMPANIES if c["city"] in self.cities]
        if limit:
            results = results[:limit]
        print(f"[LeadFinderAgent] Found {len(results)} companies")
        return results
