CREATE TABLE IF NOT EXISTS surveys(
id INTEGER PRIMARY KEY AUTOINCREMENT,
state TEXT,
lob TEXT,
packet_name TEXT
);

CREATE TABLE IF NOT EXISTS scenarios(
id INTEGER PRIMARY KEY AUTOINCREMENT,
survey_id INTEGER,
code TEXT UNIQUE,
title TEXT,
driver_age TEXT,
marital TEXT,
vehicle TEXT,
limits TEXT,
discounts TEXT,
tier TEXT,
base_premium REAL,
page INTEGER,
source_text TEXT,
confidence REAL,
final_premium REAL,
trace TEXT
);

CREATE TABLE IF NOT EXISTS exceptions(
id TEXT PRIMARY KEY,
scenario_code TEXT,
type TEXT,
kind TEXT,
severity TEXT,
message TEXT,
status TEXT DEFAULT 'Open',
resolution TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS historical(
id INTEGER PRIMARY KEY AUTOINCREMENT,
scenario_code TEXT,
year INTEGER,
premium REAL,
note TEXT,
version TEXT
);

CREATE TABLE IF NOT EXISTS approvals(
id INTEGER PRIMARY KEY AUTOINCREMENT,
reviewer TEXT,
comment TEXT,
status TEXT,
template_version TEXT,
calc_version TEXT,
created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit(
id INTEGER PRIMARY KEY AUTOINCREMENT,
action TEXT,
user_name TEXT,
details TEXT,
created_at TEXT
);
