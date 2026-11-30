"""Append _is_country to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - just _is_country
append_content = """

    def _is_country(self, text: str) -> bool:
        \"\"\"Check if text is a recognized country name or code.

        Args:
            text: The text to check.

        Returns:
            True if text is a recognized country.
        \"\"\"
        country_map = self._get_country_map()
        return text.lower().strip() in country_map
"""

# Append to file
with open(file_path, 'a', encoding='utf-8') as f:
    f.write(append_content)

print('Appended _is_country')