"""Append _detect_state_from_city to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - just _detect_state_from_city
append_content = """

    def _detect_state_from_city(self, city: str, country: str = "") -> Optional[str]:
        \"\"\"Attempt to detect state from city and country context.

        Args:
            city: The city name.
            country: The country name or code.

        Returns:
            State name if detectable, None otherwise.
        \"\"\"
        if not city:
            return None

        city_lower = city.lower()
        city_state_map = {
            \"london\": \"Greater London\",
            \"new york\": \"New York\",
            \"new delhi\": \"Delhi\",
            \"mumbai\": \"Maharashtra\",
            \"washington dc\": \"District of Columbia\",
        }

        if city_lower in city_state_map:
            return city_state_map[city_lower]

        if country.lower() in (\"usa\", \"u.s.a\", \"us\"):
            us_city_map = {\"washington dc\": \"District of Columbia\"}
            if city_lower in us_city_map:
                return us_city_map[city_lower]

        return None
"""

# Append to file
with open(file_path, 'a', encoding='utf-8') as f:
    f.write(append_content)

print('Appended _detect_state_from_city')