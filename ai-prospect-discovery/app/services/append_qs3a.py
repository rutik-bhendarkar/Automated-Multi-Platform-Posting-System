"""Append part 1 of _extract_location to query_service.py."""

import os

file_path = r"d:\Automated-Multi-Platform-Posting-System\ai-prospect-discovery\app\services\query_service.py"

# Read existing content
with open(file_path, 'r', encoding='utf-8') as f:
    existing = f.read()

# Content to append - first part of _extract_location up to city_state_country handling
append_content = """

    def _extract_location(
        self, query_lower: str, query_trimmed: str
    ) -> Optional[LocationModel]:
        \"\"\"Extract location components (city, state, country) from the query.

        Args:
            query_lower: Lowercase version of the query.
            query_trimmed: Trimmed version of the query.

        Returns:
            LocationModel with extracted components, or None if not found.
        \"\"\"
        location = LocationModel()

        # Pattern: \"in City, State Country\" or \"in City Country\"
        in_match = re.search(r\"in\\s+(.+?)$\", query_lower)
        if not in_match:
            return None

        location_text = in_match.group(1).strip()

        # Check for city, state, country pattern: \"City, State Country\"
        city_state_country = re.match(
            r\"(.+?),\\s*(\\S+?)\\s+(\\S+)$\", location_text
        )

        if city_state_country:
            city = city_state_country.group(1).strip()
            state = city_state_country.group(2).strip()
            country = city_state_country.group(3).strip()
            state = self._normalize_state(state)
            location.city = city
            location.state = state
            location.country = country
            return location

        # Check for \"City Country\" pattern (no state)
        city_country = re.match(r\"(.+?)\\s+(\\S+)$\", location_text)

        if city_country:
            city = city_country.group(1).strip()
            country = city_country.group(2).strip()
            detected_state = self._detect_state_from_city(city, country)
            if detected_state:
                location.city = city
                location.state = detected_state
            else:
                location.city = city
            location.country = country
            return location