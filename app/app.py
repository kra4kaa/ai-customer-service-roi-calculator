"""Aplikacja Streamlit: kalkulator ROI wdrozenia AI w obsludze klienta."""

from __future__ import annotations

import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.roi import (  # noqa: E402
    ROIInputs,
    break_even_automation_rate,
    calculate_roi,
    monte_carlo_simulation,
    monte_carlo_summary,
    risk_matrix,
    scenario_variants_from_base,
    scenario_summary_dataframe,
    sensitivity_analysis,
)
from src.reporting import build_docx_report  # noqa: E402

DETAIL_KEYS = [
    "human_work_cost_before",
    "monthly_labor_savings",
    "additional_revenue_monthly",
    "monthly_error_cost",
    "monthly_operating_cost",
    "monthly_net_benefit",
    "active_months_first_year",
    "delay_cost",
    "first_year_net_benefit",
]

DETAIL_LABELS = {
    "human_work_cost_before": "Koszt pracy przed wdrożeniem [PLN/mies.]",
    "monthly_labor_savings": "Miesięczna oszczędność pracy [PLN]",
    "additional_revenue_monthly": "Dodatkowa marża [PLN/mies.]",
    "monthly_error_cost": "Miesięczny koszt błędów AI [PLN]",
    "monthly_operating_cost": "Miesięczny koszt operacyjny [PLN]",
    "monthly_net_benefit": "Miesięczny wynik netto [PLN]",
    "active_months_first_year": "Aktywne miesiące w 1. roku",
    "delay_cost": "Koszt opóźnienia [PLN]",
    "first_year_net_benefit": "Wynik netto w 1. roku [PLN]",
}

SCENARIO_COLUMNS = {
    "scenario_name": "Scenariusz",
    "roi_percent": "ROI w 1. roku [%]",
    "monthly_net_benefit": "Miesięczny wynik netto [PLN]",
    "payback_months": "Okres zwrotu [mies.]",
    "break_even_automation_percent": "Próg automatyzacji [%]",
    "recommendation": "Rekomendacja",
}

SENSITIVITY_COLUMNS = {
    "parameter": "Parametr",
    "value": "Wartość",
    "roi_percent": "ROI w 1. roku [%]",
    "monthly_net_benefit": "Miesięczny wynik netto [PLN]",
    "payback_months": "Okres zwrotu [mies.]",
    "recommendation": "Rekomendacja",
}

RISK_COLUMNS = {
    "risk_code": "Kod",
    "risk_name": "Ryzyko",
    "probability": "Prawdopodobieństwo",
    "impact": "Wpływ",
    "risk_score": "Poziom ryzyka",
    "risk_level": "Ocena",
    "management_hint": "Działanie menedżerskie",
}

MONTE_CARLO_LABELS = {
    "roi_mean": "Średnie ROI [%]",
    "roi_p10": "Percentyl 10% ROI [%]",
    "roi_p50": "Mediana ROI [%]",
    "roi_p90": "Percentyl 90% ROI [%]",
    "probability_roi_positive": "Prawdopodobieństwo ROI > 0 [%]",
    "probability_recommend_implement": "Prawdopodobieństwo rekomendacji wdrożenia [%]",
    "payback_median": "Mediana okresu zwrotu [mies.]",
}


def format_value(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "brak"
    if isinstance(value, float):
        return f"{value:,.2f}".replace(",", " ")
    if isinstance(value, int):
        return f"{value:,}".replace(",", " ")
    return str(value)


def decision_status(recommendation: str) -> str:
    if recommendation == "wdrażać":
        return "WDRAŻAĆ"
    if recommendation == "pilotaż":
        return "PILOTAŻ"
    return "ODRZUCIĆ"


def recommendation_text(recommendation: str) -> tuple[str, str]:
    if recommendation == "wdrażać":
        return (
            "success",
            "Projekt ma dodatni potencjał ekonomiczny. Rekomendowane jest wdrożenie po krótkim pilotażu kontrolnym.",
        )
    if recommendation == "pilotaż":
        return (
            "warning",
            "Projekt może być opłacalny, ale wymaga pilotażu i kontroli kosztów, jakości odpowiedzi oraz realnego poziomu automatyzacji.",
        )
    return (
        "error",
        "Przy podanych założeniach projekt nie jest wystarczająco opłacalny. Należy zmniejszyć koszty, poprawić skuteczność AI albo ograniczyć zakres wdrożenia.",
    )


def show_recommendation(recommendation: str) -> None:
    status, text = recommendation_text(recommendation)
    if status == "success":
        st.success(text)
    elif status == "warning":
        st.warning(text)
    else:
        st.error(text)


def interpretation_text(result: dict, break_even: dict) -> str:
    roi = result["roi_percent"]
    payback = result["payback_months"]
    threshold = break_even["break_even_automation_percent"]

    roi_part = (
        "ROI w pierwszym roku jest dodatnie, więc projekt ma potencjał ekonomiczny."
        if roi is not None and roi > 0
        else "ROI w pierwszym roku jest ujemne, więc przy tych założeniach projekt nie pokrywa kosztów."
    )
    payback_part = (
        f"Okres zwrotu wynosi około {payback:.1f} miesiąca, co pozwala ocenić, jak szybko inwestycja zacznie się zwracać."
        if payback is not None
        else "Okres zwrotu nie występuje, ponieważ miesięczny wynik netto jest ujemny."
    )
    threshold_part = (
        f"Próg opłacalności na poziomie {threshold:.1f}% oznacza minimalny realny udział zapytań, które AI powinno przejąć, aby projekt nie był stratny."
        if threshold is not None
        else "Próg opłacalności nie jest osiągalny przy obecnym układzie kosztów i korzyści."
    )
    return f"{roi_part} {payback_part} {threshold_part}"


def details_dataframe(result: dict) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Wskaźnik": [DETAIL_LABELS[key] for key in DETAIL_KEYS],
            "Wartość": [format_value(result[key]) for key in DETAIL_KEYS],
        }
    )


