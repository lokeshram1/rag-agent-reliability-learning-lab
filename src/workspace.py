"""Session-scoped local workspace paths for the public educational demo."""

import re
import uuid
from collections.abc import MutableMapping
from pathlib import Path

_SESSION_ID_KEY = "_rag_lab_workspace_id"
_SESSION_ID_PATTERN = re.compile(r"^[0-9a-f]{32}$")


def session_workspace_directory(
    base_directory: Path, session_state: MutableMapping[str, object]
) -> Path:
    """Return a stable, distinct workspace directory for one Streamlit session.

    The identifier is generated server-side, validated before use, and never includes
    user-controlled text. Separate sessions therefore use separate SQLite/Chroma paths.
    This is demo-level isolation, not authentication or a production tenant boundary.
    """
    session_id = session_state.get(_SESSION_ID_KEY)
    if not isinstance(session_id, str) or not _SESSION_ID_PATTERN.fullmatch(session_id):
        session_id = uuid.uuid4().hex
        session_state[_SESSION_ID_KEY] = session_id
    return Path(base_directory) / "sessions" / session_id
