"""
agents/ai_agent.py
-------------------
LangChain AI Agent — OpenAI GPT-4o Edition
-------------------------------------------
Fixed for LangChain v0.2+ — uses new import paths.
No LLMChain, no deprecated modules.
"""

import os
import re
import math
from dotenv import load_dotenv
load_dotenv()

# ── NEW LangChain imports (v0.2+ compatible) ────────────────
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

# ══════════════════════════════════════════════════════════════
# 1. LLM SETUP
# ══════════════════════════════════════════════════════════════

llm = ChatOpenAI(
    model          = "gpt-4o",
    openai_api_key = os.environ.get("OPENAI_API_KEY", ""),
    temperature    = 0.3,
    max_tokens     = 800,
)

parser = StrOutputParser()

# ══════════════════════════════════════════════════════════════
# 2. PROMPT TEMPLATES + CHAINS (new LCEL style)
# ══════════════════════════════════════════════════════════════

BASIC_TEMPLATE = """
You are a senior B2B sales consultant for Chai Point — India's leading chai brand.
Chai Point installs automated tea vending machines in corporate offices.
Rule: 1 tea vending machine per 80 employees.

Company  : {company}
Employees: {employees}
Location : {location}
Industry : {industry}

Provide:
1. Exact number of machines required (1 per 80 rule)
2. Why this company is a strong Chai Point target
3. Best sales approach to win this account
4. Monthly revenue estimate (Rs.12/cup, 3 cups/employee/day, 25 working days)

Be specific, practical, and concise.
"""

SCORING_TEMPLATE = """
You are an AI lead scoring agent for Chai Point tea vending machines.

COMPANY:
- Name       : {company}
- Employees  : {employees}
- Location   : {location}
- Industry   : {industry}
- Website    : {website}
- Description: {description}

RULES:
- 1 machine per 80 employees (round up), minimum 1
- High score: 400+ employees, Tech/Consulting/Finance
- Medium: 100-400 employees, any corporate industry
- Low: under 100 employees

Respond in EXACTLY this format, no extra text:
LEAD SCORE: [High/Medium/Low]
MACHINES NEEDED: [number]
SCORE REASON: [1-2 sentences]
SALES APPROACH: [specific pitch for this company]
SELLING POINT 1: [benefit]
SELLING POINT 2: [benefit]
SELLING POINT 3: [benefit]
MONTHLY REVENUE: Rs.[amount]
"""

# LCEL chains (pipe syntax — works in all LangChain v0.2+ versions)
basic_prompt   = PromptTemplate.from_template(BASIC_TEMPLATE)
scoring_prompt = PromptTemplate.from_template(SCORING_TEMPLATE)

basic_chain   = basic_prompt   | llm | parser
scoring_chain = scoring_prompt | llm | parser

# ══════════════════════════════════════════════════════════════
# 3. TOOLS (plain Python functions — no LangChain Tool wrapper)
# ══════════════════════════════════════════════════════════════

def calculate_machines(employees_str: str) -> str:
    try:
        n        = int(str(employees_str).strip().replace(",", ""))
        machines = max(1, math.ceil(n / 80))
        revenue  = n * 3 * 12 * 25
        return (f"Employees: {n:,} → Machines: {machines} | "
                f"Monthly revenue potential: Rs.{revenue:,}")
    except Exception as e:
        return f"Error: {e}"


def score_lead(info: str) -> str:
    try:
        parts    = info.split(",")
        name     = parts[0].strip()
        n        = int(parts[1].strip()) if len(parts) > 1 else 0
        machines = max(1, math.ceil(n / 80))
        if n >= 400:   score, reason = "High",   f"{n:,} employees = high daily volume"
        elif n >= 100: score, reason = "Medium", f"{n:,} employees = good potential"
        else:          score, reason = "Low",    f"{n:,} employees = limited volume"
        return f"Lead: {score} | Machines: {machines} | {reason}"
    except Exception as e:
        return f"Error: {e}"


