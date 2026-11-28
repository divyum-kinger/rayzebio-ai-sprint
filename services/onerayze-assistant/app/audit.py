"""The audit trail (GxP): one JSON line per change, appended and never rewritten.

Brief: "Any action that creates or changes a record writes an audit entry: who, what, when,
old value, new value, reason. Audit entries are never updated or deleted."

This class only has an append method. The file is opened in append mode, so nothing the
service does can change an earlier line. (Protecting the file from other programs is a
job for the host: a read-only copy, backups, a database with write-once rules.)

Entries hold metadata only. They never hold the document text; a SHA-256 hash of the text
lets an auditor check which text was ingested.
"""

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class AuditLog:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._lock = threading.Lock()
        # Entry numbers continue after a restart: count the lines already in the file.
        self._count = 0
        if self.path.exists():
            with self.path.open("r", encoding="utf-8") as file:
                self._count = sum(1 for line in file if line.strip())

    def append(
        self,
        *,
        who: str,
        action: str,
        what: str,
        old_value: Any,
        new_value: Any,
        reason: str,
    ) -> str:
        """Write one entry and return its ID, for example AUD-000001."""
        with self._lock:
            audit_id = f"AUD-{self._count + 1:06d}"
            entry = {
                "audit_id": audit_id,
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                "who": who,
                "action": action,
                "what": what,
                "old_value": old_value,
                "new_value": new_value,
                "reason": reason,
            }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            # "a" = append only. flush + fsync push the line to disk before we report success.
            with self.path.open("a", encoding="utf-8", newline="\n") as file:
                file.write(json.dumps(entry, ensure_ascii=False) + "\n")
                file.flush()
                os.fsync(file.fileno())
            self._count += 1
            return audit_id
