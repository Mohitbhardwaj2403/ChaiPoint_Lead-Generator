"""
models/schemas.py
-----------------
All Pydantic models (data shapes) used across the system.
Think of these as blueprints for our data — they enforce
types and validation automatically.
"""

from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List
from enum import Enum


# ─────────────────────────────────────────────
# ENUMS  (fixed choice lists)
# ─────────────────────────────────────────────

class LeadScore(str, Enum):
    HIGH   = "High"
    MEDIUM = "Medium"
    LOW    = "Low"


class City(str, Enum):
    DELHI     = "Delhi"
    BANGALORE = "Bangalore"
    GURGAON   = "Gurgaon"
    NOIDA     = "Noida"
    MUMBAI    = "Mumbai"
    HYDERABAD = "Hyderabad"
    PUNE      = "Pune"
    INDORE    = "Indore"


class Industry(str, Enum):
    TECH        = "Technology"
    FINANCE     = "Finance & Banking"
    CONSULTING  = "Consulting"
    ECOMMERCE   = "E-Commerce"
    HEALTHCARE  = "Healthcare"
    MANUFACTURING = "Manufacturing"
    MEDIA       = "Media & Entertainment"
    EDUCATION   = "Education"
    OTHER       = "Other"


# ─────────────────────────────────────────────
# CONTACT MODEL
# ─────────────────────────────────────────────

class Contact(BaseModel):
    """Represents a potential decision-maker at a company."""
    name: str = Field(..., description="Full name of the contact")
    role: str = Field(..., description="Job title / designation")
    linkedin_url: Optional[str] = Field(None, description="LinkedIn profile URL")
    email_pattern: Optional[str] = Field(
        None,
        description="Estimated email pattern e.g. firstname.lastname@company.com"
    )


# ─────────────────────────────────────────────
# COMPANY LEAD MODEL (core data structure)
# ─────────────────────────────────────────────

class CompanyLead(BaseModel):
    """
    The main data object representing one potential Chai Point customer.
    Every agent adds data to this object.
    """
    # Basic Info (from LeadFinderAgent)
    company_name: str            = Field(..., description="Official company name")
    location: str                = Field(..., description="City / Area")
    industry: Industry           = Field(..., description="Business sector")
    website: Optional[str]       = Field(None, description="Company website URL")
    description: Optional[str]   = Field(None, description="Short company description")

    # Employee Data (from EmployeeEstimatorAgent)
    estimated_employees: int     = Field(0, description="Estimated headcount")
    employee_source: str         = Field("heuristic", description="Source of employee estimate")

    # Machine Prediction (from MachinePredictorAgent)
    machines_required: int       = Field(0, description="Recommended vending machines")
    machine_placement: Optional[List[str]] = Field(
        None,
        description="Suggested placement spots e.g. ['Floor 1 cafeteria', 'Lobby']"
    )

    # Contact Info (from ContactFinderAgent)
    contacts: List[Contact]      = Field(default_factory=list)

    # AI Insights (from InsightGeneratorAgent)
    lead_score: LeadScore        = Field(LeadScore.MEDIUM, description="AI-generated lead quality")
    lead_score_reason: str       = Field("", description="Why this score was assigned")
    sales_approach: str          = Field("", description="Suggested outreach strategy")
    key_selling_points: List[str] = Field(default_factory=list)

    # Metadata
    data_confidence: float       = Field(0.5, description="0.0 to 1.0 confidence in data accuracy")


# ─────────────────────────────────────────────
# API REQUEST / RESPONSE MODELS
# ─────────────────────────────────────────────

class LeadRequest(BaseModel):
    """Input to the /generate-leads API endpoint."""
    cities: List[City]           = Field(
        default_factory=lambda: [City.DELHI, City.BANGALORE],
    )
    industries: List[Industry]   = Field(default_factory=list, description="Filter by industry (empty = all)")
    min_employees: int           = Field(50, description="Minimum employees to qualify")
    max_leads: int               = Field(20, description="Max number of leads to return")


class LeadResponse(BaseModel):
    """Output from the /generate-leads API endpoint."""
    total_leads: int
    leads: List[CompanyLead]
    summary: str                 = Field("", description="AI summary of the batch")
