from pathlib import Path
import py_compile

import pytest

from src.roi import (
    ROIInputs,
    break_even_automation_rate,
    calculate_roi,
    default_scenarios,
    monte_carlo_simulation,
    monte_carlo_summary,
    risk_matrix,
    scenario_variants_from_base,
    scenario_summary_dataframe,
    sensitivity_analysis,
)
from src.reporting import build_docx_report


def test_calculate_roi_returns_basic_fields():
    result = calculate_roi(ROIInputs())
    assert "roi_percent" in result
    assert "payback_months" in result
    assert "recommendation" in result


def test_base_scenario_formula_values_are_stable():
    result = calculate_roi(ROIInputs())
    assert result["monthly_labor_savings"] == pytest.approx(9112.5)
    assert result["monthly_error_cost"] == pytest.approx(2700.0)
    assert result["active_months_first_year"] == 11
    assert result["delay_cost"] == pytest.approx(800.0)
    assert result["first_year_total_cost"] == pytest.approx(106200.0)
    assert result["roi_percent"] == pytest.approx(6.81)
    assert result["payback_months"] == pytest.approx(10.15)
    assert result["recommendation"] == "pilotaż"


def test_default_scenarios_have_three_variants():
    scenarios = default_scenarios()
    assert len(scenarios) == 3
    assert {s.scenario_name for s in scenarios} == {"pesymistyczny", "bazowy", "optymistyczny"}


def test_scenario_variants_are_derived_from_user_base():
    base = ROIInputs(monthly_inquiries=7000, automation_rate=0.50, resolution_quality=0.88)
    scenarios = scenario_variants_from_base(base)

    assert [scenario.scenario_name for scenario in scenarios] == ["pesymistyczny", "bazowy", "optymistyczny"]
    assert scenarios[1].monthly_inquiries == 7000
    assert scenarios[0].automation_rate < scenarios[1].automation_rate < scenarios[2].automation_rate

    summary = scenario_summary_dataframe(scenarios)
    assert len(summary) == 3
    assert set(summary["scenario_name"]) == {"pesymistyczny", "bazowy", "optymistyczny"}


def test_negative_business_case_has_no_payback():
    result = calculate_roi(
        ROIInputs(
            automation_rate=0.0,
            additional_conversion_rate=0.0,
            implementation_delay_months=2,
        )
    )
    assert result["monthly_net_benefit"] < 0
    assert result["payback_months"] is None
    assert result["recommendation"] == "odrzucić lub zmienić założenia"


def test_break_even_automation_rate_for_base_case():
    threshold = break_even_automation_rate(ROIInputs())
    assert threshold["feasible"] is True
    assert threshold["break_even_automation_percent"] == pytest.approx(40.38)


def test_break_even_detects_no_operating_months():
    threshold = break_even_automation_rate(ROIInputs(implementation_delay_months=12))
    assert threshold["feasible"] is False
    assert threshold["break_even_automation_rate"] is None


def test_sensitivity_analysis_returns_one_row_per_value():
    df = sensitivity_analysis(ROIInputs(), "automation_rate", [0.2, 0.45, 0.7])
    assert list(df["value"]) == [0.2, 0.45, 0.7]
    assert df.loc[df["value"] == 0.7, "recommendation"].iloc[0] == "wdrażać"


def test_scenario_summary_has_manager_columns():
    df = scenario_summary_dataframe(default_scenarios())
    assert list(df.columns) == [
        "scenario_name",
        "roi_percent",
        "monthly_net_benefit",
        "payback_months",
        "break_even_automation_percent",
        "recommendation",
    ]
    assert len(df) == 3


def test_risk_matrix_is_dynamic_and_ranked():
    base = risk_matrix(ROIInputs())
    risky = risk_matrix(ROIInputs(automation_rate=0.15, ai_error_rate=0.10, implementation_delay_months=5))

    assert len(base) == 5
    assert {
        "risk_code",
        "risk_name",
        "probability",
        "impact",
        "risk_score",
        "risk_level",
        "management_hint",
    }.issubset(base.columns)
    assert list(base["risk_code"]) == ["R1", "R2", "R3", "R4", "R5"]
    assert base["probability"].between(1, 5).all()
    assert base["impact"].between(1, 5).all()
    assert risky["risk_score"].sum() > base["risk_score"].sum()


def test_monte_carlo_summary_has_probability():
    df = monte_carlo_simulation(ROIInputs(), n=100, seed=1)
    summary = monte_carlo_summary(df)
    assert 0 <= summary["probability_roi_positive"] <= 100


def test_docx_report_builds_downloadable_file():
    base = ROIInputs()
    scenario_summary = scenario_summary_dataframe(scenario_variants_from_base(base))
    summary = monte_carlo_summary(monte_carlo_simulation(base, n=50, seed=1))

    report = build_docx_report(
        inputs=base,
        result=calculate_roi(base),
        break_even=break_even_automation_rate(base),
        scenario_summary=scenario_summary,
        risk_df=risk_matrix(base),
        monte_carlo=summary,
        interpretation="Krótka interpretacja testowa.",
    )

    assert report.startswith(b"PK")
    assert len(report) > 20_000


def test_scenario_chart_uses_safe_internal_field_names():
    app_path = Path(__file__).resolve().parents[1] / "app" / "app.py"
    source = app_path.read_text(encoding="utf-8")
    assert 'rename(columns={"scenario_name": "scenario", value_column: "value"})' in source
    assert 'y=alt.Y("value:Q"' in source
    assert 'f"{title}:Q"' not in source


def test_streamlit_app_file_compiles():
    app_path = Path(__file__).resolve().parents[1] / "app" / "app.py"
    py_compile.compile(str(app_path), doraise=True)
