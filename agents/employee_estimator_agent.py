"""
agents/employee_estimator_agent.py
------------------------------------
EmployeeEstimatorAgent — Apollo.io Edition
-------------------------------------------
Uses Apollo.io API to fetch REAL employee counts from LinkedIn data.

Apollo.io aggregates LinkedIn + web data and provides:
  - Exact employee headcount
  - Company industry
  - LinkedIn URL
  - Founded year, revenue range

Apollo API docs: https://apolloio.github.io/apollo-api-docs/
"""

import os
import re
import time
import requests
from typing import List, Tuple
from models.schemas import CompanyLead, Industry


APOLLO_URL = "https://api.apollo.io/v1/organizations/enrich"


class EmployeeEstimatorAgent:

    INDUSTRY_BENCHMARKS = {
        Industry.TECH:           {"small": 100, "medium": 500,  "large": 2000},
        Industry.CONSULTING:     {"small": 150, "medium": 800,  "large": 3000},
        Industry.FINANCE:        {"small": 200, "medium": 600,  "large": 2500},
        Industry.ECOMMERCE:      {"small": 100, "medium": 400,  "large": 5000},
        Industry.HEALTHCARE:     {"small": 80,  "medium": 300,  "large": 1200},
        Industry.MANUFACTURING:  {"small": 200, "medium": 700,  "large": 3000},
        Industry.MEDIA:          {"small": 60,  "medium": 250,  "large": 1000},
        Industry.EDUCATION:      {"small": 50,  "medium": 200,  "large": 800},
        Industry.OTHER:          {"small": 80,  "medium": 300,  "large": 1000},
    }

    # Apollo employee_count ranges -> midpoint
    APOLLO_RANGE_MAP = {
        "1,1-10":       8,
        "2,11-20":      15,
        "3,21-50":      35,
        "4,51-100":     75,
        "5,101-200":    150,
        "6,201-500":    350,
        "7,501-1000":   750,
        "8,1001-2000":  1500,
        "9,2001-5000":  3500,
        "10,5001-10000":7500,
        "11,10001+":    15000,
    }

    def __init__(self):
        self.api_key = os.environ.get("APOLLO_API_KEY", "")
        self.delay   = float(os.environ.get("SCRAPE_DELAY", "1.5"))
        if self.api_key:
            print("✅ EmployeeEstimatorAgent → 🔗 Apollo.io (LinkedIn data)")
        else:
            print("✅ EmployeeEstimatorAgent → 📊 Heuristic mode (no Apollo key)")

    def estimate(self, leads: List[CompanyLead]) -> List[CompanyLead]:
        print(f"\n👥 EmployeeEstimatorAgent: Enriching {len(leads)} companies via Apollo.io")

        for lead in leads:
            if self.api_key:
                enriched = self._apollo_enrich(lead)
                if enriched:
                    continue   # Apollo updated the lead in-place
            # Fallback to heuristic
            if lead.estimated_employees < 50:
                lead.estimated_employees = self._heuristic(lead)
                lead.employee_source     = "heuristic"

            print(f"   {'✓' if lead.employee_source != 'heuristic' else '~'} "
                  f"{lead.company_name}: {lead.estimated_employees:,} "
                  f"({lead.employee_source})")

        return leads

    def _apollo_enrich(self, lead: CompanyLead) -> bool:
        """
        Calls Apollo.io Organization Enrich endpoint.
        Updates lead in-place. Returns True if successful.
        """
        # Build lookup params — domain is most reliable
        domain = self._extract_domain(lead.website)
        params = {"api_key": self.api_key}
        if domain:
            params["domain"] = domain
        else:
            params["name"] = lead.company_name

        try:
            resp = requests.get(APOLLO_URL, params=params, timeout=12)

            if resp.status_code == 429:
                print(f"   ⚠️  Apollo rate limit — switching to heuristic")
                return False
            if resp.status_code == 401:
                print(f"   ⚠️  Apollo auth error — check APOLLO_API_KEY")
                return False
            if resp.status_code == 404:
                return False

            resp.raise_for_status()
            org = resp.json().get("organization", {})

            if not org:
                return False

            # Employee count
            emp_count = org.get("estimated_num_employees")
            if emp_count and isinstance(emp_count, int) and emp_count > 0:
                lead.estimated_employees = emp_count
                lead.employee_source     = "Apollo.io (LinkedIn)"
                lead.data_confidence     = 0.90
            else:
                # Use range midpoint
                size_range = org.get("employee_count", "")
                mid = self._range_to_number(size_range)
                if mid:
                    lead.estimated_employees = mid
                    lead.employee_source     = "Apollo.io range"
                    lead.data_confidence     = 0.75

            # Enrich other fields if missing
            if not lead.website and org.get("website_url"):
                lead.website = org["website_url"]
            if org.get("short_description") and not lead.description:
                lead.description = org["short_description"][:200]

            # Update industry from Apollo if available
            apollo_industry = org.get("industry", "")
            if apollo_industry:
                lead.industry = self._map_apollo_industry(apollo_industry)

            time.sleep(self.delay * 0.5)
            return True

        except Exception as e:
            print(f"   ⚠️  Apollo error for {lead.company_name}: {e}")
            return False

    def _range_to_number(self, size_str: str) -> int:
        """Converts Apollo size range string to a midpoint number."""
        if not size_str:
            return 0
        for key, val in self.APOLLO_RANGE_MAP.items():
            if key.split(",")[1] in str(size_str) or str(size_str) in key:
                return val
        # Try direct parse
        m = re.search(r"(\d+)", str(size_str))
        return int(m.group(1)) if m else 0

    def _map_apollo_industry(self, apollo_industry: str) -> Industry:
        """Maps Apollo's industry string to our Industry enum."""
        ind = apollo_industry.lower()
        mapping = {
            "information technology": Industry.TECH,
            "software":               Industry.TECH,
            "internet":               Industry.TECH,
            "computer":               Industry.TECH,
            "management consulting":  Industry.CONSULTING,
            "outsourcing":            Industry.CONSULTING,
            "financial services":     Industry.FINANCE,
            "banking":                Industry.FINANCE,
            "insurance":              Industry.FINANCE,
            "retail":                 Industry.ECOMMERCE,
            "e-commerce":             Industry.ECOMMERCE,
            "hospital":               Industry.HEALTHCARE,
            "pharmaceuticals":        Industry.HEALTHCARE,
            "manufacturing":          Industry.MANUFACTURING,
            "media":                  Industry.MEDIA,
            "entertainment":          Industry.MEDIA,
            "education":              Industry.EDUCATION,
        }
        for key, val in mapping.items():
            if key in ind:
                return val
        return Industry.OTHER

    def _extract_domain(self, website: str) -> str:
        if not website:
            return ""
        domain = re.sub(r"https?://", "", website)
        domain = re.sub(r"^www\.", "", domain)
        return domain.split("/")[0].strip()

    def _heuristic(self, lead: CompanyLead) -> int:
        benchmark = self.INDUSTRY_BENCHMARKS.get(
            lead.industry, self.INDUSTRY_BENCHMARKS[Industry.OTHER]
        )
        desc = (lead.description or "").lower()
        if any(w in desc for w in ["largest","global","multinational","group","billion"]):
            return benchmark["large"]
        elif any(w in desc for w in ["leading","major","headquartered","listed"]):
            return benchmark["medium"]
        return benchmark["small"]
