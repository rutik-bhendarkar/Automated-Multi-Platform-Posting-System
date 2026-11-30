"""Service responsible for transforming natural-language queries into structured search parameters."""

from __future__ import annotations

from typing import Optional

from app.schemas import QueryUnderstandingModel, LocationModel


class QueryUnderstandingService:
    """Service for understanding natural language prospect discovery queries."""

    def parse_query(self, query: str) -> QueryUnderstandingModel:
        """Parse a natural-language query into structured understanding.

        Args:
            query: The natural language query string.

        Returns:
            QueryUnderstandingModel with extracted components.
        """
        if not query or not query.strip():
            raise ValueError("Query must not be empty")

        query_lower = query.lower().strip()
        query_trimmed = query.strip()

        model = QueryUnderstandingModel()

        interest, audience = self._identify_interest_and_audience(
            query_lower, query_trimmed
        )
        model.interest = interest
        model.audience = audience

        location = self._extract_location(query_lower, query_trimmed)
        model.location = location

        model.target_type = self._determine_target_type(
            interest, audience, model.location
        )

        return model

    def _identify_interest_and_audience(
        self, query_lower: str, query_trimmed: str
    ) -> tuple[Optional[str], Optional[str]]:
        """Identify interest and audience from the query.

        Returns:
            Tuple of (interest, audience) or (None, None) if not found.
        """
        interest_patterns = {
            "football": ("Football", "Football lovers"),
            "soccer": ("Football", "Football lovers"),
            "cricket": ("Cricket", "Cricket lovers"),
            "digital marketing": ("Digital marketing", "Agency owners"),
            "marketing": ("Digital marketing", "Agency owners"),
            "startup": ("Startups", "Startup founders"),
            "startups": ("Startups", "Startup founders"),
            "restaurant": ("Restaurants", "Restaurant owners"),
            "restaurants": ("Restaurants", "Restaurant owners"),
        }

        for pattern_key, (interest, audience) in interest_patterns.items():
            if pattern_key in query_lower:
                return interest, audience

        ownership_keywords = ["owners", "founders", "leaders", "managers", "executives"]
        interest_keywords = ["lovers", "enthusiasts", "fans", "supporters"]

        has_ownership = any(kw in query_lower for kw in ownership_keywords)
        has_interest = any(kw in query_lower for kw in interest_keywords)

        if has_ownership and not model.interest:
            interest_val = self._extract_keyword_before(query_lower, ownership_keywords)
            if interest_val:
                return interest_val, f"{interest_val} owners" if interest_val else None

        if has_interest and not model.interest:
            interest_val = self._extract_keyword_before(query_lower, interest_keywords)
            if interest_val:
                return interest_val, f"{interest_val} lovers" if interest_val else None

        fallback = self._try_fallback_interest(query_trimmed)
        if fallback:
            return fallback

        return None, None

    def _extract_keyword_before(self, query: str, keywords: list[str]) -> Optional[str]:
        """Extract a keyword that appears before any of the given keywords."""
        for kw in keywords:
            idx = query.find(kw)
            if idx != -1:
                before = query[:idx].strip()
                if before:
                    return before
        return None

    def _try_fallback_interest(self, query: str) -> Optional[tuple]:
        """Try to extract interest using fallback patterns.

        Returns:
            Tuple of (interest, audience) or None.
        """
        if " in " in query.lower():
            parts = query.lower().split(" in ", 1)
            potential_interest = parts[0].strip()
            if potential_interest:
                interest_map = {
                    "football": ("Football", "Football lovers"),
                    "cricket": ("Cricket", "Cricket lovers"),
                    "digital marketing": ("Digital marketing", "Agency owners"),
                    "startups": ("Startups", "Startup founders"),
                    "restaurants": ("Restaurants", "Restaurant owners"),
                }
                if potential_interest in interest_map:
                    return interest_map[potential_interest]

        return None


    def _get_country_map(self) -> dict[str, str]:
        """Get country mapping dictionary."""
        return {
            "usa": "USA",
            "u.s.a": "USA",
            "u.s": "USA",
            "united states": "USA",
            "uk": "UK",
            "u.k": "UK",
            "united kingdom": "UK",
            "india": "India",
            "u.a.e": "UAE",
            "emirates": "UAE",
        }


    def _normalize_state(self, state: str) -> Optional[str]:
        """Normalize state name to standard form."""
        state_lower = state.lower().strip()
        state_map = {"dc": "District of Columbia", "columbia": "District of Columbia"}
        if state_lower in state_map:
            return state_map[state_lower]
        return state.capitalize() if state else None


    def _detect_state_from_city(self, city: str, country: str = "") -> Optional[str]:
        """Attempt to detect state from city and country context.

        Args:
            city: The city name.
            country: The country name or code.

        Returns:
            State name if detectable, None otherwise.
        """
        if not city:
            return None

        city_lower = city.lower()
        city_state_map = {
            "london": "Greater London",
            "new york": "New York",
            "new delhi": "Delhi",
            "mumbai": "Maharashtra",
            "washington dc": "District of Columbia",
        }

        if city_lower in city_state_map:
            return city_state_map[city_lower]

        if country.lower() in ("usa", "u.s.a", "us"):
            us_city_map = {"washington dc": "District of Columbia"}
            if city_lower in us_city_map:
                return us_city_map[city_lower]

        return None


    def _identify_country(self, text: str) -> Optional[str]:
        """Identify country from text.

        Args:
            text: The text to search for country names.

        Returns:
            Country name or code if identified, None otherwise.
        """
        country_map = self._get_country_map()
        text_lower = text.lower().strip()

        if text_lower in country_map:
            return country_map[text_lower]

        for country_name, country_code in country_map.items():
            if text_lower.endswith(country_name):
                return country_code

        return None


    def _is_state(self, text: str) -> bool:
        """Check if text is a recognized state/province.

        Args:
            text: The text to check.

        Returns:
            True if text is a recognized state.
        """
        state_map = {"district of columbia", "dc", "new york", "london", "gujarat"}
        return text.lower().strip() in state_map


    def _is_country(self, text: str) -> bool:
        """Check if text is a recognized country name or code.

        Args:
            text: The text to check.

        Returns:
            True if text is a recognized country.
        """
        country_map = self._get_country_map()
        return text.lower().strip() in country_map

    def _extract_location(
        self, query_lower: str, query_trimmed: str
    ) -> Optional[LocationModel]:
        """Extract location components (city, state, country) from the query.

        Args:
            query_lower: Lowercase version of the query.
            query_trimmed: Trimmed version of the query.

        Returns:
            LocationModel with extracted components, or None if not found.
        """
        location = LocationModel()

        # Pattern: "in City, State Country" or "in City Country"
        in_match = re.search(r"in\s+(.+?)$", query_lower)
        if not in_match:
            return None

        location_text = in_match.group(1).strip()

        # Check for city, state, country pattern: "City, State Country"
        city_state_country = re.match(
            r"(.+?),\s*(\S+?)\s+(\S+)$", location_text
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

        # Check for "City Country" pattern (no state)
        city_country = re.match(r"(.+?)\s+(\S+)$", location_text)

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

        # Single location (just country or just city)
        country = self._identify_country(location_text)
        if country:
            parts = location_text.split()
            if len(parts) >= 2:
                potential_city = " ".join(parts[:-1])
                potential_country = parts[-1]
                if potential_country.lower() in self._get_country_map() or self._is_country(
                    potential_country
                ):
                    location.city = potential_city if potential_city else None
                    location.country = potential_country
                    location.state = self._detect_state_from_city(
                        potential_city or "", potential_country
                    )
                    return location

            location.country = location_text
            return location

        # No clear country identification
        simple_location = re.match(r"(.+?)\s+(\S+)$", location_text)
        if simple_location:
            potential_city = simple_location.group(1).strip()
            potential_state_or_country = simple_location.group(2).strip()

            if self._is_state(potential_state_or_country):
                location.city = None
                location.state = potential_state_or_country
                location.country = self._identify_country(query_lower) or "Unknown"
                return location

            if self._is_country(potential_state_or_country):
                location.city = potential_city
                location.country = potential_state_or_country
                location.state = None
                return location

            location.city = potential_city
            location.state = potential_state_or_country
            location.country = self._identify_country(query_lower) or "Unknown"
            return location

        return None

    def _determine_target_type(
        self,
        interest: Optional[str],
        audience: Optional[str],
        location: Optional[LocationModel],
    ) -> str:
        """Determine the target type (individual, business, organization, unknown).

        Args:
            interest: The identified interest.
            audience: The identified audience.
            location: The identified location.

        Returns:
            Target type string.
        """
        business_keywords = {"agency", "owners", "founders", "business", "company", "corp", "llc", "enterprise"}
        individual_keywords = {"lovers", "enthusiasts", "fans", "supporters"}

        # Check audience first
        audience_lower = (audience or "").lower()
        interest_lower = (interest or "").lower()

        if any(kw in audience_lower for kw in business_keywords):
            return "business"

        if any(kw in audience_lower for kw in individual_keywords):
            return "individual"

        # Check interest
        if any(kw in interest_lower for kw in business_keywords):
            return "business"

        if any(kw in interest_lower for kw in individual_keywords):
            return "individual"

        # Specific checks
        if "owners" in audience_lower or "founders" in audience_lower:
            return "business"

        if "lovers" in audience_lower or "enthusiasts" in audience_lower:
            return "individual"

        # Default: if we have a specific interest
        if interest_lower and interest_lower not in ("", "unknown"):
            business_domains = {"marketing", "consulting", "finance", "law"}
            if interest_lower in business_domains:
                return "business"
            return "individual"

        # Default fallback
        return "unknown"
