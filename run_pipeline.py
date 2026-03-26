#!/usr/bin/env python3
"""
ChaiPoint Lead Generation - Main Runner Script
----------------------------------------------
Run this to execute the full pipeline and print results to console.

Usage:
    python run_pipeline.py                    # All cities, all companies, with AI
    python run_pipeline.py --no-ai            # Skip LLM (faster, no API cost)
    python run_pipeline.py --city Delhi       # Only Delhi companies
    python run_pipeline.py --limit 5          # Only process 5 companies
"""

import argparse
import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Make sure modules are importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.pipeline import LeadGenerationPipeline


def print_results_table(results):
    """Prints a formatted table of results in the console."""
    print("\n" + "="*100)
    print("  CHAI POINT LEAD GENERATION RESULTS")
    print("="*100)
    
    # Header
    print(f"{'Company':<25} {'City':<12} {'Employees':>10} {'Machines':>9} {'Contact':<20} {'Role':<20} {'Score':<8}")
    print("-"*100)
    
    for r in results:
        print(
            f"{r['name'][:24]:<25} "
            f"{r['city'][:11]:<12} "
            f"{r['employee_count']:>10,} "
            f"{r['machines_recommended']:>9} "
            f"{r.get('contact_name','N/A')[:19]:<20} "
            f"{r.get('contact_role','N/A')[:19]:<20} "
            f"{r.get('lead_score','N/A'):<8}"
        )
    
    print("="*100)
    
    # Summary
    total_emp = sum(r["employee_count"] for r in results)
    total_mach = sum(r["machines_recommended"] for r in results)
    high = len([r for r in results if r.get("lead_score") == "High"])
    
    print(f"\nSUMMARY:")
    print(f"  Total Companies  : {len(results)}")
    print(f"  Total Employees  : {total_emp:,}")
    print(f"  Total Machines   : {total_mach}")
    print(f"  High Score Leads : {high}")
    print(f"  Est. Monthly Rev : ₹{total_mach * 150 * 10 * 26:,.0f}")
    print()


def main():
    parser = argparse.ArgumentParser(description="ChaiPoint Lead Generation Pipeline")
    parser.add_argument(
        "--city",
        type=str,
        help="Filter by city (Delhi, Bangalore, Gurgaon, Noida, Mumbai, Hyderabad, Pune, Indore)",
    )
    parser.add_argument("--limit", type=int, help="Max companies to process")
    parser.add_argument("--no-ai", action="store_true", help="Skip LLM insights (uses rule-based scoring)")
    args = parser.parse_args()

    cities = [args.city] if args.city else None
    use_ai = not args.no_ai

    print("\n  CHAI POINT - AI Lead Generation System")
    print("  ─────────────────────────────────────────")
    print(f"  Cities  : {cities or 'All (Delhi, Bangalore, Gurgaon, Noida, Mumbai, Hyderabad, Pune, Indore)'}")
    print(f"  Limit   : {args.limit or 'All companies'}")
    print(f"  AI Mode : {'Enabled (Claude AI)' if use_ai else 'Disabled (Rule-based)'}")
    print()

    pipeline = LeadGenerationPipeline(
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
        use_ai=use_ai
    )
    
    results = pipeline.run(cities=cities, limit=args.limit)
    print_results_table(results)


if __name__ == "__main__":
    main()
