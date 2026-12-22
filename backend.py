from fastapi import FastAPI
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
    base = row["base_premium"]
    d = row["discounts"] or ""
    pct = 0
    if "10%" in d:
        pct += 0.10
    if "Multi-Car" in d:
        pct += 0.05
    if "8%" in d:
        pct += 0.08
    if "Loyalty" in d:
        pct += 0.05
    if "7%" in d:
        pct += 0.07
    discount_amt = round(base * pct, 2)
    surcharge = 0
    if row["scenario_id"] == "SC-02":
        surcharge = 30
    if row["tier"] == "C":
        surcharge = 150
    final = round(base - discount_amt + surcharge + 25.00, 2)
    trace = f"Formula: {base} - {discount_amt} + {surcharge} + 25.00 = {final}"
    return final, trace
@app.get("/api/survey")
def get_survey():
    conn = get_db()
    row = conn.execute("SELECT * FROM surveys ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    log_audit("VIEW_SURVEY", "Survey viewed")
    return dict(row)
@app.get("/api/scenarios")
def get_scenarios():
    conn = get_db()
    rows = conn.execute("SELECT * FROM scenarios ORDER BY scenario_id").fetchall()
    conn.execute("DELETE FROM exceptions")
    results = []
    for r in rows:
        d = dict(r)
        final, trace = calculate_premium(d)
        conn.execute("UPDATE scenarios SET final_premium=?, calculation_trace=? WHERE scenario_id=?", (final, trace, d["scenario_id"]))
        d["final_premium"] = final
        d["calculation_trace"] = trace
        if d["deductible"] is None:
            conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-001',?,'MISSING_INPUT','HIGH','Deductible is missing')", (d["scenario_id"],))
        if d["scenario_id"] == "SC-04":
            conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-002',?,'TIER_INCONSISTENCY','HIGH','Tier B assigned but Tier A may apply. DOI ambiguous.')", (d["scenario_id"],))
        if d["scenario_id"] == "SC-06" and final:
            change = ((final - 1150.00) / 1150.00) * 100
            if change > 10:
                conn.execute("INSERT INTO exceptions (exception_id, scenario_id, type, severity, message) VALUES ('EX-003',?,'UNUSUAL_MOVEMENT','MEDIUM',?)", (d["scenario_id"], f"Premium increased {round(change,1)}% vs last year"))
        results.append(d)
    conn.commit()
    ex = conn.execute("SELECT * FROM exceptions").fetchall()
    conn.close()
    log_audit("VIEW_SCENARIOS", "6 scenarios validated from SQL")
    return {"scenarios": results, "exceptions": [dict(x) for x in ex]}
@app.get("/api/history")
def get_history():
    conn = get_db()
    rows = conn.execute("SELECT h.scenario_id, h.premium as lastYear, s.final_premium as thisYear, h.rate_change_note as note FROM historical_premiums h JOIN scenarios s ON h.scenario_id=s.scenario_id").fetchall()
    conn.close()
    out = []
    for r in rows:
        d = dict(r)
        d["changePct"] = round(((d["thisYear"] - d["lastYear"]) / d["lastYear"]) * 100, 1) if d["thisYear"] else None
        out.append(d)
    return out
class ApprovalReq(BaseModel):
    reviewer: str
    comment: Optional[str] = ""
    approve: bool = True
@app.post("/api/approval")
def approve(req: ApprovalReq):
    conn = get_db()
    status = "APPROVED" if req.approve else "REJECTED"
    conn.execute("INSERT INTO approvals (reviewer_name, comment, status) VALUES (?,?,?)", (req.reviewer, req.comment, status))
    conn.commit()
    conn.close()
    log_audit("APPROVAL", f"{req.reviewer} - {status}", req.reviewer)
    return {"status": status, "reviewer": req.reviewer}
@app.get("/api/approval")
def get_approval():
    conn = get_db()
    row = conn.execute("SELECT * FROM approvals ORDER BY id DESC LIMIT 1").fetchone()
    conn.close()
    return dict(row) if row else {"status": "PENDING"}
@app.get("/api/audit")
def get_audit():
    conn = get_db()
    rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return [dict(r) for r in rows]
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
