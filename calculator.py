import json
import os

base_dir = os.path.dirname(os.path.abspath(__file__))
factors_path = os.path.join(base_dir, "data", "ipcc_factors.json")

with open(factors_path) as f:
    FACTORS = json.load(f)

def calculate_emissions(sector, production, coal, diesel, electricity):
    f = FACTORS[sector]

    scope1 = (coal * f["coal_factor"]) + (diesel * f["diesel_factor"])
    scope2 = electricity * f["electricity_factor"]

    if sector == "cement":
        process = production * f["process_factor"]
        scope1 += process

    total_emissions = scope1 + scope2
    intensity = total_emissions / production if production > 0 else 0

    target_fy2526 = f["bee_target_fy2526"]
    target_fy2627 = f["bee_target_fy2627"]
    gap_fy2526 = intensity - target_fy2526
    gap_fy2627 = intensity - target_fy2627

    ccc_price = 900

    if gap_fy2526 < 0:
        credits = abs(gap_fy2526) * production
        revenue = credits * ccc_price
        penalty = 0
        status = "ON TRACK"
    else:
        credits = 0
        revenue = 0
        penalty = gap_fy2526 * production * ccc_price * 2
        status = "AT RISK"

    return {
        "sector": f["name"],
        "production": production,
        "scope1_emissions": round(scope1, 2),
        "scope2_emissions": round(scope2, 2),
        "total_emissions": round(total_emissions, 2),
        "emission_intensity": round(intensity, 4),
        "bee_target_fy2526": target_fy2526,
        "bee_target_fy2627": target_fy2627,
        "gap_fy2526": round(gap_fy2526, 4),
        "gap_fy2627": round(gap_fy2627, 4),
        "compliance_status": status,
        "potential_credits": round(credits, 2),
        "potential_revenue_rs": round(revenue, 2),
        "penalty_risk_rs": round(penalty, 2),
        "unit": f["unit"]
    }