def readable_scenario_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns=SCENARIO_COLUMNS)


def readable_sensitivity_dataframe(df: pd.DataFrame, parameter_label: str) -> pd.DataFrame:
    readable = df.copy()
    readable["parameter"] = parameter_label
    return readable.rename(columns=SENSITIVITY_COLUMNS)


def monte_carlo_dataframe(summary: dict) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Miara": [MONTE_CARLO_LABELS.get(key, key) for key in summary.keys()],
            "Wartość": [format_value(value) for value in summary.values()],
        }
    )


def readable_risk_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns=RISK_COLUMNS)


def risk_chart(df: pd.DataFrame):
    readable = readable_risk_dataframe(df)
    base = (
        alt.Chart(readable)
        .mark_circle(size=420, opacity=0.9)
        .encode(
            x=alt.X(
                "Prawdopodobieństwo:Q",
                scale=alt.Scale(domain=[0.5, 5.5]),
                axis=alt.Axis(values=[1, 2, 3, 4, 5]),
            ),
            y=alt.Y(
                "Wpływ:Q",
                scale=alt.Scale(domain=[0.5, 5.5]),
                axis=alt.Axis(values=[1, 2, 3, 4, 5]),
            ),
            color=alt.Color(
                "Ocena:N",
                scale=alt.Scale(
                    domain=["niskie", "średnie", "wysokie"],
                    range=["#2ca25f", "#f0ad4e", "#d9534f"],
                ),
            ),
            tooltip=[
                "Kod:N",
                "Ryzyko:N",
                "Prawdopodobieństwo:Q",
                "Wpływ:Q",
                "Poziom ryzyka:Q",
                "Ocena:N",
                "Działanie menedżerskie:N",
            ],
        )
    )
    labels = (
        alt.Chart(readable)
        .mark_text(fontSize=13, fontWeight="bold", color="#ffffff")
        .encode(
            x="Prawdopodobieństwo:Q",
            y="Wpływ:Q",
            text="Kod:N",
        )
    )
    return (base + labels).properties(height=420)


def scenario_bar_chart(df: pd.DataFrame, value_column: str, title: str, color: str):
    chart_df = df[["scenario_name", value_column]].copy()
    chart_df = chart_df.rename(columns={"scenario_name": "scenario", value_column: "value"})

    bars = (
        alt.Chart(chart_df)
        .mark_bar(size=56, color=color)
        .encode(
            x=alt.X(
                "scenario:N",
                sort=["pesymistyczny", "bazowy", "optymistyczny"],
                axis=alt.Axis(labelAngle=0, title=None, labelLimit=140),
            ),
            y=alt.Y("value:Q", title=title),
            tooltip=[
                alt.Tooltip("scenario:N", title="Scenariusz"),
                alt.Tooltip("value:Q", title=title, format=",.2f"),
            ],
        )
    )
    zero_line = alt.Chart(pd.DataFrame({"zero": [0]})).mark_rule(color="#8b93a7").encode(y="zero:Q")
    labels = (
        alt.Chart(chart_df)
        .mark_text(dy=-8, color="#f5f7fa", fontSize=12, fontWeight="bold")
        .encode(
            x=alt.X("scenario:N", sort=["pesymistyczny", "bazowy", "optymistyczny"]),
            y=alt.Y("value:Q"),
            text=alt.Text("value:Q", format=",.1f"),
        )
    )
    return (bars + zero_line + labels).properties(height=320)


