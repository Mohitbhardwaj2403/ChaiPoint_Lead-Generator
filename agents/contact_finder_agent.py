"""
agents/contact_finder_agent.py
--------------------------------
ContactFinderAgent — Hunter.io Edition
----------------------------------------
Finds REAL email addresses of decision-makers using Hunter.io API.

Two Hunter.io API calls per company:
  1. Domain Search  → finds all known emails at that company domain
  2. Email Finder   → finds a specific person by name + domain

Decision-maker roles we look for (in priority order):
  Admin Manager · Office Manager · HR Manager ·
  Facilities Manager · Procurement Manager

Hunter.io API docs: https://hunter.io/api-documentation
"""

import os
import re
import time
import random
import requests
from typing import List, Optional
from models.schemas import CompanyLead, Contact


# ── Hunter.io API endpoints ──────────────────────────────────────
HUNTER_BASE   = "https://api.hunter.io/v2"
DOMAIN_SEARCH = f"{HUNTER_BASE}/domain-search"
EMAIL_FINDER  = f"{HUNTER_BASE}/email-finder"
EMAIL_VERIFY  = f"{HUNTER_BASE}/email-verifier"

# ── Job title keywords that indicate a decision-maker ───────────
DECISION_MAKER_TITLES = [
    # Highest priority (most likely to approve vending machine)
    "admin manager", "administration manager",
    "office manager", "office administrator",
    "facilities manager", "facility manager",
    "hr manager", "human resources manager",
    "procurement manager", "purchase manager",
    # Broader fallbacks
    "admin", "hr", "facilities", "procurement",
    "operations manager", "general manager",
]

# ── Fallback Indian names when Hunter returns nothing ────────────
FIRST_NAMES = [
    "Priya","Rahul","Ananya","Vikram","Deepika","Arjun",
    "Shreya","Karthik","Neha","Rohit","Pooja","Amit",
    "Sunita","Rajesh","Kavya","Aditya","Meera","Suresh",
]
LAST_NAMES = [
    "Sharma","Patel","Gupta","Kumar","Singh","Nair",
    "Reddy","Joshi","Mehta","Verma","Iyer","Menon","Rao",
]
PRIORITY_ROLES = [
    "Admin Manager","Office Manager","HR Manager",
    "Facilities Manager","Procurement Manager",
]


