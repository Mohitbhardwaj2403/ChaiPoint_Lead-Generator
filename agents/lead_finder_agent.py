"""
agents/lead_finder_agent.py
-----------------------------
LeadFinderAgent — Google Maps + Google Search via SerpAPI
Filters out junk results like listicles and generic pages.
"""

import os
import re
import time
import requests
from typing import List, Optional
from models.schemas import CompanyLead, Industry, LeadRequest, City

SERPAPI_URL = "https://serpapi.com/search"

# ── Domains to skip entirely ─────────────────────────────────
SKIP_DOMAINS = [
    "wikipedia","justdial","indiamart","naukri","linkedin.com/jobs",
    "glassdoor","ambitionbox","quora","reddit","youtube","zaubacorp",
    "mca.gov","crunchbase","tracxn","moneycontrol","sulekha","asklaila",
    "builtindelhi","itnucleus","your-space","techbehemoths","registerkaro",
    "clutch.co","goodfirms","softwaresuggest","appfutura","designrush",
]

# ── Title patterns that indicate listicles, not real companies ─
JUNK_TITLE_PATTERNS = [
    r"^top \d+",           # "Top 10 IT companies..."
    r"^best \d+",          # "Best 20 software..."
    r"^\d+ top",           # "20 Top IT companies..."
    r"^\d+ best",
    r"list of",
    r"companies in",       # generic list titles
    r"offices in",
    r" \| co-working",
    r"serviced office",
    r"coworking",
    r"virtual office",
    r"meeting room",
    r"corporate heights",  # building names, not companies
    r"corporate park",
    r"corporate tower",
    r"business park",
    r"business centre",
]

INDUSTRY_KEYWORDS = {
    Industry.TECH:          "IT software technology company",
    Industry.CONSULTING:    "consulting BPO management consulting",
    Industry.FINANCE:       "bank finance insurance NBFC",
    Industry.ECOMMERCE:     "ecommerce startup tech company",
    Industry.HEALTHCARE:    "pharma healthcare hospital",
    Industry.MANUFACTURING: "manufacturing industrial company",
    Industry.MEDIA:         "media entertainment company",
    Industry.EDUCATION:     "education edtech company",
    Industry.OTHER:         "corporate company office",
}

DOMAIN_HINTS = {
    "bank": Industry.FINANCE,      "finance": Industry.FINANCE,
    "insur": Industry.FINANCE,     "pharma": Industry.HEALTHCARE,
    "health": Industry.HEALTHCARE, "tech": Industry.TECH,
    "soft": Industry.TECH,         "consult": Industry.CONSULTING,
    "media": Industry.MEDIA,       "shop": Industry.ECOMMERCE,
    "mart": Industry.ECOMMERCE,    "edu": Industry.EDUCATION,
}

# ── Well-known Indian companies to seed results ───────────────
SEED_COMPANIES = {
    "Delhi":     ["HCL Technologies Delhi","Bharti Airtel Delhi","Deloitte India Delhi",
                  "HDFC Bank Delhi","Ernst Young Delhi","PwC India Delhi",
                  "IBM India Delhi","Wipro Delhi office","Cognizant Delhi"],
    "Bangalore": ["Infosys Bangalore","Wipro Bangalore","Flipkart Bangalore",
                  "Swiggy Bangalore","Accenture Bangalore","IBM Bangalore",
                  "SAP India Bangalore","Zomato Bangalore","KPMG Bangalore"],
    "Gurgaon":   ["Genpact Gurgaon","Amazon India Gurgaon","MakeMyTrip Gurgaon",
                  "Paytm Gurgaon","Sapient Gurgaon","BCG India Gurgaon",
                  "McKinsey India Gurgaon","Google India Gurgaon"],
    "Mumbai":    ["TCS Mumbai","ICICI Bank Mumbai","Reliance Industries Mumbai",
                  "HDFC Mumbai","Zee Entertainment Mumbai","Godrej Mumbai",
                  "Aditya Birla Mumbai","Tata Motors Mumbai"],
    "Noida":     ["HCL Noida","Accenture Noida","Samsung India Noida","Adobe India Noida",
                  "TCS Noida","Infosys Noida","Genpact Noida"],
    "Hyderabad": ["Microsoft Hyderabad","Google Hyderabad","Amazon Hyderabad",
                  "Infosys Hyderabad","Deloitte Hyderabad"],
    "Pune":      ["Infosys Pune","Wipro Pune","TCS Pune","Cognizant Pune","Capgemini Pune"],
    "Indore":    ["Infosys Indore","TCS Indore","Cognizant Indore","Eicher Motors Indore",
                  "Symphony Indore"],
}