def get_sales_tip(industry: str) -> str:
    tips = {
        "technology":    "Lead with 24/7 availability and app ordering. Long hours = high demand.",
        "consulting":    "Emphasize premium sourcing and boardroom presentation quality.",
        "finance":       "Lead with FSSAI cert and SLAs. Conservative buyers need compliance docs.",
        "ecommerce":     "Pitch instant availability and zero downtime. Fast-paced teams love it.",
        "healthcare":    "FSSAI certification and sealed ingredients are mandatory talking points.",
        "manufacturing": "Focus on shift coverage, bulk pricing, and shop-floor placement.",
    }
    for key, tip in tips.items():
        if key in industry.lower():
            return tip
    return "Focus on cost savings vs. external vendors and zero maintenance benefits."


# ══════════════════════════════════════════════════════════════
# 4. PUBLIC FUNCTIONS (used by pipeline.py)
# ══════════════════════════════════════════════════════════════

def generate_ai_insight(company: str, employees: int,
                        location: str = "India",
                        industry: str = "Technology") -> str:
    """Quick AI insight — machines + sales approach via OpenAI GPT-4o."""
    try:
        return basic_chain.invoke({
            "company":   company,
            "employees": employees,
            "location":  location,
            "industry":  industry,
        })
    except Exception as e:
        machines = max(1, math.ceil(employees / 80))
        return (f"[Fallback] {company}: {employees:,} employees → "
                f"{machines} machines | Revenue: Rs.{employees*3*12*25:,}/month")


def generate_full_lead_score(company: str, employees: int,
                              location: str = "India",
                              industry: str = "Technology",
                              website: str = "",
                              description: str = "") -> dict:
    """Full structured lead score from OpenAI GPT-4o."""
    try:
        raw = scoring_chain.invoke({
            "company":     company,
            "employees":   employees,
            "location":    location,
            "industry":    industry,
            "website":     website or "N/A",
            "description": description or "N/A",
        })

        def extract(label):
            m = re.search(rf"{label}:\s*(.+)", raw, re.IGNORECASE)
            return m.group(1).strip() if m else ""

        machines_str = extract("MACHINES NEEDED")
        try:    machines = int(machines_str)
        except: machines = max(1, math.ceil(employees / 80))

        points = [p for p in [
            extract("SELLING POINT 1"),
            extract("SELLING POINT 2"),
            extract("SELLING POINT 3"),
        ] if p]

        return {
            "lead_score":      extract("LEAD SCORE") or "Medium",
            "machines":        machines,
            "score_reason":    extract("SCORE REASON"),
            "sales_approach":  extract("SALES APPROACH"),
            "selling_points":  points,
            "monthly_revenue": extract("MONTHLY REVENUE"),
            "raw_response":    raw,
        }

    except Exception as e:
        machines = max(1, math.ceil(employees / 80))
        return {
            "lead_score":     "Medium",
            "machines":       machines,
            "score_reason":   f"Fallback (OpenAI error: {e})",
            "sales_approach": "Contact Admin/HR Manager with a free 2-week trial offer.",
            "selling_points": [
                f"Save Rs.{employees*15:,}/month vs external vendors",
                "Zero maintenance — Chai Point handles everything",
                "Boosts employee productivity and satisfaction",
            ],
            "monthly_revenue": f"Rs.{employees*3*12*25:,}",
            "raw_response":    "",
        }


# ══════════════════════════════════════════════════════════════
# 5. STANDALONE TEST — python agents/ai_agent.py
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  Chai Point — OpenAI GPT-4o LangChain Agent")
    print("="*60)

    print("\n[TEST 1] Basic Insight")
    print("-"*40)
    print(generate_ai_insight("ABC Technologies", 300, "Gurgaon", "Technology"))

    print("\n[TEST 2] Full Lead Score")
    print("-"*40)
    r = generate_full_lead_score(
        company="Infosys Bangalore", employees=8500,
        location="Electronic City, Bangalore", industry="Technology",
        website="https://www.infosys.com",
        description="Global IT services company with large campus",
    )
    print(f"Score   : {r['lead_score']}")
    print(f"Machines: {r['machines']}")
    print(f"Reason  : {r['score_reason']}")
    print(f"Approach: {r['sales_approach']}")
    print(f"Revenue : {r['monthly_revenue']}")
    for pt in r["selling_points"]:
        print(f"  + {pt}")

    print("\n[TEST 3] Tools")
    print("-"*40)
    print(calculate_machines("400"))
    print(score_lead("Flipkart,5200"))
    print(get_sales_tip("finance"))

    print("\n" + "="*60)
    print("  All tests complete!")
    print("="*60)
