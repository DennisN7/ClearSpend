"""Data cleaning, spending summaries and anomaly checks (no web code here)."""
import pandas as pd

REQUIRED = ["date", "supplier", "department", "invoice_number", "amount_kes", "approval_reference"]
APPROVAL_LIMIT = 500_000


def clean(raw):
    """Return (usable rows, number of rows rejected)."""
    df = raw.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("Your file is missing these columns: " + ", ".join(missing))
    for col in ["supplier", "department", "invoice_number", "approval_reference"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce", format="mixed", dayfirst=False)
    df["amount_kes"] = pd.to_numeric(df["amount_kes"].astype(str).str.replace(",", ""), errors="coerce")
    ok = df.date.notna() & (df.amount_kes > 0) & (df.supplier != "")
    if not ok.any():
        raise ValueError("No usable rows. Check the date (YYYY-MM-DD), supplier and amount columns.")
    out = df[ok].reset_index(drop=True)
    out.loc[out.department == "", "department"] = "Not recorded"
    if "category" not in out:
        out["category"] = out.department
    out["category"] = out["category"].fillna("Not recorded")
    return out, int((~ok).sum())


def total_by(df, column):
    out = df.groupby(column, as_index=False).amount_kes.sum().sort_values("amount_kes", ascending=False)
    out["share_%"] = (out.amount_kes / df.amount_kes.sum() * 100).round(1)
    return out


def monthly(df):
    return df.groupby(df.date.dt.strftime("%Y-%m")).amount_kes.sum().rename_axis("month").reset_index()


def find_anomalies(df):
    """One row per flagged transaction, listing every reason."""
    reasons = {i: [] for i in df.index}

    def flag(index, check):
        for i in index:
            reasons[i].append(check)

    d = df.sort_values("date")
    inv = d.invoice_number.str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
    supplier = d.supplier.str.lower()
    repeat = (inv != "") & pd.DataFrame({"s": supplier, "i": inv}).duplicated()
    flag(d.index[repeat], "Duplicate invoice")

    gap = d.groupby([supplier, d.amount_kes]).date.diff().dt.days
    flag(d.index[(gap <= 30) & ~repeat], "Possible duplicate")

    # Robust score: median-based, so big outliers do not hide themselves
    group = df.groupby("category").amount_kes
    median = group.transform("median")
    mad = (df.amount_kes - median).abs().groupby(df.category).transform("median")
    score = 0.6745 * (df.amount_kes - median) / mad.where(mad > 0)
    flag(df.index[(score > 3.5) & (group.transform("size") >= 10)], "Unusually large")

    flag(df.index[df.amount_kes.between(APPROVAL_LIMIT * 0.97, APPROVAL_LIMIT - 1)], "Just under approval limit")
    missing = df.approval_reference.str.lower().isin(["", "n/a", "na", "none", "-"])
    flag(df.index[missing], "Missing approval")

    hits = [i for i, r in reasons.items() if r]
    out = df.loc[hits].copy()
    out["reasons"] = pd.Series(["; ".join(reasons[i]) for i in hits], index=out.index, dtype=str)
    return out.sort_values("amount_kes", ascending=False)


# check name: (what it means, what management should do)
ADVICE = {
    "Duplicate invoice": ("The same supplier invoice number appears again.",
                          "Confirm whether it was paid twice, recover any overpayment and block repeat invoice numbers at entry."),
    "Possible duplicate": ("Same supplier and amount within 30 days.",
                           "Match each to its delivery note before treating it as a separate purchase."),
    "Unusually large": ("Far above the normal amount for its category.",
                        "Check the quotation, contract and proof of delivery."),
    "Just under approval limit": (f"Within 3% below KES {APPROVAL_LIMIT:,}.",
                                  "Review for purchases split to avoid higher approval."),
    "Missing approval": ("No approval reference recorded.",
                         "Trace the authorisation and stop payments that have no reference."),
}


def summarise(df, flags):
    suppliers = total_by(df, "supplier")
    departments = total_by(df, "department")
    checks = []
    for name, (meaning, action) in ADVICE.items():
        hit = flags[flags.reasons.str.split("; ").apply(lambda r: name in r).astype(bool)]
        if len(hit):
            checks.append((name, len(hit), hit.amount_kes.sum(), meaning, action))
    return {
        "total": df.amount_kes.sum(), "count": len(df),
        "flagged_count": len(flags), "flagged_value": flags.amount_kes.sum(),
        "top5_share": suppliers["share_%"].head(5).sum(),
        "suppliers": suppliers, "departments": departments, "monthly": monthly(df), "checks": checks,
    }
