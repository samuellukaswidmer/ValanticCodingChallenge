from __future__ import annotations

import json

import streamlit as st

from src.extraction.pipeline import run_extraction


st.set_page_config(page_title="Product Extractor MVP", layout="wide")
st.title("Produktdaten-Extraktion und Validierung")
st.caption("Evidence-basiertes MVP mit feldweiser Kandidaten- und Statuslogik")

url = st.text_input("Produkt-URL")

if st.button("Extrahieren") and url:
    with st.spinner("Extrahiere Produktdaten..."):
        result = run_extraction(url)

    st.subheader("Finale Feldwerte")
    rows = []
    for field_name, field in result.fields.items():
        rows.append(
            {
                "field": field_name,
                "value": field.normalized_value,
                "status": field.status,
                "confidence": field.final_confidence,
                "reason": field.resolution_reason,
            }
        )
    st.dataframe(rows, use_container_width=True)

    st.subheader("Transfer Record")
    st.json(result.transfer_record.model_dump() if result.transfer_record else {})

    st.subheader("JSON Output")
    st.code(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False), language="json")
