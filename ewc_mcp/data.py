import json
from pathlib import Path
from uuid import UUID


class EmployeeData:
    def __init__(self, employee_file: Path, mapping_file: Path):
        self.employee_file = employee_file
        self.mapping_file = mapping_file

    def employee_for(self, subject: str) -> tuple[dict, str]:
        mapping = json.loads(self.mapping_file.read_text(encoding="utf-8"))
        employee_id = mapping.get(str(UUID(subject)))
        if not isinstance(employee_id, str):
            raise PermissionError("No demo employee is assigned to this identity.")
        data = json.loads(self.employee_file.read_text(encoding="utf-8"))
        matches = [employee for employee in data["employees"] if employee["employee_id"] == employee_id]
        if len(matches) != 1:
            raise PermissionError("The assigned demo employee is unavailable.")
        return matches[0], data["meta"]["as_of"]

    def points(self, subject: str) -> dict:
        employee, snapshot_date = self.employee_for(subject)
        return {
            "points_balance": employee["points_balance"],
            "next_expiry_date": employee["next_expiry_date"],
            "next_expiry_points": employee["next_expiry_points"],
            "data_as_of": snapshot_date,
            "notice": "Synthetic demo data; balance and expiry reflect the snapshot date.",
        }

    def transactions(self, subject: str) -> dict:
        employee, snapshot_date = self.employee_for(subject)
        transactions = sorted(employee["transactions"], key=lambda item: item["date"], reverse=True)
        return {
            "transactions": [
                {key: item[key] for key in ("txn_id", "date", "type", "points", "description")}
                for item in transactions[:10]
            ],
            "data_as_of": snapshot_date,
            "notice": "Synthetic demo data; showing the most recent ten transactions.",
        }
