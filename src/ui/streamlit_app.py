from __future__ import annotations

import json
from pathlib import Path

import streamlit as st

from src.benchmark.manual_validation import (
    DEFAULT_SHEET_NAME,
    DEFAULT_XLSX_PATH,
    run_manual_validation_benchmark,
)
from src.domains.workflow import run as run_workflow
from src.ui.dashboard import (
    collect_all_records,
    final_output_explanation,
    numeric_field_metrics,
    string_field_metrics,
    workflow_summary_metrics,
)


st.set_page_config(page_title="Product Extractor MVP", layout="wide")
st.title("Produktdaten-Validation Dashboard")
st.caption("Vier-Domänen-Übersicht mit DTO-Vergleich, Metriken und finaler Auflösung")

mode = st.radio("View", ["Workflow", "Benchmark"], horizontal=True)
treat_zero_as_null = st.toggle("Treat 0 values as null placeholders", value=True)

if mode == "Workflow":
    url = st.text_input("Produkt-URL")

    if st.button("Extrahieren") and url:
        with st.spinner("Extrahiere Produktdaten..."):
            workflow = run_workflow(url)

        summary = workflow_summary_metrics(workflow, treat_zero_as_null=treat_zero_as_null)
        metric_columns = st.columns(5)
        metric_columns[0].metric("Sources Discovered", summary["discovered_source_count"])
        metric_columns[1].metric("Sources Re-extracted", summary["reextracted_source_count"])
        metric_columns[2].metric("Manual Derived Records", summary["derived_dto_count"])
        metric_columns[3].metric("Stable String Fields", f"{summary['stable_string_fields']} / {len(['seo_titel','seo_beschreibung','lieferant','warengruppe','mengeneinheit','masse_lbs_mm'])}")
        variance = summary["avg_numeric_variance"]
        metric_columns[4].metric("Avg Numeric Variance", f"{variance:.6f}" if variance is not None else "N/A")

        st.subheader("Initial vs Final DTO")
        compare_columns = st.columns(2)
        with compare_columns[0]:
            st.markdown("**Initial Output**")
            st.json(workflow.crawl_parse_output.model_dump())
        with compare_columns[1]:
            st.markdown("**Final Output**")
            st.json(workflow.final_validation_output.final_output.model_dump())

        st.info(
            "Final Output is the DTO after Final Validation has compared the initial crawl/parse DTO with all "
            "derived or re-extracted DTOs and resolved the best supported value for each field."
        )

        st.subheader("Why This Is The Final Output")
        st.dataframe(final_output_explanation(workflow), use_container_width=True)

        st.subheader("All DTOs")
        all_records = collect_all_records(workflow)
        display_rows = [{key: value for key, value in row.items() if key != "dto"} for row in all_records]
        st.dataframe(display_rows, use_container_width=True)

        st.subheader("Numeric Field Metrics")
        st.dataframe(numeric_field_metrics(workflow, treat_zero_as_null=treat_zero_as_null), use_container_width=True)

        st.subheader("String Field Metrics")
        st.dataframe(string_field_metrics(workflow), use_container_width=True)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Manual Validation Findings")
            st.write(workflow.manual_validation_output.findings)
        with col2:
            st.subheader("Final Validation Notes")
            st.write(workflow.final_validation_output.final_notes)

        st.subheader("Workflow JSON")
        st.code(json.dumps(workflow.model_dump(mode="json"), indent=2, ensure_ascii=False), language="json")

else:
    workbook_path = st.text_input("Benchmark workbook path", value=str(DEFAULT_XLSX_PATH))
    sheet_name = st.text_input("Sheet name", value=DEFAULT_SHEET_NAME)

    if st.button("Run Benchmark"):
        with st.spinner("Running benchmark..."):
            benchmark = run_manual_validation_benchmark(Path(workbook_path), sheet_name)

        metric_columns = st.columns(4)
        metric_columns[0].metric("Cases", benchmark["case_count"])
        metric_columns[1].metric("Average Score", benchmark["average_score"])
        metric_columns[2].metric("Min Score", benchmark["min_score"])
        metric_columns[3].metric("Max Score", benchmark["max_score"])

        st.subheader("Per-Case Overview")
        overview_rows = [
            {
                "id": row["id"],
                "best_origin": row["best_origin"],
                "best_score": row["best_score"],
                "derived_record_count": row["derived_record_count"],
            }
            for row in benchmark["results"]
        ]
        st.dataframe(overview_rows, use_container_width=True)

        selected_id = st.selectbox("Inspect case", [row["id"] for row in benchmark["results"]])
        selected = next(row for row in benchmark["results"] if row["id"] == selected_id)

        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**Actual**")
            st.json(selected["actual"])
        with col2:
            st.markdown("**Noisy Seed**")
            st.json(selected["noisy_seed"])
        with col3:
            st.markdown("**Best Output**")
            st.json(selected["best_record"])

        st.subheader("Case Details")
        st.write(f"Best origin: `{selected['best_origin']}`")
        st.write(f"Best score: `{selected['best_score']}`")
        st.write("Manual findings:")
        st.write(selected["findings"])
