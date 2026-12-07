import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from backend.ingestion.weather_loader import load_imd_weather_normals


def predict_risk(panchayat_id: str, issues: list[dict], clusters: list[dict]) -> list[dict]:
    """Combines pandas monthly frequency trend + scikit-learn LinearRegression + IMD 1991-2020 rainfall normals.
    Always outputs 'Estimated risk', never 'Guaranteed prediction'.
    """
    imd = load_imd_weather_normals()
    months_info = imd["monthly_normals"]
    month_order = ["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    rain_by_month = {m["month"]: m for m in months_info}

    if not issues:
        return []

    df = pd.DataFrame(issues)
    df["dt"] = pd.to_datetime(df["reported_date"])
    df["month_abbr"] = df["dt"].dt.strftime("%b")

    focus_pairs = [tuple(pair) for pair in df.groupby(['category', 'ward_label']).size().sort_values(ascending=False).head(5).index]

    results = []
    for idx, (cat, ward) in enumerate(focus_pairs, start=1):
        ward_sub = df[(df['category'] == cat) & (df['ward_label'] == ward)]
        series_counts = [int((ward_sub['month_abbr'] == m).sum()) for m in month_order]
        if sum(series_counts) == 0:
            continue

        # Moving average + LinearRegression slope
        x = np.arange(len(series_counts)).reshape(-1, 1)
        y = np.array(series_counts, dtype=float)
        model = LinearRegression().fit(x, y)
        next_3 = [max(1, round(float(model.predict(np.array([[len(series_counts) + k]]))[0]), 1)) for k in range(3)]

        # Incorporate official IMD Northeast Monsoon stress for Drainage / Roads vs summer stress for Water
        nov_rain = rain_by_month.get("Nov", {"rainfall_mm": 373.6, "drainage_stress_factor": 1.0})
        jun_rain = rain_by_month.get("Jun", {"rainfall_mm": 58.8, "water_scarcity_factor": 0.72})

        slope = float(model.coef_[0])
        unresolved = int((ward_sub["status"] != "Resolved").sum())
        cluster_hits = sum(1 for c in clusters if c["category"] == cat and c["ward_label"] == ward)

        if cat in ("Drainage", "Roads"):
            weather_boost = nov_rain["drainage_stress_factor"] * 22.0
            weather_factor = f"IMD Nov Normal: {nov_rain['rainfall_mm']} mm (NE Monsoon peak)"
            reason = "Historical increase in drainage/road-related records during high-rainfall Northeast Monsoon periods."
        elif cat == "Water":
            weather_boost = jun_rain["water_scarcity_factor"] * 18.0
            weather_factor = f"IMD Dry/Pre-Monsoon Stress Index: {int(jun_rain['water_scarcity_factor']*100)}%"
            reason = "Seasonal water-supply pressure & turbidity complaints during low-rainfall / valve stress intervals."
        else:
            weather_boost = 8.0
            weather_factor = "Seasonal operational & urban growth drift"
            reason = "Recurring localized complaint frequency and unresolved backlog."

        raw_conf = 38.0 + max(0.0, slope * 8.0) + min(22.0, unresolved * 3.5) + cluster_hits * 9.0 + weather_boost * 0.55
        confidence_pct = round(min(92.0, max(24.0, raw_conf)), 0)

        risk_tier = "HIGH" if confidence_pct >= 68 else ("MEDIUM" if confidence_pct >= 45 else "LOW")

        results.append({
            "prediction_id": f"PRED-{panchayat_id[-4:]}-{idx:02d}",
            "panchayat_id": panchayat_id,
            "ward_label": ward,
            "category": cat,
            "estimated_risk": risk_tier,
            "confidence_pct": confidence_pct,
            "expected_period": "Next 30 days",
            "reason": reason,
            "weather_factor": weather_factor,
            "historical_series": [
                {"month": m, "actual": int(series_counts[i]), "rainfall_mm": rain_by_month[m]["rainfall_mm"]}
                for i, m in enumerate(month_order)
            ],
            "forecast_series": [
                {"month": f"Next+{k+1}M", "estimated": next_3[k]} for k in range(3)
            ],
            "disclaimer": "Estimated risk based on submitted issue trends and IMD climatological normals — not a guaranteed prediction.",
            "analysis_type": "CIVICNEXUS AI ANALYSIS",
        })

    results.sort(key=lambda r: r["confidence_pct"], reverse=True)
    return results

