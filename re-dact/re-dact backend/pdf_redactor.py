import fitz
import re

LABELS_TO_REDACT = [
    "Employee Name:",
    "Employee ID:",
    "Social Security Number:",
    "Date of Birth:",
    "Home Address:",
    "Phone Number:",
    "Email Address:",
    "Bank Account Number:",
    "Routing Number:",
    "Credit Card on File (Corp):"
]

REGEX_PATTERNS = {
    "financials": [
        r"\b\d{3}-\d{2}-\d{4}\b",          # SSN
        r"\b\d{4}-\d{4}-\d{4}-\d{4}\b",    # Credit card
        r"\b\d{9,18}\b",                    # Bank account / routing
        r"\$[\d,]+(?:\.\d{2})?",            # Dollar amounts
    ],
    "names": [
        r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}",  # Phone numbers
        r"\b[\w\.-]+@[\w\.-]+\.\w+\b",            # Emails
    ],
    "locations": [
        r"\b\d{1,5}\s+[A-Za-z0-9.\- ]+,\s*[A-Za-z.\- ]+,\s*[A-Z]{2}\s*\d{5}\b",  # Addresses
    ]
}


def redact_by_labels(page, counts):
    text = page.get_text("text")
    lines = text.split("\n")

    values_to_redact = []

    for line in lines:
        for label in LABELS_TO_REDACT:
            if label in line:
                parts = line.split(label, 1)
                if len(parts) > 1:
                    value = parts[1].strip()
                    if value:
                        values_to_redact.append(value)

    for value in values_to_redact:
        areas = page.search_for(value)
        for area in areas:
            page.add_redact_annot(area, fill=(0, 0, 0))
            counts["names"] += 1
            counts["total"] += 1


def redact_by_regex(page, counts):
    text = page.get_text("text")

    for category, patterns in REGEX_PATTERNS.items():
        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    match = " ".join(match)
                match = str(match).strip()
                if match:
                    areas = page.search_for(match)
                    for area in areas:
                        page.add_redact_annot(area, fill=(0, 0, 0))
                        counts[category] += 1
                        counts["total"] += 1


def redact_address_lines(page, counts):
    text_data = page.get_text("dict")["blocks"]

    for block in text_data:
        if "lines" in block:
            for line in block["lines"]:
                line_text = ""
                for span in line["spans"]:
                    line_text += span["text"]

                if "Address:" in line_text or "Address" in line_text:
                    rect = fitz.Rect(line["bbox"])
                    page.add_redact_annot(rect, fill=(0, 0, 0))
                    counts["locations"] += 1
                    counts["total"] += 1


def redact_pdf(input_path, output_path):
    """Redact the PDF and return entity counts."""
    doc = fitz.open(input_path)

    counts = {"names": 0, "financials": 0, "locations": 0, "total": 0}

    for page in doc:
        redact_by_labels(page, counts)
        redact_by_regex(page, counts)
        redact_address_lines(page, counts)
        page.apply_redactions()

    doc.save(output_path)
    doc.close()

    return counts