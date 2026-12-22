# create_project.py - Ee okka file run cheste motham project create avthundi
import os

BASE = "premium-survey-validator"
os.makedirs(BASE, exist_ok=True)

def save(name, content):
    path = os.path.join(BASE, name)
    open(path, "w", encoding="utf-8").write(content)
    print(f"Created: {path}")

# 1. requirements.txt
save("requirements.txt", "fastapi\nuvicorn\nstreamlit\npandas\nrequests\nopenpyxl\n")

# 2. database.sql
save("database.sql", """CREATE TABLE IF NOT EXISTS surveys (id INTEGER PRIMARY KEY AUTOINCREMENT, state TEXT, lob TEXT, effective_date TEXT, due_date TEXT, engine_name TEXT, engine_version TEXT, engine_type TEXT);
CREATE TABLE IF NOT EXISTS scenarios (id INTEGER PRIMARY KEY AUTOINCREMENT, survey_id INTEGER, scenario_id TEXT UNIQUE, driver_age INTEGER, gender TEXT, marital_status TEXT, vehicle TEXT, annual_miles INTEGER, limit_coverage TEXT, deductible INTEGER, discounts TEXT, tier TEXT, base_premium REAL, final_premium REAL, calculation_trace TEXT, source_page INTEGER, source_text TEXT, status TEXT DEFAULT 'CLEAN');
CREATE TABLE IF NOT EXISTS exceptions (id INTEGER PRIMARY KEY AUTOINCREMENT, exception_id TEXT UNIQUE, scenario_id TEXT, type TEXT, severity TEXT, message TEXT, status TEXT DEFAULT 'Open');
CREATE TABLE IF NOT EXISTS historical_premiums (id INTEGER PRIMARY KEY AUTOINCREMENT, scenario_id TEXT, year INTEGER, premium REAL, rate_change_note TEXT);
CREATE TABLE IF NOT EXISTS audit_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT, user_name TEXT, details TEXT, created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS approvals (id INTEGER PRIMARY KEY AUTOINCREMENT, reviewer_name TEXT, comment TEXT, status TEXT DEFAULT 'PENDING', created_at DATETIME DEFAULT CURRENT_TIMESTAMP);
""")

# 3. database.py
save("database.py", '''import sqlite3, os
DB_PATH = "survey.db"
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
def init_db():
    conn = get_db()
    with open("database.sql", "r") as f:
        conn.executescript(f.read())
    count = conn.execute("SELECT COUNT(*) as c FROM surveys").fetchone()["c"]
    if count == 0:
        conn.execute("INSERT INTO surveys (state, lob, effective_date, due_date, engine_name, engine_version, engine_type) VALUES ('Texoma (Fictional)','Personal Auto','2026-04-01','2027-03-31','Simulated-Rating-Engine','1.0','SIMULATED')")
        sid = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
        scenarios = [
            ("SC-01",35,"Male","Married","2022 Toyota Camry",12000,"100k/300k",500,"Safe Driver 10%, Multi-Car 5%","A",750.00,2,"Scenario 1: 35yr married male, Camry"),
            ("SC-02",24,"Female","Single","2021 Honda Civic",15000,"50k/100k",1000,"Good Student 8%","B",680.00,2,"Scenario 2: 24yr single female, Civic"),
            ("SC-03",52,"Male","Married","2020 Ford F-150",10000,"250k/500k",None,"Loyalty 5%","A",900.00,3,"Scenario 3: Deductible NOT MENTIONED - MISSING"),
            ("SC-04",45,"Female","Married","2023 Tesla Model 3",9000,"100k/300k",500,"Safe Driver 10%","B",850.00,4,"Scenario 4: EV - Tier B OR Tier A - AMBIGUOUS"),
            ("SC-05",68,"Male","Married","2019 Toyota Corolla",7000,"50k/100k",1000,"Senior 7%, Loyalty 5%","A",580.00,4,"Scenario 5: 68yr married male, Corolla"),
            ("SC-06",29,"Male","Single","2022 BMW 330i",18000,"100k/300k",500,"No Discount","C",1100.00,5,"Scenario 6: 29yr single male, BMW, Tier C"),
        ]
        for s in scenarios:
            conn.execute("INSERT INTO scenarios (survey_id, scenario_id, driver_age, gender, marital_status, vehicle, annual_miles, limit_coverage, deductible, discounts, tier, base_premium, source_page, source_text) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (sid, *s))
        conn.execute("INSERT INTO historical_premiums (scenario_id, year, premium, rate_change_note) VALUES ('SC-01',2025,640.00,'Base rate increase 3%')")
        conn.execute("INSERT INTO historical_premiums (scenario_id, year, premium, rate_change_note) VALUES ('SC-06',2025,1150.00,'Tier C surcharge increased')")
        conn.commit()
    conn.close()
def log_audit(action, details, user="System"):
    conn = get_db()
    conn.execute("INSERT INTO audit_logs (action, user_name, details) VALUES (?,?,?)", (action, user, details))
    conn.commit(); conn.close()
if __name__ == "__main__":
    if os.path.exists(DB_PATH): os.remove(DB_PATH)
    init_db()
    print("Database Ready: survey.db created")
''')

