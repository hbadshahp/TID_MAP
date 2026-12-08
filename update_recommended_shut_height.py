import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import os

# ----------------------------
# CONFIGURATION
# ----------------------------
# EXCEL_FILE = r"C:\path\to\your_file.xlsx"  # Path to Excel file
#EXCEL_FILE = r"C:\Users\Dell\Documents\TID_MAP\TPM.xlsx"
EXCEL_FILE = r"C:\Users\Dell\OneDrive - AtomOne Technologies\Documents\TID_MAP\recommended_shut_height.xlsx"
TABLE_NAME = "recommended_shut_height"                      # PostgreSQL table name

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

df_excel = pd.read_excel(EXCEL_FILE)

df_excel = pd.read_excel(EXCEL_FILE)

# Clean column names
df_excel.columns = df_excel.columns.str.strip().str.lower()

# Fix spelling issues
df_excel.rename(columns={
    "recommended_shut_height": "recommended_shut_height",
    "tolerence": "tolerance"
}, inplace=True)

# Ensure column names match database fields
required_columns = ["machine_no", "epc", "recommended_shut_height", "tolerance"]
df_excel = df_excel[required_columns]

# ----------------------------
# READ EXISTING DATA FROM DB
# ----------------------------
try:
    df_db = pd.read_sql(f"SELECT * FROM {TABLE_NAME}", engine)
except Exception:
    print(f"[{datetime.now()}] INFO: Table {TABLE_NAME} does not exist. Creating new table.")
    df_db = pd.DataFrame(columns=required_columns)

# ----------------------------
# FIND NEW ROWS
# ----------------------------
if not df_db.empty:
    # Remove any rows that already exist in DB
    df_new = df_excel.merge(df_db, on=required_columns, how="left", indicator=True)
    df_new = df_new[df_new["_merge"] == "left_only"].drop(columns="_merge")
else:
    df_new = df_excel.copy()

# ----------------------------
# INSERT NEW ROWS INTO DB
# ----------------------------
if not df_new.empty:
    df_new.to_sql(TABLE_NAME, engine, if_exists="append", index=False)
    print(f"[{datetime.now()}] Inserted {len(df_new)} new rows into {TABLE_NAME}.")
else:
    print(f"[{datetime.now()}] No new rows to insert.")
