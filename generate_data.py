"""Create ~1,000 fictional procurement records with planted problems."""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

# category: (department, suppliers, typical KES amount)
CATEGORIES = {
    "Treatment chemicals": ("Water Production", ["Rift Chemicals Ltd", "Savanna Industrial Supplies"], 420_000),
    "Pipes and fittings": ("Distribution & Maintenance", ["Mara Pipeworks Ltd", "Highland Hardware Co", "Pwani Plumbing Supplies"], 280_000),
    "Pumps and spares": ("Water Production", ["Kilima Pumps & Motors", "Highland Hardware Co"], 350_000),
    "Water meters": ("Commercial Services", ["Jua Meter Technologies"], 240_000),
    "Sewer works": ("Sewerage Services", ["Tujenge Civil Contractors", "Safi Sanitation Services"], 380_000),
    "Vehicle fuel and repair": ("Transport", ["Barabara Fuel Depot", "Umoja Auto Garage"], 95_000),
    "IT equipment": ("ICT", ["Digitech Nakuru Ltd"], 130_000),
    "Office supplies": ("Finance & Administration", ["Karatasi Stationers", "Neema Office Mart"], 35_000),
}

dates = pd.date_range("2025-07-01", "2026-06-30", freq="B")
names = list(CATEGORIES)
rows = []
for i, category in enumerate(rng.choice(names, 985, p=[.14, .22, .11, .08, .10, .17, .06, .12])):
    department, suppliers, typical = CATEGORIES[category]
    rows.append({
        "date": rng.choice(dates),
        "supplier": str(rng.choice(suppliers)),
        "department": department,
        "category": str(category),
        "invoice_number": f"INV-{10000 + i}",
        "amount_kes": round(float(typical * rng.lognormal(0, 0.35)), -2),
        "approval_reference": f"APR-{rng.integers(100000, 999999)}",
    })
df = pd.DataFrame(rows)

picked = rng.choice(len(df), 55, replace=False)
df.loc[picked[:25], "approval_reference"] = ""           # missing approvals
df.loc[picked[25:35], "amount_kes"] *= 5                 # unusually large
df.loc[picked[35:43], "amount_kes"] = rng.integers(4850, 4999, 8) * 100  # just under 500k
copies = df.loc[picked[43:55]].copy()                    # 12 invoices entered twice
copies["date"] += pd.to_timedelta(rng.integers(1, 20, len(copies)), unit="D")
extra = df.sample(3, random_state=1)                     # same amount, new invoice number
extra = extra.assign(invoice_number=extra.invoice_number + "-A", date=extra.date + pd.Timedelta(days=5))

df = pd.concat([df, copies, extra]).sort_values("date").reset_index(drop=True)
df["date"] = df["date"].clip(upper=pd.Timestamp("2026-06-30"))
df.insert(0, "transaction_id", [f"TRX-{n:05d}" for n in range(1, len(df) + 1)])
df.to_csv("sample_procurement.csv", index=False)
print(len(df), "rows written")
