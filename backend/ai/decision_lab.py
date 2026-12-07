def simulate_decision_lab(
    panchayat_id: str,
    category: str,
    ward_label: str,
    budget_inr: float,
    workforce_count: int,
    implementation_days: int,
    baseline_open_count: int = 12,
    baseline_risk_pct: float = 78.0,
) -> dict:
    """DecisionLab strategic intervention simulator.
    Produces strictly labelled MODELLED ESTIMATES comparing an intervention against a 'No Action' baseline.
    """
    budget_lakh = budget_inr / 100000.0
    speed_factor = max(0.55, min(1.25, 30.0 / max(5.0, float(implementation_days))))
    crew_factor = min(1.20, 0.50 + workforce_count * 0.04)

    risk_reduction_pct = round(min(78.0, max(12.0, (budget_lakh * 11.5) * speed_factor * crew_factor)), 1)
    recurrence_reduction_pct = round(min(82.0, max(10.0, risk_reduction_pct * 0.92)), 1)
    estimated_beneficiaries = int(max(120, round((budget_lakh * 260) + (baseline_open_count * 45) + (workforce_count * 18))))
    impact_per_1000_inr = round((risk_reduction_pct * 10.0) / max(1.0, budget_inr / 1000.0), 2)

    post_risk_pct = round(max(10.0, baseline_risk_pct - risk_reduction_pct), 1)
    no_action_risk_pct = round(min(96.0, baseline_risk_pct + 9.0), 1)

    return {
        "panchayat_id": panchayat_id,
        "category": category,
        "ward_label": ward_label,
        "inputs": {
            "budget_inr": budget_inr,
            "workforce_count": workforce_count,
            "implementation_days": implementation_days,
        },
        "no_action_scenario": {
            "label": "No Action Baseline (30-Day Projection)",
            "projected_risk_pct": no_action_risk_pct,
            "recurrence_reduction_pct": 0.0,
            "estimated_beneficiaries": 0,
            "note": "Unresolved backlog and seasonal stress increase expected disruption.",
        },
        "intervention_scenario": {
            "label": f"Targeted {category} Intervention ({ward_label})",
            "projected_risk_pct": post_risk_pct,
            "risk_reduction_pct": risk_reduction_pct,
            "recurrence_reduction_pct": recurrence_reduction_pct,
            "estimated_beneficiaries": estimated_beneficiaries,
            "impact_per_1000_inr": impact_per_1000_inr,
        },
        "recommendations": {
            "short_term": f"Deploy {workforce_count}-person crew in {ward_label} within {min(7, implementation_days)} days to clear critical {category.lower()} bottlenecks.",
            "long_term": f"Integrate preventive {category.lower()} maintenance into next GPDP cycle with GIS hotspot monitoring.",
        },
        "model_label": "MODELLED ESTIMATE (CIVICNEXUS DecisionLab)",
        "disclaimer": "Outputs are modelled decision-support estimates based on synthetic history and user-supplied parameters, not guaranteed real-world outcomes.",
    }


PRESET_SCENARIOS = [
    {
        "id": "scn-ward3-drainage",
        "title": "Ward 3 Pre-Monsoon Drainage Desilting",
        "category": "Drainage",
        "ward_label": "Ward 3",
        "budget_inr": 350000,
        "workforce_count": 12,
        "implementation_days": 14,
    },
    {
        "id": "scn-ward1-water",
        "title": "Ward 1 Drinking Water Pipeline & Valve Upgrade",
        "category": "Water",
        "ward_label": "Ward 1",
        "budget_inr": 450000,
        "workforce_count": 8,
        "implementation_days": 21,
    },
    {
        "id": "scn-ward5-roads",
        "title": "Ward 5 Approach Road Shoulder & Pothole Stabilization",
        "category": "Roads",
        "ward_label": "Ward 5",
        "budget_inr": 600000,
        "workforce_count": 14,
        "implementation_days": 30,
    },
]
