import sqlite3, os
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
    conn.commit()
    conn.close()
if __name__ == "__main__":
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()
    print("Database Ready: survey.db created")
