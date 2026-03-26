"""
Database Models for ChaiPoint Lead Generation System
Uses SQLAlchemy ORM to define tables in PostgreSQL (or SQLite for local dev).
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

Base = declarative_base()


class Company(Base):
    """One row = one potential lead for Chai Point."""
    __tablename__ = "companies"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(255), nullable=False)
    city          = Column(String(100))
    industry      = Column(String(150))
    website       = Column(String(300))
    address       = Column(Text)
    linkedin_url  = Column(String(300))

    employee_count       = Column(Integer, default=0)
    employee_source      = Column(String(100))

    machines_recommended = Column(Integer, default=1)

    contact_name     = Column(String(200))
    contact_role     = Column(String(150))
    contact_linkedin = Column(String(300))

    lead_score       = Column(String(20))
    why_good_target  = Column(Text)
    sales_approach   = Column(Text)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id":                   self.id,
            "name":                 self.name,
            "city":                 self.city,
            "industry":             self.industry,
            "website":              self.website,
            "employee_count":       self.employee_count,
            "machines_recommended": self.machines_recommended,
            "contact_name":         self.contact_name,
            "contact_role":         self.contact_role,
            "contact_linkedin":     self.contact_linkedin,
            "lead_score":           self.lead_score,
            "why_good_target":      self.why_good_target,
            "sales_approach":       self.sales_approach,
            "created_at":           str(self.created_at),
        }


def get_engine(database_url: str = None):
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./chaipoint.db")
    return create_engine(url, echo=False)


def get_session(engine=None):
    if engine is None:
        engine = get_engine()
    SessionLocal = sessionmaker(bind=engine)
    return SessionLocal()


def init_db(engine=None):
    if engine is None:
        engine = get_engine()
    Base.metadata.create_all(bind=engine)
    print("Database tables created!")