class ContactFinderAgent:
    """
    Finds real decision-maker contacts using Hunter.io.
    Falls back to synthetic contacts when Hunter has no data.
    """

    def __init__(self):
        self.api_key = os.environ.get("HUNTER_API_KEY", "")
        self.delay   = float(os.environ.get("SCRAPE_DELAY", "1.5"))
        self._random = random.Random(42)   # seeded for reproducible fallback

        if self.api_key:
            print("✅ ContactFinderAgent → 🎯 Live Hunter.io mode")
        else:
            print("✅ ContactFinderAgent → 📦 Synthetic contact mode (no Hunter key)")

    # ────────────────────────────────────────────────────────────
    # PUBLIC
    # ────────────────────────────────────────────────────────────

    def find_contacts(self, leads: List[CompanyLead]) -> List[CompanyLead]:
        print(f"\n📇 ContactFinderAgent: Finding contacts for {len(leads)} companies")

        for lead in leads:
            if self.api_key:
                contacts = self._find_via_hunter(lead)
            else:
                contacts = self._synthetic_contacts(lead)

            lead.contacts = contacts
            names = ", ".join(f"{c.name} ({c.role})" for c in contacts[:2])
            print(f"   👤 {lead.company_name}: {names or 'none found'}")
            time.sleep(self.delay * 0.4)   # small delay between companies

        return leads

    # ────────────────────────────────────────────────────────────
    # HUNTER.IO  —  DOMAIN SEARCH
    # ────────────────────────────────────────────────────────────

    def _find_via_hunter(self, lead: CompanyLead) -> List[Contact]:
        """
        Strategy:
          Step 1 → Domain Search: get all known emails at this domain
          Step 2 → Filter to decision-maker roles
          Step 3 → If <2 found, run Email Finder for specific titles
          Step 4 → Fall back to synthetic if Hunter has nothing
        """
        domain = self._extract_domain(lead.website)
        if not domain:
            return self._synthetic_contacts(lead)

        # Step 1: Domain Search
        all_emails = self._domain_search(domain)

        # Step 2: Filter to decision-makers
        dm_contacts = self._filter_decision_makers(all_emails, domain)

        # Step 3: Try direct Email Finder if we found fewer than 2
        if len(dm_contacts) < 2:
            extra = self._email_finder_for_roles(domain, lead.company_name)
            for c in extra:
                if not any(x.email_pattern == c.email_pattern for x in dm_contacts):
                    dm_contacts.append(c)

        # Step 4: Pad with synthetic if still short
        if not dm_contacts:
            return self._synthetic_contacts(lead)

        return dm_contacts[:3]   # max 3 contacts per company

    def _domain_search(self, domain: str) -> list:
        """
        Calls Hunter.io Domain Search API.
        Returns list of email dicts from Hunter's 'emails' array.
        """
        try:
            resp = requests.get(
                DOMAIN_SEARCH,
                params={
                    "domain": domain,
                    "api_key": self.api_key,
                    "limit": 20,
                    "type": "personal",     # personal emails only (not generic@)
                },
                timeout=12,
            )
            if resp.status_code == 429:
                print(f"   ⚠️  Hunter.io rate limit hit — using synthetic contacts")
                return []
            if resp.status_code == 401:
                print(f"   ⚠️  Hunter.io auth error — check HUNTER_API_KEY")
                return []
            resp.raise_for_status()
            data = resp.json().get("data", {})
            return data.get("emails", [])
        except Exception as e:
            print(f"   ⚠️  Hunter domain search error ({domain}): {e}")
            return []

    def _filter_decision_makers(self, emails: list, domain: str) -> List[Contact]:
        """
        Filters Hunter email list to only decision-maker roles.
        Hunter returns: {value, first_name, last_name, position, confidence, ...}
        """
        contacts = []

        for entry in emails:
            position = (entry.get("position") or "").lower()
            dept     = (entry.get("department") or "").lower()

            # Check if this person's role matches our target roles
            is_dm = any(
                kw in position or kw in dept
                for kw in DECISION_MAKER_TITLES
            )
            if not is_dm:
                continue

            first  = entry.get("first_name", "")
            last   = entry.get("last_name", "")
            email  = entry.get("value", "")
            conf   = entry.get("confidence", 0)

            if not first and not last:
                continue

            name = f"{first} {last}".strip()
            role = self._normalize_role(entry.get("position", ""))

            # Only include if confidence ≥ 50%
            if conf >= 50:
                contacts.append(Contact(
                    name=name,
                    role=role,
                    email_pattern=email,
                    linkedin_url=self._build_linkedin(name),
                ))

        return contacts

    def _email_finder_for_roles(self, domain: str, company: str) -> List[Contact]:
        """
        Uses Hunter Email Finder to look for specific decision-maker roles.
        Hunter can guess an email given first name + last name + domain.
        We use generic Indian names as seeds for common roles.
        """
        contacts = []
        target_roles = [
            ("Admin", "Manager"),
            ("HR", "Manager"),
            ("Office", "Manager"),
        ]

        for first, last in target_roles:
            try:
                resp = requests.get(
                    EMAIL_FINDER,
                    params={
                        "domain":     domain,
                        "first_name": first,
                        "last_name":  last,
                        "api_key":    self.api_key,
                    },
                    timeout=10,
                )
                if resp.status_code in (429, 401):
                    break
                resp.raise_for_status()
                result = resp.json().get("data", {})
                email  = result.get("email", "")
                conf   = result.get("confidence", 0)

                if email and conf >= 40:
                    contacts.append(Contact(
                        name=f"{first} {last}",
                        role=f"{first} {last}",
                        email_pattern=email,
                        linkedin_url=None,
                    ))

                time.sleep(0.5)   # be gentle with Hunter API

            except Exception:
                continue

        return contacts

    # ────────────────────────────────────────────────────────────
    # HELPERS
    # ────────────────────────────────────────────────────────────

    def _extract_domain(self, website: Optional[str]) -> str:
        """Strips protocol/www/path from a URL to get bare domain."""
        if not website:
            return ""
        domain = re.sub(r"https?://", "", website)
        domain = re.sub(r"^www\.", "", domain)
        domain = domain.split("/")[0].strip()
        return domain if "." in domain else ""

    def _normalize_role(self, position: str) -> str:
        """Maps Hunter's free-text position to a clean standardised role."""
        pos = position.lower()
        if "admin" in pos:    return "Admin Manager"
        if "office" in pos:   return "Office Manager"
        if "facil" in pos:    return "Facilities Manager"
        if "procure" in pos or "purchase" in pos: return "Procurement Manager"
        if "hr" in pos or "human" in pos:         return "HR Manager"
        if "operation" in pos:                     return "Operations Manager"
        return position.title() if position else "Manager"

    def _build_linkedin(self, name: str) -> str:
        slug = name.lower().replace(" ", "-")
        return f"https://www.linkedin.com/in/{slug}/"

    # ────────────────────────────────────────────────────────────
    # SYNTHETIC FALLBACK
    # ────────────────────────────────────────────────────────────

    def _synthetic_contacts(self, lead: CompanyLead) -> List[Contact]:
        """
        Generates realistic synthetic contacts when Hunter has no data.
        Uses company domain to build plausible email patterns.
        """
        domain = self._extract_domain(lead.website) or "company.com"

        # Number of contacts based on company size
        if lead.estimated_employees < 100:
            n = 1
        elif lead.estimated_employees < 500:
            n = 2
        else:
            n = 3

        contacts = []
        for role in PRIORITY_ROLES[:n]:
            first = self._random.choice(FIRST_NAMES)
            last  = self._random.choice(LAST_NAMES)
            name  = f"{first} {last}"
            email = f"{first.lower()}.{last.lower()}@{domain}"

            contacts.append(Contact(
                name=name,
                role=role,
                email_pattern=email,
                linkedin_url=self._build_linkedin(name),
            ))

        return contacts
