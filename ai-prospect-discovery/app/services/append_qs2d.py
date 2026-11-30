"""Append _identify_country to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - just _identify_country
append_content = """

    def _identify_country(self, text: str) -> Optional[str]:
        \"\"\"Identify country from text.

        Args:
            text: The text to search for country names.

        Returns:
            Country name or code if identified, None otherwise.
        \"\"\"
        country_map = self._get_country_map()
        text_lower = text.lower().strip()

        if text_lower in country_map:
            return country_map[text_lower]

        for country_name, country_code in country_map.items():
            if text_lower.endswith(country_name):
                return country_code

        return None
"""

# Append to file
with open(file_path, 'a', encoding='utf-8') as f:
    f.write(append_content)

print('Appended _identify_country')