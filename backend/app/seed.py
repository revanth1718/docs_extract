from sqlalchemy import func, select

from .models import Template


def f(name, kind, description, required=False):
    return {"name": name, "type": kind, "description": description, "required": required}


TEMPLATES = [
    {
        "name": "Invoice",
        "description": "Header fields from supplier invoices.",
        "instructions": "Extract billing details from a supplier invoice. Use the grand total, not line-item subtotals.",
        "fields": [
            f("invoice_number", "string", "Invoice identifier", True),
            f("invoice_date", "date", "Date the invoice was issued", True),
            f("due_date", "date", "Payment due date"),
            f("vendor_name", "string", "Company issuing the invoice", True),
            f("currency", "string", "Currency code or symbol"),
            f("tax_amount", "number", "Total tax charged"),
            f("total_amount", "number", "Grand total payable", True),
        ],
    },
    {
        "name": "Receipt",
        "description": "Store receipts and expense proofs.",
        "instructions": "Extract purchase details from a retail receipt.",
        "fields": [
            f("merchant", "string", "Store or merchant name", True),
            f("purchase_date", "date", "Date of purchase", True),
            f("total_amount", "number", "Total paid", True),
            f("tax_amount", "number", "Tax included in the total"),
            f("payment_method", "string", "Card, cash or other payment method"),
        ],
    },
    {
        "name": "Resume",
        "description": "Candidate contact details and headline experience.",
        "instructions": "Extract candidate details from a resume or CV.",
        "fields": [
            f("full_name", "string", "Candidate's full name", True),
            f("email", "string", "Email address"),
            f("phone", "string", "Phone number"),
            f("current_title", "string", "Most recent job title"),
            f("current_employer", "string", "Most recent employer"),
            f("years_experience", "number", "Total years of professional experience if stated"),
        ],
    },
    {
        "name": "Contract summary",
        "description": "Parties, dates and term of an agreement.",
        "instructions": "Extract the key commercial terms from a contract. Ignore boilerplate clauses.",
        "fields": [
            f("agreement_title", "string", "Title of the agreement", True),
            f("party_one", "string", "First contracting party", True),
            f("party_two", "string", "Second contracting party", True),
            f("effective_date", "date", "Date the agreement takes effect"),
            f("term_length", "string", "Duration of the agreement"),
            f("governing_law", "string", "Governing law or jurisdiction"),
            f("auto_renewal", "boolean", "Whether the contract renews automatically"),
        ],
    },
]


def seed(db):
    if db.scalar(select(func.count()).select_from(Template)) == 0:
        db.add_all(Template(**t) for t in TEMPLATES)
        db.commit()
