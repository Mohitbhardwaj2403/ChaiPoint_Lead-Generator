"""
EmployeeEstimatorAgent
-----------------------
Estimates headcount for each company.
Uses multiple strategies with fallbacks.
"""

import random
from typing import Dict


class EmployeeEstimatorAgent:
    """
    Estimates number of employees at a company.
    
    Strategy (in priority order):
    1. Use direct hint from data source (e.g., LinkedIn followers)
    2. Heuristic based on industry + city tier
    3. Random realistic fallback (100–500)
    """

    # Average employee counts by industry (based on Indian market data)
    INDUSTRY_BENCHMARKS = {
        "IT Services":        (500, 8000),
        "Fintech":            (300, 4000),
        "BFSI":               (500, 10000),
        "Banking":            (1000, 15000),
        "Consulting":         (200, 5000),
        "E-Commerce":         (400, 6000),
        "Food Tech":          (300, 5000),
        "Pharma":             (300, 3000),
        "BPO":                (500, 5000),
        "Manufacturing":      (200, 2000),
        "Quick Commerce":     (200, 2000),
        "Travel Tech":        (200, 3000),
        "Research & Advisory":(100, 2000),
        "Conglomerate / FMCG":(500, 5000),
    }

    def __init__(self):
        print("[EmployeeEstimatorAgent] Initialized")

    def estimate(self, company: Dict) -> Dict:
        """
        Estimates employees for one company and returns enriched company dict.
        
        Args:
            company: Company dict from LeadFinderAgent
            
        Returns:
            Same dict with 'employee_count' and 'employee_source' added
        """
        name = company.get("name", "Unknown")
        industry = company.get("industry", "Unknown")

        # Strategy 1: Use hint from data (e.g., LinkedIn employee range)
        if company.get("employee_hint"):
            count = self._apply_variance(company["employee_hint"])
            source = "linkedin_estimate"
            print(f"  [EmployeeEstimator] {name}: {count} employees (from LinkedIn hint)")

        # Strategy 2: Industry benchmark heuristic
        elif industry in self.INDUSTRY_BENCHMARKS:
            low, high = self.INDUSTRY_BENCHMARKS[industry]
            count = random.randint(low // 2, high // 3)
            source = "industry_heuristic"
            print(f"  [EmployeeEstimator] {name}: {count} employees (industry heuristic)")

        # Strategy 3: Fallback
        else:
            count = random.randint(100, 500)
            source = "fallback_estimate"
            print(f"  [EmployeeEstimator] {name}: {count} employees (fallback)")

        company["employee_count"] = count
        company["employee_source"] = source
        return company

    def _apply_variance(self, base: int, variance_pct: float = 0.15) -> int:
        """
        Adds ±15% variance to make estimates look realistic.
        Real employee counts fluctuate due to hiring/attrition.
        """
        delta = int(base * variance_pct)
        return max(50, base + random.randint(-delta, delta))