class LeadFinderAgent:

    def __init__(self, use_sample_data: bool = False):
        self.api_key = os.environ.get("SERPAPI_KEY", "")
        self.delay   = float(os.environ.get("SCRAPE_DELAY", "1.5"))
        if not self.api_key:
            raise EnvironmentError("SERPAPI_KEY missing in .env")
        print("✅ LeadFinderAgent → 🗺️  Real company search (SerpAPI)")

    # ── PUBLIC ────────────────────────────────────────────────
    def find_leads(self, request: LeadRequest) -> List[CompanyLead]:
        print(f"\n🔍 LeadFinderAgent: Searching {[c.value for c in request.cities]}")
        if request.industries:
            print(f"   🏢 Filtering by industries: {[i.value for i in request.industries]}")
        leads, seen = [], set()

        for city in request.cities:
            if len(leads) >= request.max_leads:
                break

            # Step 1: Search for known real companies by name
            seed_leads = self._search_seed_companies(city, request, seen)
            leads.extend(seed_leads)
            for l in seed_leads:
                seen.add(l.company_name.lower())

            # Step 2: Google Maps for additional offices
            if len(leads) < request.max_leads:
                map_leads = self._google_maps_search(city, request, seen)
                leads.extend(map_leads)
                for l in map_leads:
                    seen.add(l.company_name.lower())

        # ── Industry post-filter ──────────────────────────────
        if request.industries:
            leads = [l for l in leads if l.industry in request.industries]
            print(f"   🔎 After industry filter: {len(leads)} companies")

        leads = leads[:request.max_leads]
        print(f"   ✅ {len(leads)} real companies found")
        return leads

    # ── SEED COMPANY SEARCH ───────────────────────────────────
    def _search_seed_companies(self, city: City, request: LeadRequest, seen: set) -> List[CompanyLead]:
        """Searches for well-known real companies by name using Google."""
        leads   = []
        seeds   = SEED_COMPANIES.get(city.value, [])

        for company_name in seeds:
            if len(leads) >= 8:
                break
            if company_name.lower().split()[0] in seen:
                continue

            query = f"{company_name} official website corporate headquarters"
            print(f"   🏢 Searching: '{company_name}'")

            try:
                resp = requests.get(SERPAPI_URL, params={
                    "engine":  "google",
                    "q":       query,
                    "api_key": self.api_key,
                    "num":     3,
                    "gl":      "in",
                    "hl":      "en",
                }, timeout=15)
                resp.raise_for_status()
                results = resp.json().get("organic_results", [])

                for r in results[:1]:   # take only top result
                    lead = self._parse_organic(r, city, Industry.TECH, override_name=company_name.split(" ")[0] + " " + company_name.split(" ")[1] if len(company_name.split()) >= 2 else company_name)
                    if lead and lead.company_name.lower() not in seen:
                        if lead.estimated_employees >= request.min_employees:
                            leads.append(lead)
                            seen.add(lead.company_name.lower())
                            break

            except Exception as e:
                print(f"   ⚠️  Search error: {e}")

            time.sleep(self.delay * 0.6)

        return leads

    # ── GOOGLE MAPS ───────────────────────────────────────────
    def _google_maps_search(self, city: City, request: LeadRequest, seen: set) -> List[CompanyLead]:
        leads = []

        # Build queries: if industries are selected, search specifically for those
        if request.industries:
            queries = []
            for ind in request.industries:
                kw = INDUSTRY_KEYWORDS.get(ind, "corporate company office")
                queries.append(f"{kw} headquarters {city.value}")
                if len(queries) >= 3:
                    break
        else:
            queries = [
                f"MNC headquarters {city.value}",
                f"IT company headquarters {city.value}",
            ]

        for query in queries:
            if len(leads) >= 4:
                break
            print(f"   🗺️  Maps: '{query}'")
            try:
                resp = requests.get(SERPAPI_URL, params={
                    "engine":  "google_maps",
                    "q":       query,
                    "api_key": self.api_key,
                    "type":    "search",
                    "hl":      "en",
                    "gl":      "in",
                }, timeout=15)
                resp.raise_for_status()
                for r in resp.json().get("local_results", []):
                    if len(leads) >= 4:
                        break
                    lead = self._parse_maps_result(r, city)
                    if lead and lead.company_name.lower() not in seen:
                        if not self._is_junk(lead.company_name):
                            if lead.estimated_employees >= request.min_employees:
                                leads.append(lead)
                                seen.add(lead.company_name.lower())
            except Exception as e:
                print(f"   ⚠️  Maps error: {e}")
            time.sleep(self.delay)
        return leads

    # ── PARSERS ───────────────────────────────────────────────
    def _parse_maps_result(self, r: dict, city: City) -> Optional[CompanyLead]:
        name    = r.get("title", "").strip()
        address = r.get("address", city.value)
        website = r.get("website", "")
        snippet = r.get("description") or r.get("snippet", "")
        if not name or len(name) < 3 or self._is_junk(name):
            return None
        industry = self._detect_industry(website + " " + snippet + " " + name, Industry.OTHER)
        employees, source = self._extract_employees(snippet)
        return CompanyLead(
            company_name=name, location=address, industry=industry,
            website=website, description=snippet[:200],
            estimated_employees=employees, employee_source=source,
            machines_required=0, contacts=[], data_confidence=0.65,
        )

    def _parse_organic(self, r: dict, city: City, default_industry: Industry,
                        override_name: str = None) -> Optional[CompanyLead]:
        title   = r.get("title", "").strip()
        snippet = r.get("snippet", "").strip()
        link    = r.get("link", "")
        if any(d in link.lower() for d in SKIP_DOMAINS):
            return None
        name = override_name or title.split("|")[0].split("–")[0].split("-")[0].strip()
        if not name or len(name) < 3 or self._is_junk(name):
            return None
        industry  = self._detect_industry(link + " " + snippet, default_industry)
        employees, source = self._extract_employees(snippet)
        return CompanyLead(
            company_name=name, location=city.value, industry=industry,
            website=link, description=snippet[:200],
            estimated_employees=employees, employee_source=source,
            machines_required=0, contacts=[], data_confidence=0.60,
        )

    # ── HELPERS ───────────────────────────────────────────────
    def _is_junk(self, name: str) -> bool:
        """Returns True if the name looks like a listicle or building, not a company."""
        name_lower = name.lower()
        for pattern in JUNK_TITLE_PATTERNS:
            if re.search(pattern, name_lower):
                return True
        return False

    def _detect_industry(self, text: str, default: Industry) -> Industry:
        t = text.lower()
        # Extended hints covering more keywords, mapped to schema Industry enum values
        EXTENDED_HINTS = {
            "bank": Industry.FINANCE,        "finance": Industry.FINANCE,
            "insur": Industry.FINANCE,       "bfsi": Industry.FINANCE,
            "nbfc": Industry.FINANCE,        "mutual fund": Industry.FINANCE,
            "fintech": Industry.FINANCE,
            "pharma": Industry.HEALTHCARE,   "health": Industry.HEALTHCARE,
            "hospital": Industry.HEALTHCARE, "clinic": Industry.HEALTHCARE,
            "tech": Industry.TECH,           "soft": Industry.TECH,
            "infosy": Industry.TECH,         "wipro": Industry.TECH,
            "tcs": Industry.TECH,            "hcl": Industry.TECH,
            "consult": Industry.CONSULTING,  "advisory": Industry.CONSULTING,
            "deloitte": Industry.CONSULTING, "kpmg": Industry.CONSULTING,
            "pwc": Industry.CONSULTING,      "mckinsey": Industry.CONSULTING,
            "media": Industry.MEDIA,         "entertainment": Industry.MEDIA,
            "broadcast": Industry.MEDIA,     "news": Industry.MEDIA,
            "shop": Industry.ECOMMERCE,      "mart": Industry.ECOMMERCE,
            "ecommerce": Industry.ECOMMERCE, "e-commerce": Industry.ECOMMERCE,
            "retail": Industry.ECOMMERCE,    "commerce": Industry.ECOMMERCE,
            "edu": Industry.EDUCATION,       "school": Industry.EDUCATION,
            "college": Industry.EDUCATION,   "university": Industry.EDUCATION,
            "manufactur": Industry.MANUFACTURING, "factory": Industry.MANUFACTURING,
            "industrial": Industry.MANUFACTURING,
        }
        for kw, ind in EXTENDED_HINTS.items():
            if kw in t:
                return ind
        return default

    def _extract_employees(self, snippet: str):
        patterns = [
            r"(\d[\d,]+)\s*\+?\s*employees",
            r"workforce of\s*(\d[\d,]+)",
            r"(\d[\d,]+)\s*staff",
            r"employs\s*(\d[\d,]+)",
            r"team of\s*(\d[\d,]+)",
        ]
        for pat in patterns:
            m = re.search(pat, snippet, re.IGNORECASE)
            if m:
                n = int(m.group(1).replace(",", ""))
                if 50 <= n <= 500_000:
                    return n, "snippet"
        t = snippet.lower()
        if any(w in t for w in ["global","multinational","largest","fortune","billion"]):
            return 2000, "heuristic"
        if any(w in t for w in ["leading","major","headquartered","listed","thousand"]):
            return 600, "heuristic"
        return 300, "heuristic"
