import streamlit as st
import requests
import pandas as pd
import sqlite3
API = "http://localhost:8000"
st.set_page_config(page_title="Premium Survey Validator - Team 6", layout="wide")
st.title("Premium Survey AI Validator - Team 6 | PS-07")
st.caption("Stack: Only Python + SQL (SQLite) | All Data Synthetic")
menu = st.sidebar.radio("Navigate", ["Scenario Mapping", "Rating", "Exceptions", "History", "Approval", "Direct SQL View"])
if menu == "Scenario Mapping":
    st.header("Scenarios - From SQL Table scenarios")
    data = requests.get(f"{API}/api/scenarios").json()
    st.dataframe(pd.DataFrame(data["scenarios"]), use_container_width=True)
if menu == "Rating":
    st.header("Rating - Simulated Engine")
    st.warning("SIMULATED Engine - Real Kadhu")
    data = requests.get(f"{API}/api/scenarios").json()
    for sc in data["scenarios"]:
        c1, c2, c3 = st.columns(3)
        c1.write(f"{sc['scenario_id']} - {sc['vehicle']}")
        c2.write(f"Base: ${sc['base_premium']} | Tier: {sc['tier']}")
        if sc["final_premium"]:
            c3.success(f"Final: ${sc['final_premium']}")
            st.code(sc["calculation_trace"])
        else:
            c3.error("Cannot Calculate - Missing Input")
if menu == "Exceptions":
    st.header("Exceptions - Table exceptions")
    data = requests.get(f"{API}/api/scenarios").json()
    for ex in data["exceptions"]:
        if ex["severity"] == "HIGH":
            st.error(f"{ex['exception_id']} | {ex['scenario_id']} | {ex['type']} - {ex['message']}")
        else:
            st.warning(f"{ex['exception_id']} | {ex['scenario_id']} | {ex['type']} - {ex['message']}")
if menu == "History":
    st.header("History - SQL JOIN")
    hist = requests.get(f"{API}/api/history").json()
    st.dataframe(pd.DataFrame(hist), use_container_width=True)
if menu == "Approval":
    st.header("Approval Gate - Table approvals")
    reviewer = st.text_input("Reviewer Name", "M Arun - Manager")
    comment = st.text_area("Comment", "Verified exceptions. Template ready.")
    if st.button("APPROVE", type="primary"):
        res = requests.post(f"{API}/api/approval", json={"reviewer": reviewer, "comment": comment, "approve": True}).json()
        st.success(f"Approved by {res['reviewer']}")
        st.balloons()
    st.write("Current:", requests.get(f"{API}/api/approval").json())
if menu == "Direct SQL View":
    st.header("Direct SQL Query")
    query = st.text_area("SQL Query", "SELECT scenario_id, vehicle, tier, base_premium, final_premium FROM scenarios;")
    if st.button("Run SQL"):
        conn = sqlite3.connect("survey.db")
        df = pd.read_sql_query(query, conn)
        st.dataframe(df, use_container_width=True)
        conn.close()
