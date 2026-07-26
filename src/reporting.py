"""Generowanie krótkiego raportu DOCX z wynikami kalkulatora ROI."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Mapping

import matplotlib
import pandas as pd
from docx import Document
from docx.shared import Inches

from src.roi import ROIInputs

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


SCENARIO_LABELS = {
    "scenario_name": "Scenariusz",
    "roi_percent": "ROI w 1. roku [%]",
    "monthly_net_benefit": "Miesięczny wynik netto [PLN]",
    "payback_months": "Okres zwrotu [mies.]",
    "break_even_automation_percent": "Próg automatyzacji [%]",
    "recommendation": "Rekomendacja",
}

RISK_LABELS = {
    "risk_code": "Kod",
    "risk_name": "Ryzyko",
    "probability": "Prawdopodobieństwo",
    "impact": "Wpływ",
    "risk_score": "Poziom ryzyka",
    "risk_level": "Ocena",
    "management_hint": "Działanie menedżerskie",
}

MC_LABELS = {
    "roi_mean": "Średnie ROI [%]",
    "roi_p10": "Percentyl 10% ROI [%]",
    "roi_p50": "Mediana ROI [%]",
    "roi_p90": "Percentyl 90% ROI [%]",
    "probability_roi_positive": "Prawdopodobieństwo ROI > 0 [%]",
    "probability_recommend_implement": "Prawdopodobieństwo rekomendacji wdrożenia [%]",
    "payback_median": "Mediana okresu zwrotu [mies.]",
}

INPUT_LABELS = {
    "monthly_inquiries": "Liczba zapytań miesięcznie",
    "avg_minutes_per_inquiry": "Średni czas obsługi zapytania [min]",
    "employee_hourly_cost": "Koszt godziny pracy [PLN]",
    "automation_rate": "Odsetek zapytań przejmowanych przez AI",
    "resolution_quality": "Jakość automatycznego rozwiązania",
    "initial_implementation_cost": "Koszt wdrożenia jednorazowy [PLN]",
    "monthly_ai_subscription": "Miesięczna licencja/subskrypcja [PLN]",
    "monthly_monitoring_cost": "Miesięczny koszt monitoringu i utrzymania [PLN]",
    "ai_error_rate": "Odsetek błędnych odpowiedzi AI",
    "cost_per_error": "Koszt jednego błędu [PLN]",
    "additional_conversion_rate": "Dodatkowa konwersja",
    "avg_margin_per_extra_conversion": "Marża na dodatkowej konwersji [PLN]",
    "implementation_delay_months": "Opóźnienie projektu [mies.]",
    "monthly_delay_cost": "Koszt miesiąca opóźnienia [PLN]",
}


def _format_value(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "brak"
    if isinstance(value, float):
        return f"{value:,.2f}".replace(",", " ")
    if isinstance(value, int):
        return f"{value:,}".replace(",", " ")
    return str(value)


def _percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def _add_key_value_table(document: Document, rows: list[tuple[str, object]]) -> None:
    table = document.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Wskaźnik"
    table.rows[0].cells[1].text = "Wartość"
    for label, value in rows:
        cells = table.add_row().cells
        cells[0].text = label
        cells[1].text = _format_value(value)


def _add_dataframe_table(document: Document, df: pd.DataFrame, labels: Mapping[str, str]) -> None:
    visible_columns = [column for column in labels if column in df.columns]
    table = document.add_table(rows=1, cols=len(visible_columns))
    table.style = "Table Grid"
    for cell, column in zip(table.rows[0].cells, visible_columns):
        cell.text = labels[column]

    for _, row in df[visible_columns].iterrows():
        cells = table.add_row().cells
        for cell, column in zip(cells, visible_columns):
            cell.text = _format_value(row[column])


def _chart_to_stream(fig) -> BytesIO:
    stream = BytesIO()
    fig.tight_layout()
    fig.savefig(stream, format="png", dpi=180, bbox_inches="tight")
    plt.close(fig)
    stream.seek(0)
    return stream


def _format_chart_label(value: float, suffix: str = "") -> str:
    label = f"{value:,.1f}".replace(",", " ")
    return f"{label}{suffix}"


def _add_bar_labels(axis, bars, suffix: str = "") -> None:
    heights = [bar.get_height() for bar in bars]
    if not heights:
        return

    value_range = max(heights) - min(heights)
    offset = max(value_range * 0.04, 1.0)
    for bar in bars:
        height = bar.get_height()
        x = bar.get_x() + bar.get_width() / 2
        if height >= 0:
            y = height + offset
            va = "bottom"
        else:
            y = height - offset
            va = "top"
        axis.text(
            x,
            y,
            _format_chart_label(height, suffix),
            ha="center",
            va=va,
            fontsize=9,
            fontweight="bold",
        )
    axis.margins(y=0.22)


def _scenario_chart(scenario_summary: pd.DataFrame) -> BytesIO:
    scenarios = scenario_summary["scenario_name"].tolist()
    roi = scenario_summary["roi_percent"].fillna(0).tolist()
    net = scenario_summary["monthly_net_benefit"].fillna(0).tolist()

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5))
    roi_bars = axes[0].bar(scenarios, roi, color="#2f80ed")
    axes[0].axhline(0, color="#333333", linewidth=0.8)
    axes[0].set_title("ROI w 1. roku [%]")
    axes[0].tick_params(axis="x", rotation=20)
    _add_bar_labels(axes[0], roi_bars, "%")

    net_bars = axes[1].bar(scenarios, net, color="#27ae60")
    axes[1].axhline(0, color="#333333", linewidth=0.8)
    axes[1].set_title("Miesięczny wynik netto [PLN]")
    axes[1].tick_params(axis="x", rotation=20)
    _add_bar_labels(axes[1], net_bars, " PLN")
    return _chart_to_stream(fig)


def _risk_chart(risk_df: pd.DataFrame) -> BytesIO:
    colors = {"niskie": "#2ca25f", "średnie": "#f0ad4e", "wysokie": "#d9534f"}
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for _, row in risk_df.iterrows():
        ax.scatter(
            row["probability"],
            row["impact"],
            s=230,
            color=colors.get(row["risk_level"], "#777777"),
            edgecolor="#1a1a1a",
        )
        ax.text(row["probability"] + 0.08, row["impact"] + 0.03, row["risk_code"], fontsize=11, weight="bold")

    ax.set_xlim(0.5, 5.5)
    ax.set_ylim(0.5, 5.5)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.grid(True, color="#dddddd")
    ax.set_xlabel("Prawdopodobieństwo")
    ax.set_ylabel("Wpływ")
    ax.set_title("Macierz ryzyka")
    return _chart_to_stream(fig)


def build_docx_report(
    inputs: ROIInputs,
    result: Mapping[str, object],
    break_even: Mapping[str, object],
    scenario_summary: pd.DataFrame,
    risk_df: pd.DataFrame,
    monte_carlo: Mapping[str, object],
    interpretation: str,
    created_at: datetime | None = None,
) -> bytes:
    """Zwraca raport DOCX jako bajty gotowe do pobrania w aplikacji."""

    created = created_at or datetime.now()
    document = Document()
    document.add_heading("Kalkulator opłacalności wdrożenia AI", level=0)
    document.add_paragraph(f"Data wygenerowania: {created:%Y-%m-%d %H:%M}")

    document.add_heading("Podsumowanie decyzji", level=1)
    _add_key_value_table(
        document,
        [
            ("Rekomendacja", result["recommendation"]),
            ("ROI w 1. roku [%]", result["roi_percent"]),
            ("Miesięczny wynik netto [PLN]", result["monthly_net_benefit"]),
            ("Okres zwrotu [mies.]", result["payback_months"]),
            ("Próg automatyzacji [%]", break_even["break_even_automation_percent"]),
        ],
    )
    document.add_paragraph(interpretation)

    document.add_heading("Założenia bazowe", level=1)
    input_rows = []
    input_values = inputs.to_dict()
    for key, label in INPUT_LABELS.items():
        value = input_values[key]
        if key in {"automation_rate", "resolution_quality", "ai_error_rate", "additional_conversion_rate"}:
            value = _percent(float(value))
        input_rows.append((label, value))
    _add_key_value_table(document, input_rows)

    document.add_heading("Porównanie scenariuszy", level=1)
    _add_dataframe_table(document, scenario_summary, SCENARIO_LABELS)
    document.add_picture(_scenario_chart(scenario_summary), width=Inches(6.4))

    document.add_heading("Macierz ryzyka", level=1)
    _add_dataframe_table(document, risk_df, RISK_LABELS)
    document.add_picture(_risk_chart(risk_df), width=Inches(6.2))

    document.add_heading("Symulacja Monte Carlo", level=1)
    monte_rows = [(MC_LABELS.get(key, key), value) for key, value in monte_carlo.items()]
    _add_key_value_table(document, monte_rows)

    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()
