import csv
import re
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def clean_phone(s: str) -> str | None:
    if not isinstance(s, str) or not re.fullmatch(r"[0-9\s()+\-]+", s):
        return None

    if s.count("+") > 1:
        return None
    if "+" in s and any(char.isdigit() for char in s[:s.index("+")]):
        return None

    digits = re.sub(r"\D", "", s)
    if len(digits) == 9:
        local_number = digits
    elif len(digits) == 12 and digits.startswith("998"):
        local_number = digits[3:]
    else:
        return None

    return "+998" + local_number


def latest_records(records: list[dict]) -> list[dict]:
    latest = {}

    for record in records:
        record_id = record["id"]
        timestamp = datetime.fromisoformat(
            record["updated_at"].replace("Z", "+00:00")
        )

        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        else:
            timestamp = timestamp.astimezone(timezone.utc)

        if record_id not in latest or timestamp >= latest[record_id][0]:
            latest[record_id] = (timestamp, record)

    return [latest[key][1] for key in sorted(latest)]


def monthly_totals(csv_path: str) -> dict:
    totals = defaultdict(Decimal)

    with open(csv_path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                date_text = row["date"]
                if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date_text):
                    continue
                row_date = date.fromisoformat(date_text)
                amount = Decimal(row["amount"])

                if not amount.is_finite():
                    continue
            except (KeyError, TypeError, ValueError, InvalidOperation):
                continue

            totals[row_date.strftime("%Y-%m")] += amount

    return {
        month: float(total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        for month, total in sorted(totals.items())
    }


def flatten(d: dict) -> dict:
    result = {}

    def add_items(value: dict, prefix: str = "") -> None:
        for key, item in value.items():
            flat_key = f"{prefix}.{key}" if prefix else str(key)
            if isinstance(item, dict) and item:
                add_items(item, flat_key)
            else:
                result[flat_key] = item

    add_items(d)
    return result
