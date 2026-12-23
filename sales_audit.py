import json

from flask import session

from extensions import db
from models import SalesAuditLog


def record_sales_event(
    entity_type,
    entity_id,
    action,
    summary,
    before=None,
    after=None,
):
    raw_user_id = session.get("user_id")
    try:
        actor_user_id = int(raw_user_id) if raw_user_id is not None else None
    except (TypeError, ValueError):
        actor_user_id = None

    actor_name = (
        session.get("full_name")
        or session.get("username")
        or f"Người dùng #{actor_user_id}"
    )
    details_json = json.dumps(
        {"before": before, "after": after},
        ensure_ascii=False,
        default=str,
        sort_keys=True,
    )
    db.session.add(SalesAuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        actor_user_id=actor_user_id,
        actor_name=actor_name[:120],
        actor_role=session.get("role"),
        summary=summary[:255],
        details_json=details_json,
    ))
