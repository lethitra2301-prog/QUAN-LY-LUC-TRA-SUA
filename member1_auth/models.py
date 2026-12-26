from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    id: Optional[int]
    username: str
    password_hash: str
    full_name: str
    role: str
    is_active: bool
    created_at: Optional[datetime] = None
    employee_id: Optional[int] = None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_staff(self) -> bool:
        return self.role == "staff"

    @classmethod
    def from_database_row(cls, row):
        if row is None:
            return None

        return cls(
            id=row.get("id"),
            username=row.get("username"),
            password_hash=row.get("password_hash"),
            full_name=row.get("full_name"),
            role=row.get("role"),
            is_active=bool(row.get("is_active")),
            created_at=row.get("created_at"),
        )
