"""Append _get_country_map to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - just _get_country_map
append_content = """

    def _get_country_map(self) -> dict[str, str]:
        \"\"\"Get country mapping dictionary.\"\"\"
        return {
            \"usa\": \"USA\",
            \"u.s.a\": \"USA\",
            \"u.s\": \"USA\",
            \"united states\": \"USA\",
            \"uk\": \"UK\",
            \"u.k\": \"UK\",
            \"united kingdom\": \"UK\",
            \"india\": \"India\",
            \"u.a.e\": \"UAE\",
            \"emirates\": \"UAE\",
        }
"""

# Append to file
with open(file_path, 'a', encoding='utf-8') as f:
    f.write(append_content)

print('Appended _get_country_map')