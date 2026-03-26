"""
agents/machine_predictor_agent.py
-----------------------------------
MachinePredictorAgent
----------------------
Calculates how many tea vending machines a company needs.

Core Rule: 1 machine per 80 employees
(This is Chai Point's standard installation guideline)

Also suggests WHERE to place the machines (floors, lobbies, etc.)
based on company size and industry type.
"""

import math
from typing import List
from models.schemas import CompanyLead, Industry


class MachinePredictorAgent:
    """
    Predicts the number of tea vending machines required
    for each company based on headcount and industry patterns.
    """

    # Core rule: 1 machine per N employees
    EMPLOYEES_PER_MACHINE = 80

    # Minimum machines to recommend (even small offices get 1)
    MIN_MACHINES = 1

    # Industry-specific adjustments
    # Some industries (tech, consulting) have higher tea consumption
    INDUSTRY_MULTIPLIERS = {
        Industry.TECH:          1.10,   # +10%: long hours, high demand
        Industry.CONSULTING:    1.10,
        Industry.ECOMMERCE:     1.05,
        Industry.FINANCE:       1.05,
        Industry.HEALTHCARE:    0.90,   # -10%: stricter break schedules
        Industry.MANUFACTURING: 1.15,   # +15%: shift workers love tea
        Industry.MEDIA:         1.00,
        Industry.EDUCATION:     0.85,
        Industry.OTHER:         1.00,
    }

    def __init__(self):
        print("✅ MachinePredictorAgent initialized")

    def predict(self, leads: List[CompanyLead]) -> List[CompanyLead]:
        """
        Calculates machines_required for each lead.

        Args:
            leads: CompanyLead list with estimated_employees filled in

        Returns:
            Same list with machines_required and machine_placement filled in
        """
        print(f"\n🏭 MachinePredictorAgent: Calculating machines for {len(leads)} companies")

        for lead in leads:
            machines, placement = self._calculate(lead)
            lead.machines_required = machines
            lead.machine_placement = placement

            print(f"   📦 {lead.company_name}: {lead.estimated_employees} employees → {machines} machine(s)")

        return leads

    def _calculate(self, lead: CompanyLead):
        """
        Core calculation logic.

        Returns:
            Tuple of (num_machines: int, placement_suggestions: List[str])
        """
        employees = lead.estimated_employees

        # Step 1: Base calculation
        # math.ceil rounds UP (always better to have 1 more than 1 less)
        base_machines = math.ceil(employees / self.EMPLOYEES_PER_MACHINE)

        # Step 2: Apply industry multiplier
        multiplier = self.INDUSTRY_MULTIPLIERS.get(lead.industry, 1.0)
        adjusted = math.ceil(base_machines * multiplier)

        # Step 3: Enforce minimum
        final_machines = max(self.MIN_MACHINES, adjusted)

        # Step 4: Generate placement suggestions
        placement = self._suggest_placement(employees, final_machines, lead.industry)

        return final_machines, placement

    def _suggest_placement(self, employees: int, machines: int, industry: Industry) -> List[str]:
        """
        Suggests WHERE to install the machines based on office size.
        """
        suggestions = []

        if machines == 1:
            suggestions.append("Central cafeteria / break room")
        elif machines == 2:
            suggestions.extend([
                "Main floor cafeteria",
                "Reception / lobby area"
            ])
        elif machines <= 4:
            suggestions.extend([
                "Ground floor lobby",
                "Main cafeteria",
                "Executive floor",
            ])
            if machines == 4:
                suggestions.append("Conference room cluster")
        else:
            # Large installations — one per floor or zone
            suggestions.extend([
                "Ground floor lobby",
                "Each alternate floor (one machine per 2 floors)",
                "Main cafeteria (2 machines)",
                "Rooftop lounge / recreation area",
            ])

        # Industry-specific bonus suggestions
        if industry == Industry.MANUFACTURING:
            suggestions.append("Shop floor / production area")
        elif industry == Industry.HEALTHCARE:
            suggestions.append("Staff room (non-patient area only)")
        elif industry in [Industry.TECH, Industry.ECOMMERCE]:
            suggestions.append("Gaming / recreation zone")

        return suggestions[:machines + 1]  # Keep suggestions proportional
