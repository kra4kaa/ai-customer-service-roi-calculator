"""Funkcje obliczeniowe dla projektu 12: kalkulator ROI wdrozenia AI.

Modul jest celowo prosty: wszystkie zalozenia sa jawne, a funkcje mozna testowac
bez uruchamiania aplikacji Streamlit.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict, replace
from typing import Dict, Optional

import numpy as np
import pandas as pd


@dataclass
class ROIInputs:
    """Zalozenia dla pojedynczego scenariusza biznesowego."""

    scenario_name: str = "bazowy"
    monthly_inquiries: int = 5000
    avg_minutes_per_inquiry: float = 6.0
    employee_hourly_cost: float = 45.0
    automation_rate: float = 0.45
    resolution_quality: float = 0.90
    initial_implementation_cost: float = 35000.0
    monthly_ai_subscription: float = 2500.0
    monthly_monitoring_cost: float = 1200.0
    ai_error_rate: float = 0.015
    cost_per_error: float = 80.0
    additional_conversion_rate: float = 0.002
    avg_margin_per_extra_conversion: float = 120.0
    implementation_delay_months: int = 1
    monthly_delay_cost: float = 800.0

    def to_dict(self) -> Dict[str, float | str]:
        return asdict(self)


def _safe_divide(numerator: float, denominator: float) -> Optional[float]:
    """Zwraca None, gdy mianownik jest zerowy lub ujemny."""
    if denominator <= 0:
        return None
    return numerator / denominator


def _score_from_thresholds(value: float, thresholds: list[float]) -> int:
    """Zamienia wartość liczbową na skalę 1-5."""
    score = 1
    for threshold in thresholds:
        if value >= threshold:
            score += 1
    return min(score, 5)


def _risk_level(score: int) -> str:
    if score >= 16:
        return "wysokie"
    if score >= 8:
        return "średnie"
    return "niskie"


def _clip(value: float, minimum: float, maximum: float) -> float:
    return min(max(value, minimum), maximum)


def calculate_roi(inputs: ROIInputs) -> Dict[str, float | str | None]:
    """Liczy koszty, korzysci, ROI i okres zwrotu dla jednego scenariusza."""

    # Obecny miesieczny koszt pracy ludzkiej przy obsludze zapytan.
    human_hours_before = inputs.monthly_inquiries * inputs.avg_minutes_per_inquiry / 60
    human_work_cost_before = human_hours_before * inputs.employee_hourly_cost

    # Skutecznie zautomatyzowane zapytania: nie kazda rozmowa przejeta przez AI
    # konczy sie poprawnym rozwiazaniem bez udzialu czlowieka.
    effectively_automated_inquiries = (
        inputs.monthly_inquiries * inputs.automation_rate * inputs.resolution_quality
    )
    saved_hours = effectively_automated_inquiries * inputs.avg_minutes_per_inquiry / 60
    monthly_labor_savings = saved_hours * inputs.employee_hourly_cost

    # Dodatkowe korzysci biznesowe, np. szybsza odpowiedz poprawia konwersje.
    extra_conversions = inputs.monthly_inquiries * inputs.additional_conversion_rate
    additional_revenue = extra_conversions * inputs.avg_margin_per_extra_conversion

    # Koszt blednych automatycznych decyzji / odpowiedzi.
    monthly_error_cost = (
        inputs.monthly_inquiries
        * inputs.automation_rate
        * inputs.ai_error_rate
        * inputs.cost_per_error
    )

    monthly_operating_cost = inputs.monthly_ai_subscription + inputs.monthly_monitoring_cost
    monthly_net_benefit = (
        monthly_labor_savings
        + additional_revenue
        - monthly_operating_cost
        - monthly_error_cost
    )

    active_months_first_year = max(12 - int(inputs.implementation_delay_months), 0)
    delay_cost = max(inputs.implementation_delay_months, 0) * inputs.monthly_delay_cost

    annual_benefits = active_months_first_year * (monthly_labor_savings + additional_revenue)
    annual_operating_costs = active_months_first_year * (monthly_operating_cost + monthly_error_cost)
    first_year_total_cost = inputs.initial_implementation_cost + annual_operating_costs + delay_cost
    first_year_net_benefit = annual_benefits - first_year_total_cost

    roi_ratio = _safe_divide(first_year_net_benefit, first_year_total_cost)
    roi_percent = None if roi_ratio is None else roi_ratio * 100

    payback_months = None
    if monthly_net_benefit > 0:
        payback_months = inputs.implementation_delay_months + (
            inputs.initial_implementation_cost + delay_cost
        ) / monthly_net_benefit

    if roi_percent is not None and roi_percent >= 20 and payback_months is not None and payback_months <= 18:
        recommendation = "wdrażać"
    elif roi_percent is not None and roi_percent > 0:
        recommendation = "pilotaż"
    else:
        recommendation = "odrzucić lub zmienić założenia"

    return {
        "scenario_name": inputs.scenario_name,
        "human_work_cost_before": round(human_work_cost_before, 2),
        "effectively_automated_inquiries": round(effectively_automated_inquiries, 2),
        "saved_hours_monthly": round(saved_hours, 2),
        "monthly_labor_savings": round(monthly_labor_savings, 2),
        "additional_revenue_monthly": round(additional_revenue, 2),
        "monthly_error_cost": round(monthly_error_cost, 2),
        "monthly_operating_cost": round(monthly_operating_cost, 2),
        "monthly_net_benefit": round(monthly_net_benefit, 2),
        "active_months_first_year": active_months_first_year,
        "delay_cost": round(delay_cost, 2),
        "annual_benefits": round(annual_benefits, 2),
        "first_year_total_cost": round(first_year_total_cost, 2),
        "first_year_net_benefit": round(first_year_net_benefit, 2),
        "roi_percent": None if roi_percent is None else round(roi_percent, 2),
        "payback_months": None if payback_months is None else round(payback_months, 2),
        "recommendation": recommendation,
    }


def scenarios_to_dataframe(scenarios: list[ROIInputs]) -> pd.DataFrame:
    """Zamienia liste scenariuszy na tabele wynikow."""
    return pd.DataFrame([calculate_roi(scenario) for scenario in scenarios])


def scenario_summary_dataframe(scenarios: list[ROIInputs]) -> pd.DataFrame:
    """Zwraca uproszczone porownanie scenariuszy do widoku menedzerskiego."""
    rows = []
    for scenario in scenarios:
        result = calculate_roi(scenario)
        threshold = break_even_automation_rate(scenario)
        rows.append(
            {
                "scenario_name": result["scenario_name"],
                "roi_percent": result["roi_percent"],
                "monthly_net_benefit": result["monthly_net_benefit"],
                "payback_months": result["payback_months"],
                "break_even_automation_percent": threshold["break_even_automation_percent"],
                "recommendation": result["recommendation"],
            }
        )
    return pd.DataFrame(rows)


def default_scenarios() -> list[ROIInputs]:
    """Trzy scenariusze wyliczone z domyślnego wariantu bazowego."""
    return scenario_variants_from_base(ROIInputs())


def scenario_variants_from_base(base: ROIInputs) -> list[ROIInputs]:
    """Buduje wariant pesymistyczny i optymistyczny z założeń bazowych użytkownika."""

    pessimistic = replace(
        base,
        scenario_name="pesymistyczny",
        monthly_inquiries=max(int(round(base.monthly_inquiries * 0.90)), 1),
        avg_minutes_per_inquiry=max(base.avg_minutes_per_inquiry * 0.90, 0.1),
        employee_hourly_cost=max(base.employee_hourly_cost * 0.95, 1.0),
        automation_rate=_clip(base.automation_rate * 0.70, 0.0, 0.95),
        resolution_quality=_clip(base.resolution_quality * 0.90, 0.0, 1.0),
        initial_implementation_cost=max(base.initial_implementation_cost * 1.25, 0.0),
        monthly_ai_subscription=max(base.monthly_ai_subscription * 1.15, 0.0),
        monthly_monitoring_cost=max(base.monthly_monitoring_cost * 1.30, 0.0),
        ai_error_rate=_clip(base.ai_error_rate * 2.50, 0.0, 0.25),
        cost_per_error=max(base.cost_per_error * 1.25, 0.0),
        additional_conversion_rate=_clip(base.additional_conversion_rate * 0.50, 0.0, 0.02),
        avg_margin_per_extra_conversion=max(base.avg_margin_per_extra_conversion * 0.85, 0.0),
        implementation_delay_months=min(max(int(base.implementation_delay_months) + 2, 0), 12),
        monthly_delay_cost=max(base.monthly_delay_cost * 1.50, 0.0),
    )
    baseline = replace(base, scenario_name="bazowy")
    optimistic = replace(
        base,
        scenario_name="optymistyczny",
        monthly_inquiries=max(int(round(base.monthly_inquiries * 1.10)), 1),
        avg_minutes_per_inquiry=max(base.avg_minutes_per_inquiry * 1.10, 0.1),
        employee_hourly_cost=max(base.employee_hourly_cost * 1.05, 1.0),
        automation_rate=_clip(base.automation_rate * 1.25 + 0.05, 0.0, 0.95),
        resolution_quality=_clip(base.resolution_quality * 1.05, 0.0, 1.0),
        initial_implementation_cost=max(base.initial_implementation_cost * 0.90, 0.0),
        monthly_ai_subscription=max(base.monthly_ai_subscription * 0.90, 0.0),
        monthly_monitoring_cost=max(base.monthly_monitoring_cost * 0.85, 0.0),
        ai_error_rate=_clip(base.ai_error_rate * 0.60, 0.0, 0.25),
        cost_per_error=max(base.cost_per_error * 0.85, 0.0),
        additional_conversion_rate=_clip(base.additional_conversion_rate * 1.50, 0.0, 0.02),
        avg_margin_per_extra_conversion=max(base.avg_margin_per_extra_conversion * 1.10, 0.0),
        implementation_delay_months=max(int(base.implementation_delay_months) - 1, 0),
        monthly_delay_cost=max(base.monthly_delay_cost * 0.75, 0.0),
    )

    return [pessimistic, baseline, optimistic]


def break_even_automation_rate(inputs: ROIInputs, max_rate: float = 0.95) -> Dict[str, float | str | bool | None]:
    """Wyznacza minimalny poziom automatyzacji potrzebny do ROI >= 0 w pierwszym roku."""

    active_months = max(12 - int(inputs.implementation_delay_months), 0)
    if active_months <= 0:
        return {
            "break_even_automation_rate": None,
            "break_even_automation_percent": None,
            "feasible": False,
            "message": "brak miesięcy operacyjnych w pierwszym roku",
        }

    labor_saving_per_automation_point = (
        inputs.monthly_inquiries
        * inputs.resolution_quality
        * inputs.avg_minutes_per_inquiry
        / 60
        * inputs.employee_hourly_cost
    )
    error_cost_per_automation_point = (
        inputs.monthly_inquiries * inputs.ai_error_rate * inputs.cost_per_error
    )
    variable_gain_per_automation_point = (
        labor_saving_per_automation_point - error_cost_per_automation_point
    )

    if variable_gain_per_automation_point <= 0:
        return {
            "break_even_automation_rate": None,
            "break_even_automation_percent": None,
            "feasible": False,
            "message": "koszt błędów jest zbyt wysoki względem oszczędności pracy",
        }

    additional_revenue = (
        inputs.monthly_inquiries
        * inputs.additional_conversion_rate
        * inputs.avg_margin_per_extra_conversion
    )
    fixed_operating_cost = inputs.monthly_ai_subscription + inputs.monthly_monitoring_cost
    delay_cost = max(inputs.implementation_delay_months, 0) * inputs.monthly_delay_cost

    numerator = (
        inputs.initial_implementation_cost
        + delay_cost
        + active_months * fixed_operating_cost
        - active_months * additional_revenue
    )
    denominator = active_months * variable_gain_per_automation_point
    threshold = numerator / denominator

    if threshold <= 0:
        message = "projekt rentowny nawet przy zerowej automatyzacji"
    elif threshold <= max_rate:
        message = "próg opłacalności jest osiągalny"
    else:
        message = "próg opłacalności przekracza realistyczny zakres automatyzacji"

    return {
        "break_even_automation_rate": round(threshold, 4),
        "break_even_automation_percent": round(threshold * 100, 2),
        "feasible": 0 <= threshold <= max_rate,
        "message": message,
    }


def sensitivity_analysis(base: ROIInputs, parameter: str, values: list[float]) -> pd.DataFrame:
    """Liczy ROI dla kolejnych wartości wybranego parametru wejściowego."""

    if parameter not in ROIInputs.__dataclass_fields__:
        raise ValueError(f"Nieznany parametr: {parameter}")

    rows = []
    for value in values:
        scenario = replace(base, scenario_name=f"{parameter}={value}", **{parameter: value})
        result = calculate_roi(scenario)
        rows.append(
            {
                "parameter": parameter,
                "value": value,
                "roi_percent": result["roi_percent"],
                "monthly_net_benefit": result["monthly_net_benefit"],
                "payback_months": result["payback_months"],
                "recommendation": result["recommendation"],
            }
        )
    return pd.DataFrame(rows)


def risk_matrix(inputs: ROIInputs) -> pd.DataFrame:
    """Buduje dynamiczna macierz ryzyka w skali 1-5 na podstawie zalozen."""
    result = calculate_roi(inputs)
    break_even = break_even_automation_rate(inputs)
    benefits_monthly = max(
        float(result["monthly_labor_savings"]) + float(result["additional_revenue_monthly"]),
        1.0,
    )
    error_ratio = float(result["monthly_error_cost"]) / benefits_monthly
    operating_ratio = float(result["monthly_operating_cost"]) / benefits_monthly
    delay_ratio = float(result["delay_cost"]) / max(inputs.initial_implementation_cost, 1.0)
    threshold = break_even["break_even_automation_rate"]

    if threshold is None:
        automation_gap = 1.0
    else:
        automation_gap = max(float(threshold) - inputs.automation_rate, 0.0)

    risks = [
        {
            "risk_code": "R1",
            "risk_name": "Niska automatyzacja",
            "probability": _score_from_thresholds(1 - inputs.automation_rate, [0.25, 0.40, 0.55, 0.70]),
            "impact": _score_from_thresholds(automation_gap, [0.00, 0.05, 0.15, 0.30]),
            "management_hint": "Zweryfikować realny odsetek spraw, które AI rozwiązuje bez konsultanta.",
        },
        {
            "risk_code": "R2",
            "risk_name": "Koszt błędów AI",
            "probability": _score_from_thresholds(inputs.ai_error_rate, [0.01, 0.03, 0.06, 0.10]),
            "impact": _score_from_thresholds(error_ratio, [0.05, 0.12, 0.25, 0.40]),
            "management_hint": "Monitorować reklamacje, eskalacje i koszt pojedynczej błędnej odpowiedzi.",
        },
        {
            "risk_code": "R3",
            "risk_name": "Opóźnienie projektu",
            "probability": _score_from_thresholds(float(inputs.implementation_delay_months), [1, 2, 3, 5]),
            "impact": _score_from_thresholds(delay_ratio, [0.03, 0.08, 0.15, 0.25]),
            "management_hint": "Ograniczyć zakres MVP i pilnować harmonogramu wdrożenia.",
        },
        {
            "risk_code": "R4",
            "risk_name": "Koszty monitoringu",
            "probability": _score_from_thresholds(inputs.monthly_monitoring_cost / benefits_monthly, [0.08, 0.15, 0.25, 0.40]),
            "impact": _score_from_thresholds(operating_ratio, [0.25, 0.40, 0.60, 0.85]),
            "management_hint": "Ustalić budżet utrzymania, przeglądów jakości i obsługi wyjątków.",
        },
        {
            "risk_code": "R5",
            "risk_name": "Niska jakość odpowiedzi",
            "probability": _score_from_thresholds(1 - inputs.resolution_quality, [0.05, 0.10, 0.18, 0.28]),
            "impact": _score_from_thresholds((1 - inputs.resolution_quality) + inputs.ai_error_rate, [0.08, 0.14, 0.22, 0.35]),
            "management_hint": "Testować odpowiedzi AI na realnych kategoriach zapytań przed pełnym wdrożeniem.",
        },
    ]

    for risk in risks:
        risk["risk_score"] = int(risk["probability"] * risk["impact"])
        risk["risk_level"] = _risk_level(risk["risk_score"])

    return pd.DataFrame(risks)


def monte_carlo_simulation(
    base: ROIInputs,
    n: int = 5000,
    seed: int = 42,
) -> pd.DataFrame:
    """Uruchamia prosta symulacje Monte Carlo dla ROI.

    Uzywamy rozkladow trojkatnych, bo sa zrozumiale biznesowo:
    minimum - scenariusz slabszy, mode - zalozenie bazowe, maximum - scenariusz lepszy.
    """

    rng = np.random.default_rng(seed)

    def tri(value: float, low_factor: float, high_factor: float, min_value: float = 0.0) -> np.ndarray:
        left = max(value * low_factor, min_value)
        mode = max(value, min_value)
        right = max(value * high_factor, mode + 1e-9)
        return rng.triangular(left, mode, right, n)

    monthly_inquiries = tri(base.monthly_inquiries, 0.75, 1.30, 1)
    avg_minutes = tri(base.avg_minutes_per_inquiry, 0.75, 1.30, 0.1)
    hourly_cost = tri(base.employee_hourly_cost, 0.85, 1.20, 1)
    automation_rate = np.clip(tri(base.automation_rate, 0.60, 1.35, 0), 0, 0.95)
    resolution_quality = np.clip(tri(base.resolution_quality, 0.85, 1.08, 0), 0, 1)
    initial_cost = tri(base.initial_implementation_cost, 0.80, 1.35, 0)
    monthly_subscription = tri(base.monthly_ai_subscription, 0.85, 1.25, 0)
    monthly_monitoring = tri(base.monthly_monitoring_cost, 0.80, 1.35, 0)
    error_rate = np.clip(tri(base.ai_error_rate, 0.50, 2.00, 0), 0, 0.25)
    cost_per_error = tri(base.cost_per_error, 0.75, 1.60, 0)
    conversion_rate = np.clip(tri(base.additional_conversion_rate, 0.30, 1.80, 0), 0, 0.02)
    margin = tri(base.avg_margin_per_extra_conversion, 0.75, 1.35, 0)
    delay_base = max(float(base.implementation_delay_months), 1.0)
    delay_months = np.clip(np.rint(tri(delay_base, 0.0, 3.0, 0)), 0, 4)
    monthly_delay_cost = tri(max(base.monthly_delay_cost, 500), 0.50, 1.80, 0)

    rows = []
    for i in range(n):
        inputs = ROIInputs(
            scenario_name=f"MC_{i + 1}",
            monthly_inquiries=int(monthly_inquiries[i]),
            avg_minutes_per_inquiry=float(avg_minutes[i]),
            employee_hourly_cost=float(hourly_cost[i]),
            automation_rate=float(automation_rate[i]),
            resolution_quality=float(resolution_quality[i]),
            initial_implementation_cost=float(initial_cost[i]),
            monthly_ai_subscription=float(monthly_subscription[i]),
            monthly_monitoring_cost=float(monthly_monitoring[i]),
            ai_error_rate=float(error_rate[i]),
            cost_per_error=float(cost_per_error[i]),
            additional_conversion_rate=float(conversion_rate[i]),
            avg_margin_per_extra_conversion=float(margin[i]),
            implementation_delay_months=int(delay_months[i]),
            monthly_delay_cost=float(monthly_delay_cost[i]),
        )
        rows.append(calculate_roi(inputs))

    return pd.DataFrame(rows)


def monte_carlo_summary(df: pd.DataFrame) -> Dict[str, float | None]:
    """Podsumowanie wynikow Monte Carlo."""
    roi = df["roi_percent"].dropna()
    payback = df["payback_months"].dropna()

    return {
        "roi_mean": round(float(roi.mean()), 2),
        "roi_p10": round(float(roi.quantile(0.10)), 2),
        "roi_p50": round(float(roi.quantile(0.50)), 2),
        "roi_p90": round(float(roi.quantile(0.90)), 2),
        "probability_roi_positive": round(float((roi > 0).mean() * 100), 2),
        "probability_recommend_implement": round(float((df["recommendation"] == "wdrażać").mean() * 100), 2),
        "payback_median": None if payback.empty else round(float(payback.median()), 2),
    }
