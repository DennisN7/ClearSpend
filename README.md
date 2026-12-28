# Procurement Review

A Streamlit app that turns a procurement spreadsheet into a spending analysis, a list of
transactions to investigate and a PDF report for management.

## Case study
**Tana Ridge Water and Sewerage Company** is a fictional Kenyan water utility. Its records
(July 2025 to June 2026) are synthetic, with problems deliberately planted to test the checks.
Supplier names are invented.

**Business question:** where does the money go, and which payments should be checked?

## Run it
```bash
pip install -r requirements.txt
streamlit run app.py
```
`python generate_data.py` recreates the sample data.

## Columns
`date` (YYYY-MM-DD), `supplier`, `department`, `invoice_number`, `amount_kes`,
`approval_reference`; optional `category`.

## How transactions are flagged
| Check | Rule |
|---|---|
| Duplicate invoice | Same supplier and invoice number (ignoring punctuation and case) |
| Possible duplicate | Same supplier and amount within 30 days |
| Unusually large | Modified z-score above 3.5 within the category (10+ records) |
| Just under approval limit | Within 3% below KES 500,000 |
| Missing approval | Approval reference blank or "N/A" |

## Limitations
- The KES 500,000 limit is an assumption for the case study, not a legal threshold.
  Change `APPROVAL_LIMIT` in `analysis.py` to match your policy.
- Flags need document review. Regular fixed payments can appear as possible duplicates.
- Approval references are checked for presence, not authenticity.
