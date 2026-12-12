import pandas as pd
from sqlalchemy import create_engine, MetaData, Table, or_, select, func
from sqlalchemy.dialects.postgresql import insert
from datetime import datetime
import os

# ----------------------------
# CONFIGURATION
# ----------------------------
# EXCEL_FILE = r"C:\path\to\your_file.xlsx"  # Path to Excel file
#EXCEL_FILE = r"C:\Users\Dell\Documents\TID_MAP\TPM.xlsx"
EXCEL_FILE = r"C:\Users\Dell\OneDrive - AtomOne Technologies\Documents\TID_MAP\TPM.xlsx"
TABLE_NAME = "tid_map"                      # PostgreSQL table name

# PostgreSQL connection details
DB_USER = "postgres"
DB_PASSWORD = "atomone"
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "Atomone"

# ----------------------------
# CONNECT TO POSTGRESQL
# ----------------------------
engine = create_engine(
    f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# ----------------------------
# LOAD EXCEL DATA
# ----------------------------
if not os.path.exists(EXCEL_FILE):
    print(f"[{datetime.now()}] ERROR: Excel file not found at {EXCEL_FILE}")
    exit()

df_excel = pd.read_excel(EXCEL_FILE, dtype={"EPC": "string", "PART_NUMBER": "string"})

# Ensure column names match database fields
required_columns = ["CUSTOMER", "MODEL", "PART_NAME", "TOOL_NAME", "EPC", "PART_NUMBER", "TPM"]
df_excel = df_excel[required_columns]

# Validate EPC values before writing to PostgreSQL
df_excel["EPC"] = df_excel["EPC"].astype("string").str.strip().str.lower()

if (df_excel["EPC"].isna() | df_excel["EPC"].eq("")).any():
    raise SystemExit("ERROR: Blank EPC found in Excel.")

duplicates = df_excel[df_excel["EPC"].duplicated(keep=False)]
if not duplicates.empty:
    print("ERROR: Duplicate EPCs in Excel:")
    print(duplicates.to_string(index=False))
    raise SystemExit("No database changes made.")

records = df_excel.astype(object).where(pd.notna(df_excel), None).to_dict("records")

# Insert new EPCs and update changed records in one transaction
with engine.begin() as conn:
    table = Table(TABLE_NAME, MetaData(), autoload_with=conn)
    # Stop if legacy EPCs are not normalized, rather than creating case duplicates.
    epc = table.c["EPC"]
    invalid = conn.execute(select(epc).where(
        epc != func.lower(func.btrim(epc))
    ).limit(10)).scalars().all()
    if invalid:
        raise SystemExit(f"ERROR: Existing database EPCs need normalization: {invalid}. No changes made.")
    stmt = insert(table)
    update_columns = [c for c in required_columns if c != "EPC"]
    stmt = stmt.on_conflict_do_update(
        index_elements=[table.c["EPC"]],
        set_={c: stmt.excluded[c] for c in update_columns},
        where=or_(*(table.c[c].is_distinct_from(stmt.excluded[c])
                    for c in update_columns))
    )
    affected = 0
    for start in range(0, len(records), 500):
        result = conn.execute(stmt, records[start:start + 500])
        affected += result.rowcount

print(f"[{datetime.now()}] Excel records: {len(records)}")
print(f"Inserted or updated: {affected}")
print(f"Unchanged: {len(records) - affected}")