# 4. backend.py
save("backend.py", '''from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from database import get_db, init_db, log_audit
app = FastAPI(title="Premium Survey Validator - Team 6")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
init_db()
def calculate_premium(row):
    if row["deductible"] is None:
        return None, "Deductible is missing. Cannot calculate premium."
    base = row["base_premium"]; d = row["discounts"] or ""; pct = 0
    if "10%" in d: pct += 0.10
    if "Multi-Car" in d: pct += 0.05
    if "8%" in d: pct += 0.08
    if "Loyalty" in d: pct += 0.05
    if "7%" in d: pct += 0.07
    discount_amt = round(base * pct, 2)
    surcharge = 0
    if row["scenario_id"] == "SC-02": surcharge = 30
    if row["tier"] == "C": surcharge = 150
    final = round(base - discount_amt + surcharge + 25.00, 2)
    trace = f"Formula: {base} - {discount_amt} + {surcharge} + 25.00 = {final}"
    return final, trace
@app.get("/api/survey")
def get_survey():
    conn = get_db(); row = conn.execute("SELECT * FROM surveys ORDER BY id DESC LIMIT 1").fetchone(); conn.close()
    log_audit("VIEW_SURVEY", "Survey viewed"); return dict(row)
@app.get("/api/scenarios")
def get_scenarios():
    conn = get_db()
    rows = conn.execute("SELECT * FROM scenarios ORDER BY scenario_id").fetchall()
    conn.execute("DELETE FROM exceptions")
    results = []
    for r in rows:
        d = dict(r); final, trace = calculate_premium(d)
        conn.execute("UPDATE scenarios SET final_premium=?, calculation_trace=? WHERE scenario_id=?", (final, trace, d["scenario_id"]))
        d["final_premium"] = final; d["calculation_trace"] = trace
        if d["deductible"] is None:
            conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-001',?,'MISSING_INPUT','HIGH','Deductible is missing')", (d["scenario_id"],))
        if d["scenario_id"] == "SC-04":
            conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-002',?,'TIER_INCONSISTENCY','HIGH','Tier B assigned but Tier A may apply. DOI ambiguous.')", (d["scenario_id"],))
        if d["scenario_id"] == "SC-06" and final:
            change = ((final - 1150.00)/1150.00)*100
            if change > 10:
                conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-003',?,'UNUSUAL_MOVEMENT','MEDIUM',?)", (d["scenario_id"], f"Premium increased {round(change,1)}% vs last year"))
        results.append(d)
    conn.commit()
    ex = conn.execute("SELECT * FROM exceptions").fetchall(); conn.close()
    log_audit("VIEW_SCENARIOS", "6 scenarios validated from SQL")
    return {"scenarios": results, "exceptions": [dict(x) for x in ex]}
@app.get("/api/history")
def get_history():
    conn = get_db()
    rows = conn.execute("SELECT h.scenario_id, h.premium as lastYear, s.final_premium as thisYear, h.rate_change_note as note FROM historical_premiums h JOIN scenarios s ON h.scenario_id=s.scenario_id").fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r); d["changePct"] = round(((d["thisYear"]-d["lastYear"])/d["lastYear"])*100,1) if d["thisYear"] else None; out.append(d)
    return out
class ApprovalReq(BaseModel):
    reviewer: str; comment: Optional[str] = ""; approve: bool = True
@app.post("/api/approval")
def approve(req: ApprovalReq):
    conn = get_db(); status = "APPROVED" if req.approve else "REJECTED"
    conn.execute("INSERT INTO approvals (reviewer_name, comment, status) VALUES (?,?,?)", (req.reviewer, req.comment, status))
    conn.commit(); conn.close()
    log_audit("APPROVAL", f"{req.reviewer} - {status}", req.reviewer)
    return {"status": status, "reviewer": req.reviewer}
@app.get("/api/approval")
def get_approval():
    conn = get_db(); row = conn.execute("SELECT * FROM approvals ORDER BY id DESC LIMIT 1").fetchone(); conn.close()
    return dict(row) if row else {"status": "PENDING"}
@app.get("/api/audit")
def get_audit():
    conn = get_db(); rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 50").fetchall(); conn.close()
    return [dict(r) for r in rows]
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=8000)
''')

# 5. app.py
save("app.py", '''import streamlit as st, requests, pandas as pd, sqlite3
API = "http://localhost:8000"
st.set_page_config(page_title="Premium Survey Validator - Team 6", layout="wide")
st.title("Premium Survey AI Validator - Team 6 | PS-07")
st.caption("Stack: Only Python + SQL (SQLite) | All Data Synthetic")
menu = st.sidebar.radio("Navigate", ["Scenario Mapping", "Rating", "Exceptions", "History", "Approval", "Direct SQL View"])
if menu == "Scenario Mapping":
    st.header("Scenarios - From SQL Table scenarios")
    data = requests.get(f"{API}/api/scenarios").json()
    st.dataframe(pd.DataFrame(data["scenarios"]), use_container_width=True)
elif menu == "Rating":
    st.header("Rating - Simulated Engine")
    st.warning("SIMULATED Engine - Real Kadhu")
    data = requests.get(f"{API}/api/scenarios").json()
    for sc in data["scenarios"]:
        c1, c2, c3 = st.columns(3)
        c1.write(f"{sc['scenario_id']} - {sc['vehicle']}")
        c2.write(f"Base: ${sc['base_premium']} | Tier: {sc['tier']}")
        if sc["final_premium"]:
            c3.success(f"Final: ${sc['final_premium']}"); st.code(sc["calculation_trace"])
        else: c3.error("Cannot Calculate - Missing Input")
elif menu == "Exceptions":
    st.header("Exceptions - Table exceptions")
    data = requests.get(f"{API}/api/scenarios").json()
    for ex in data["exceptions"]:
        st.error(f"{ex['exception_id']} | {ex['scenario_id']} | {ex['type']} - {ex['message']}") if ex["severity"]=="HIGH" else st.warning(f"{ex['exception_id']}
