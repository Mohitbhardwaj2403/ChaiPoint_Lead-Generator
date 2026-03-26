"""
ContactFinderAgent
-------------------
Identifies the best decision-maker to contact at each company.
In production: scrapes LinkedIn, uses Hunter.io API, Clearbit, etc.
"""

import random
from typing import Dict, List


class ContactFinderAgent:
    """
    Finds the right person to pitch Chai Point vending machines.
    
    Decision-maker hierarchy (who approves office equipment):
    1. Admin Manager / Facilities Manager  ← Best target
    2. HR Manager                          ← 2nd best
    3. Procurement Manager                 ← 3rd
    4. Office Manager                      ← 4th
    """

    # Decision maker roles in priority order
    DECISION_MAKER_ROLES = [
        "Admin Manager",
        "Facilities Manager",
        "HR Manager",
        "Procurement Manager",
        "Office Manager",
        "Operations Manager",
        "General Manager - Administration",
    ]

    # Common Indian first names for realistic mock data
    FIRST_NAMES = [
        "Rahul", "Priya", "Amit", "Sneha", "Vikram", "Ananya",
        "Rajesh", "Pooja", "Suresh", "Kavita", "Arjun", "Neha",
        "Sanjay", "Divya", "Manoj", "Sunita", "Arun", "Meera",
        "Deepak", "Ritu", "Vivek", "Anjali", "Rohit", "Shweta"
    ]

    LAST_NAMES = [
        "Sharma", "Patel", "Gupta", "Singh", "Kumar", "Joshi",
        "Agarwal", "Mehta", "Shah", "Verma", "Mishra", "Iyer",
        "Nair", "Reddy", "Pillai", "Bose", "Das", "Chatterjee"
    ]

    def __init__(self):
        print("[ContactFinderAgent] Initialized")

    def find_contact(self, company: Dict) -> Dict:
        """
        Finds or estimates the best contact person for a company.
        
        In production this would:
        1. Search LinkedIn for "{company_name} HR Manager"
        2. Use Hunter.io to find email addresses
        3. Parse company website /team or /about-us page
        4. Cross-reference with Zaubacorp / Tofler for director info
        
        Returns:
            Company dict with contact_name, contact_role, contact_linkedin added
        """
        # Pick a realistic decision maker role
        role = random.choice(self.DECISION_MAKER_ROLES[:3])  # Top 3 are best
        
        # Generate realistic Indian name
        first = random.choice(self.FIRST_NAMES)
        last  = random.choice(self.LAST_NAMES)
        name  = f"{first} {last}"

        # Generate LinkedIn URL (mock)
        linkedin_handle = f"{first.lower()}-{last.lower()}-{random.randint(10,99)}"
        linkedin_url = f"https://linkedin.com/in/{linkedin_handle}"

        company["contact_name"]     = name
        company["contact_role"]     = role
        company["contact_linkedin"] = linkedin_url

        print(f"  [ContactFinder] {company['name']}: Contact → {name} ({role})")
        return company
