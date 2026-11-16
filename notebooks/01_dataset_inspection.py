
from pathlib import Path
import pandas as pd

# تحديد المسارات
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "PURCHASE ORDER DATA EXTRACT 2012-2015_0.csv"

print("=" * 70)
print("AI PROCUREMENT ASSISTANT - DATASET INSPECTION")
print("=" * 70)

# التحقق من وجود الملف
if not DATA_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {DATA_FILE}")

print("\n[1] Dataset file found successfully.")

# قراءة البيانات
df = pd.read_csv(DATA_FILE, low_memory=False)

# 1. حجم البيانات
print("\n[2] DATASET DIMENSIONS")
print(f"Number of rows: {df.shape[0]:,}")
print(f"Number of columns: {df.shape[1]:,}")

# 2. أسماء الأعمدة
print("\n[3] COLUMN NAMES")
for column in df.columns:
    print(f"- {column}")

# 3. أنواع البيانات
print("\n[4] DATA TYPES")
print(df.dtypes.to_string())

# 4. القيم المفقودة
print("\n[5] MISSING VALUES")
missing = df.isnull().sum()
print(missing[missing > 0].to_string())

# 5. الصفوف المكررة
print("\n[6] DUPLICATE ROWS")
print(f"Duplicate rows: {df.duplicated().sum():,}")

# 6. عينة من البيانات
print("\n[7] FIRST 5 ROWS")
print(df.head().to_string())

# 7. الإحصائيات الوصفية
print("\n[8] NUMERICAL SUMMARY")
print(df.describe(include="all").transpose().to_string())

print("\n" + "=" * 70)
print("INITIAL DATASET INSPECTION COMPLETED")
print("=" * 70)

# ==========================================================
# SECOND ANALYSIS: PURCHASE ORDER STRUCTURE
# ==========================================================

print("\n" + "=" * 70)
print("PURCHASE ORDER STRUCTURE ANALYSIS")
print("=" * 70)

# 1. Fiscal years
print("\n[1] FISCAL YEARS")
print(df["Fiscal Year"].value_counts(dropna=False).to_string())

# 2. Purchase Order statistics
print("\n[2] PURCHASE ORDER STATISTICS")

total_records = len(df)
unique_orders = df["Purchase Order Number"].nunique()
repeated_order_rows = df["Purchase Order Number"].duplicated().sum()

print(f"Total records: {total_records:,}")
print(f"Unique purchase orders: {unique_orders:,}")
print(f"Records with repeated PO numbers: {repeated_order_rows:,}")

# 3. Number of records per purchase order
print("\n[3] RECORDS PER PURCHASE ORDER")

order_counts = df.groupby(
    "Purchase Order Number"
).size()

print(f"Orders with one record: {(order_counts == 1).sum():,}")
print(f"Orders with multiple records: {(order_counts > 1).sum():,}")
print(f"Maximum records per order: {order_counts.max()}")

print("\nMost repeated purchase orders:")
print(order_counts.sort_values(ascending=False).head(10).to_string())

# 4. Check whether one PO has multiple suppliers
print("\n[4] SUPPLIER CONSISTENCY PER PURCHASE ORDER")

supplier_counts = df.groupby(
    "Purchase Order Number"
)["Supplier Name"].nunique()

print(
    "Orders linked to multiple suppliers:",
    (supplier_counts > 1).sum()
)

# 5. Check whether one PO has multiple departments
print("\n[5] DEPARTMENT CONSISTENCY PER PURCHASE ORDER")

department_counts = df.groupby(
    "Purchase Order Number"
)["Department Name"].nunique()

print(
    "Orders linked to multiple departments:",
    (department_counts > 1).sum()
)

# 6. Date ranges
print("\n[6] DATE RANGES")

for column in ["Creation Date", "Purchase Date"]:
    dates = pd.to_datetime(
        df[column],
        format="%m/%d/%Y",
        errors="coerce"
    )

    print(f"\n{column}")
    print(f"Earliest date: {dates.min()}")
    print(f"Latest date: {dates.max()}")
    print(f"Invalid or missing dates: {dates.isna().sum():,}")

print("\n" + "=" * 70)
print("SECOND ANALYSIS COMPLETED")
print("=" * 70)
