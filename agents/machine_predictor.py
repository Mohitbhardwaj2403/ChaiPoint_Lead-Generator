"""
MachinePredictorAgent
----------------------
Calculates how many tea vending machines a company needs.

Business Rule:
    1 machine per 80 employees
    Minimum: 1 machine
    Round UP to nearest whole number
"""

import math
from typing import Dict


class MachinePredictorAgent:
    """
    Recommends number of Chai Point vending machines for a company.
    
    Rule: 1 machine per EMPLOYEES_PER_MACHINE employees (default: 80)
    """

    EMPLOYEES_PER_MACHINE = 80  # Business rule from Chai Point

    def __init__(self, employees_per_machine: int = None):
        self.ratio = employees_per_machine or self.EMPLOYEES_PER_MACHINE
        print(f"[MachinePredictorAgent] 1 machine per {self.ratio} employees")

    def predict(self, company: Dict) -> Dict:
        """
        Adds 'machines_recommended' to company dict.
        
        Examples:
            80 employees  → 1 machine
            160 employees → 2 machines
            400 employees → 5 machines
            850 employees → 11 machines
        """
        employees = company.get("employee_count", 0)
        
        if employees <= 0:
            machines = 1
        else:
            # math.ceil rounds UP: 81 employees → 2 machines (not 1)
            machines = math.ceil(employees / self.ratio)
            machines = max(1, machines)  # Always at least 1

        company["machines_recommended"] = machines
        
        print(f"  [MachinePredictor] {company['name']}: "
              f"{employees} employees → {machines} machine(s)")
        
        return company

    def estimate_monthly_revenue(self, machines: int, 
                                  cups_per_machine_per_day: int = 150,
                                  price_per_cup: float = 10.0,
                                  working_days: int = 26) -> float:
        """
        Optional: Estimate monthly revenue potential.
        Useful for sales team pitch preparation.
        
        Args:
            machines: Number of machines recommended
            cups_per_machine_per_day: Average daily cups per machine
            price_per_cup: Price per cup in INR
            working_days: Working days per month
        """
        monthly_cups = machines * cups_per_machine_per_day * working_days
        monthly_revenue = monthly_cups * price_per_cup
        return monthly_revenue
