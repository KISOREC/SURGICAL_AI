"""Offline administrator CLI tool to issue, inspect, revoke, and audit Surgical AI licenses."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.licensing.db import (  # noqa: E402
    dispose_all_license_engines,
    ensure_license_db_initialized,
    get_license_session_factory,
)
from app.schemas.licensing import AdminLicenseIssueRequest  # noqa: E402
from app.services import licensing_service  # noqa: E402


async def _run(args: argparse.Namespace) -> None:
    settings = get_settings()
    await ensure_license_db_initialized(settings)
    _engine, factory = get_license_session_factory(settings)
    try:
        async with factory() as db:
            if args.command == "issue":
                req = AdminLicenseIssueRequest(
                    plan_name=args.plan,
                    max_devices=args.max_devices,
                    expires_in_days=args.days,
                    notes=args.notes,
                )
                res = await licensing_service.admin_issue_license(
                    db, settings, req, ip_hint="cli_admin"
                )
                print(
                    json.dumps(
                        {
                            "license_id": res.license.id,
                            "key_hint": res.license.key_hint,
                            "plan_name": res.license.plan_name,
                            "max_devices": res.license.max_devices,
                            "expires_at": res.license.expires_at.isoformat()
                            if res.license.expires_at
                            else None,
                            "activation_key_once": res.activation_key_once,
                        },
                        indent=2,
                    )
                )
            elif args.command == "inspect":
                items = await licensing_service.admin_list_licenses(db)
                print(json.dumps([i.model_dump(mode="json") for i in items], indent=2))
            elif args.command == "revoke":
                revoked = await licensing_service.admin_revoke_license(
                    db, args.license_id, ip_hint="cli_admin"
                )
                print(json.dumps(revoked.model_dump(mode="json"), indent=2))
            elif args.command == "events":
                events = await licensing_service.admin_list_audit_events(db, limit=args.limit)
                print(
                    json.dumps(
                        [
                            {
                                "id": e.id,
                                "event_type": e.event_type,
                                "installation_id": e.installation_id,
                                "license_id": e.license_id,
                                "detail": e.detail,
                                "created_at": e.created_at.isoformat(),
                            }
                            for e in events
                        ],
                        indent=2,
                    )
                )
    finally:
        await dispose_all_license_engines()


def main() -> None:
    parser = argparse.ArgumentParser(description="Surgical AI License Administrator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_issue = sub.add_parser("issue", help="Generate and store a new hashed activation key")
    p_issue.add_argument("--plan", default="educator_pro")
    p_issue.add_argument("--max-devices", type=int, default=1)
    p_issue.add_argument("--days", type=int, default=365)
    p_issue.add_argument("--notes", default=None)

    sub.add_parser("inspect", help="List issued licenses and device slot usage")

    p_rev = sub.add_parser("revoke", help="Revoke an issued license immediately")
    p_rev.add_argument("--id", dest="license_id", required=True)

    p_ev = sub.add_parser("events", help="Show recent licensing & trial audit events")
    p_ev.add_argument("--limit", type=int, default=30)

    args = parser.parse_args()
    asyncio.run(_run(args))


if __name__ == "__main__":
    main()
