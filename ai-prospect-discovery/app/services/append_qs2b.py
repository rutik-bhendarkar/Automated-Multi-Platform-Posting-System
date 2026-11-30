"""Append _normalize_state to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - just _normalize_state
append_content = """

    def _normalize_state(self, state: str) -> Optional[str]:
        \"\"\"Normalize state name to standard form.\"\"\"
        state_lower = state.lower().strip()
        state_map = {\"dc\": \"District of Columbia\", \"columbia\": \"District of Columbia\"}
        if state_lower in state_map:
            return state_map[state_lower]
        return state.capitalize() if state else None
"""

# Append to file
with open(file_path, 'a', encoding='utf-8') as f:
    f.write(append_content)

print('Appended _normalize_state')