st.set_page_config(page_title="Kalkulator ROI wdrożenia AI", layout="wide")

st.title("Kalkulator opłacalności wdrożenia AI w obsłudze klienta")
st.write(
    "Aplikacja wspiera decyzję menedżerską: wdrażać AI, zrobić pilotaż, czy odrzucić projekt. "
    "Model nie ocenia dokładności algorytmu ML, lecz ekonomiczny sens wdrożenia."
)

with st.sidebar:
    st.header("Założenia scenariusza bazowego")
    monthly_inquiries = st.number_input("Liczba zapytań miesięcznie", min_value=1, value=5000, step=100)
    avg_minutes = st.number_input("Średni czas obsługi zapytania [min]", min_value=0.1, value=6.0, step=0.5)
    employee_hourly_cost = st.number_input("Koszt godziny pracy [PLN]", min_value=1.0, value=45.0, step=1.0)
    automation_rate = st.slider("Odsetek zapytań przejmowanych przez AI", 0.0, 0.95, 0.45, 0.01)
    resolution_quality = st.slider("Jakość automatycznego rozwiązania", 0.0, 1.0, 0.90, 0.01)

    st.divider()
    initial_cost = st.number_input("Koszt wdrożenia jednorazowy [PLN]", min_value=0.0, value=35000.0, step=1000.0)
    subscription = st.number_input("Miesięczna licencja/subskrypcja [PLN]", min_value=0.0, value=2500.0, step=100.0)
    monitoring = st.number_input("Miesięczny koszt monitoringu i utrzymania [PLN]", min_value=0.0, value=1200.0, step=100.0)
    delay_months = st.number_input("Opóźnienie projektu [mies.]", min_value=0, max_value=12, value=1, step=1)
    delay_cost = st.number_input("Koszt miesiąca opóźnienia [PLN]", min_value=0.0, value=800.0, step=100.0)

    st.divider()
    ai_error_rate_pct = st.slider("Odsetek błędnych odpowiedzi AI [%]", 0.0, 25.0, 1.5, 0.1)
    cost_per_error = st.number_input("Koszt jednego błędu [PLN]", min_value=0.0, value=80.0, step=5.0)
    conversion_rate_pct = st.slider("Dodatkowa konwersja dzięki szybszej obsłudze [%]", 0.0, 2.0, 0.2, 0.05)
    margin = st.number_input("Marża na dodatkowej konwersji [PLN]", min_value=0.0, value=120.0, step=10.0)

inputs = ROIInputs(
    scenario_name="bazowy",
    monthly_inquiries=int(monthly_inquiries),
    avg_minutes_per_inquiry=float(avg_minutes),
    employee_hourly_cost=float(employee_hourly_cost),
    automation_rate=float(automation_rate),
    resolution_quality=float(resolution_quality),
    initial_implementation_cost=float(initial_cost),
    monthly_ai_subscription=float(subscription),
    monthly_monitoring_cost=float(monitoring),
    ai_error_rate=float(ai_error_rate_pct) / 100,
    cost_per_error=float(cost_per_error),
    additional_conversion_rate=float(conversion_rate_pct) / 100,
    avg_margin_per_extra_conversion=float(margin),
    implementation_delay_months=int(delay_months),
    monthly_delay_cost=float(delay_cost),
)

result = calculate_roi(inputs)
break_even = break_even_automation_rate(inputs)

col0, col1, col2, col3, col4, col5 = st.columns(6)
col0.metric("Status decyzji", decision_status(str(result["recommendation"])))
col1.metric("ROI w 1. roku", "brak" if result["roi_percent"] is None else f"{result['roi_percent']:.2f}%")
col2.metric("Miesięczny wynik netto", f"{result['monthly_net_benefit']:,.0f} PLN".replace(",", " "))
col3.metric("Okres zwrotu", "brak" if result["payback_months"] is None else f"{result['payback_months']:.1f} mies.")
col4.metric("Aktywne miesiące w 1. roku", f"{result['active_months_first_year']}")
col5.metric(
    "Próg automatyzacji",
    "brak" if break_even["break_even_automation_percent"] is None else f"{break_even['break_even_automation_percent']:.1f}%",
)

st.markdown("#### Interpretacja wyniku")
interpretation = interpretation_text(result, break_even)
st.write(interpretation)

st.subheader("Rekomendacja dla zarządu")
show_recommendation(str(result["recommendation"]))

st.subheader("Szczegóły obliczeń")
details_df = details_dataframe(result)
st.dataframe(details_df, width="stretch", hide_index=True)

