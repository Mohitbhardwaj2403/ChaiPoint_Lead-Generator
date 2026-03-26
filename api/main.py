"""
FastAPI Backend for ChaiPoint Lead Generation System
----------------------------------------------------
Exposes REST API endpoints for:
- Running the pipeline
- Fetching leads
- Getting statistics

Run with: uvicorn api.main:app --reload
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import os
import sys

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.pipeline import LeadGenerationPipeline
from database.models import Company, get_engine, get_session, init_db
from models.cities import all_city_values

# Initialize FastAPI app
app = FastAPI(
    title="ChaiPoint Lead Generation API",
    description="AI-powered B2B lead generation for tea vending machines",
    version="1.0.0"
)

# CORS: default "*" for local dev. Set CORS_ORIGINS=https://app.example.com,http://localhost:3000 for production
_cors_raw = os.getenv("CORS_ORIGINS", "*").strip()
_cors_origins = ["*"] if _cors_raw == "*" else [o.strip() for o in _cors_raw.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
engine = get_engine()
init_db(engine)


# ── Request/Response Models ──────────────────────────────────

class PipelineRequest(BaseModel):
    cities: List[str] = Field(
        default_factory=all_city_values,
        description="Defaults to every city in models.schemas.City when omitted.",
    )
    limit: Optional[int] = None
    use_ai: Optional[bool] = True


class LeadResponse(BaseModel):
    id: int
    name: str
    city: str
    industry: str
    website: str
    employee_count: int
    machines_recommended: int
    contact_name: str
    contact_role: str
    lead_score: str
    why_good_target: str
    sales_approach: str


# ── API Endpoints ────────────────────────────────────────────

@app.get("/")
def root():
    """Health check endpoint."""
    return {
        "status": "running",
        "message": "ChaiPoint Lead Generation API is live!",
        "docs": "/docs"
    }


@app.post("/api/run-pipeline")
async def run_pipeline(request: PipelineRequest):
    """
    Triggers the full AI pipeline.
    Finds companies, estimates employees, recommends machines, finds contacts, scores leads.
    """
    try:
        pipeline = LeadGenerationPipeline(
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            use_ai=request.use_ai
        )
        results = pipeline.run(
            cities=request.cities,
            limit=request.limit
        )
        return {
            "success": True,
            "message": f"Pipeline completed. Processed {len(results)} companies.",
            "count": len(results),
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/leads")
def get_leads(
    city: Optional[str] = None,
    lead_score: Optional[str] = None,
    min_employees: Optional[int] = None
):
    """
    Fetch all saved leads with optional filters.
    
    Query params:
        city: Filter by city name
        lead_score: Filter by "High", "Medium", or "Low"
        min_employees: Only show companies with >= N employees
    """
    session = get_session(engine)
    try:
        query = session.query(Company)
        
        if city:
            query = query.filter(Company.city == city)
        if lead_score:
            query = query.filter(Company.lead_score == lead_score)
        if min_employees:
            query = query.filter(Company.employee_count >= min_employees)
        
        companies = query.order_by(Company.employee_count.desc()).all()
        return {"count": len(companies), "data": [c.to_dict() for c in companies]}
    
    finally:
        session.close()


@app.get("/api/stats")
def get_stats():
    """Returns summary statistics for the dashboard."""
    session = get_session(engine)
    try:
        all_companies = session.query(Company).all()
        
        if not all_companies:
            return {"message": "No data yet. Run the pipeline first!"}
        
        total_employees   = sum(c.employee_count or 0 for c in all_companies)
        total_machines    = sum(c.machines_recommended or 0 for c in all_companies)
        high_leads        = len([c for c in all_companies if c.lead_score == "High"])
        medium_leads      = len([c for c in all_companies if c.lead_score == "Medium"])
        low_leads         = len([c for c in all_companies if c.lead_score == "Low"])
        
        city_breakdown = {}
        for c in all_companies:
            city_breakdown[c.city] = city_breakdown.get(c.city, 0) + 1
        
        return {
            "total_companies":    len(all_companies),
            "total_employees":    total_employees,
            "total_machines":     total_machines,
            "estimated_revenue":  total_machines * 150 * 10 * 26,  # cups/day * price * days
            "lead_breakdown":     {"High": high_leads, "Medium": medium_leads, "Low": low_leads},
            "city_breakdown":     city_breakdown,
        }
    finally:
        session.close()


@app.delete("/api/leads/{lead_id}")
def delete_lead(lead_id: int):
    """Delete a specific lead by ID."""
    session = get_session(engine)
    try:
        company = session.query(Company).filter_by(id=lead_id).first()
        if not company:
            raise HTTPException(status_code=404, detail="Lead not found")
        session.delete(company)
        session.commit()
        return {"success": True, "message": f"Lead {lead_id} deleted"}
    finally:
        session.close()