st.subheader("Porównanie scenariuszy")
st.caption(
    "Wariant bazowy pochodzi z założeń wpisanych w panelu bocznym. "
    "Wariant pesymistyczny i optymistyczny są wyliczane automatycznie z tego samego punktu odniesienia."
)
scenario_summary = scenario_summary_dataframe(scenario_variants_from_base(inputs))
readable_scenarios = readable_scenario_dataframe(scenario_summary)
st.dataframe(readable_scenarios, width="stretch", hide_index=True)
chart_left, chart_right = st.columns(2)
with chart_left:
    st.altair_chart(
        scenario_bar_chart(scenario_summary, "roi_percent", "ROI według scenariusza [%]", "#2f80ed"),
        width="stretch",
    )
with chart_right:
    st.altair_chart(
        scenario_bar_chart(scenario_summary, "monthly_net_benefit", "Miesięczny wynik netto [PLN]", "#27ae60"),
        width="stretch",
    )

st.subheader("Analiza wrażliwości")
tab_auto, tab_error, tab_cost, tab_delay = st.tabs(["Automatyzacja", "Błędy AI", "Koszt wdrożenia", "Opóźnienie"])

with tab_auto:
    auto_values = [round(v, 2) for v in np.linspace(0.10, 0.95, 18)]
    auto_df = sensitivity_analysis(inputs, "automation_rate", auto_values)
    st.line_chart(auto_df.set_index("value")["roi_percent"])
    st.dataframe(readable_sensitivity_dataframe(auto_df, "Poziom automatyzacji"), width="stretch", hide_index=True)

with tab_error:
    error_values = [round(v, 3) for v in np.linspace(0.0, 0.12, 13)]
    error_df = sensitivity_analysis(inputs, "ai_error_rate", error_values)
    st.line_chart(error_df.set_index("value")["roi_percent"])
    st.dataframe(readable_sensitivity_dataframe(error_df, "Odsetek błędów AI"), width="stretch", hide_index=True)

with tab_cost:
    cost_values = [round(v, 0) for v in np.linspace(max(initial_cost * 0.5, 0), initial_cost * 1.8, 14)]
    cost_df = sensitivity_analysis(inputs, "initial_implementation_cost", cost_values)
    st.line_chart(cost_df.set_index("value")["roi_percent"])
    st.dataframe(readable_sensitivity_dataframe(cost_df, "Koszt wdrożenia"), width="stretch", hide_index=True)

with tab_delay:
    delay_values = list(range(0, 7))
    delay_df = sensitivity_analysis(inputs, "implementation_delay_months", delay_values)
    st.line_chart(delay_df.set_index("value")["roi_percent"])
    st.dataframe(readable_sensitivity_dataframe(delay_df, "Opóźnienie projektu"), width="stretch", hide_index=True)

st.subheader("Macierz ryzyka")
risk_df = risk_matrix(inputs)
readable_risks = readable_risk_dataframe(risk_df)
st.altair_chart(risk_chart(risk_df), width="stretch")
st.dataframe(readable_risks, width="stretch", hide_index=True)
top_risk = readable_risks.sort_values("Poziom ryzyka", ascending=False).iloc[0]
st.write(
    f"Najważniejsze ryzyko w tym scenariuszu: **{top_risk['Ryzyko']}** "
    f"(poziom {top_risk['Poziom ryzyka']}, ocena: {top_risk['Ocena']})."
)
st.subheader("Symulacja Monte Carlo")
mc_n = st.slider("Liczba symulacji", 500, 10000, 3000, 500)
mc_seed = st.number_input("Seed symulacji", value=42, step=1)
mc_df = monte_carlo_simulation(inputs, n=int(mc_n), seed=int(mc_seed))
summary = monte_carlo_summary(mc_df)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Średnie ROI", f"{summary['roi_mean']:.2f}%")
m2.metric("P(ROI > 0)", f"{summary['probability_roi_positive']:.1f}%")
m3.metric("Mediana ROI", f"{summary['roi_p50']:.2f}%")
m4.metric("Mediana zwrotu", "brak" if summary["payback_median"] is None else f"{summary['payback_median']:.1f} mies.")

st.line_chart(mc_df["roi_percent"].head(300).reset_index(drop=True))
mc_summary_df = monte_carlo_dataframe(summary)
st.dataframe(mc_summary_df, width="stretch", hide_index=True)

st.subheader("Raport")
report_bytes = build_docx_report(
    inputs=inputs,
    result=result,
    break_even=break_even,
    scenario_summary=scenario_summary,
    risk_df=risk_df,
    monte_carlo=summary,
    interpretation=interpretation,
)
st.download_button(
    "Pobierz raport DOCX",
    data=report_bytes,
    file_name="raport_roi_ai.docx",
    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
)
