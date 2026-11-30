"""Script to write the query_service.py file."""

import os

file_path = os.path.join(
    os.path.dirname(__file__) or ".",
    "ai-prospect-discovery",
    "app",
    "services",
    "query_service.py",
)

# Ensure the directory exists
os.makedirs(os.path.dirname(file_path), exist_ok=True)

# Write the query_service.py content
content = '''"""Service responsible for transforming natural-language queries into structured search parameters."""

from __future__ import annotations

from typing import Optional, Dict, Any

from app.schemas import QueryUnderstandingModel, LocationModel


class QueryUnderstandingService:
    \"\"\"Service for understanding natural language prospect discovery queries.\"\"\"

    def parse_query(self, query: str) -> QueryUnderstandingModel:
        \"\"\"Parse a natural-language query into structured understanding.

        Args:
            query: The natural language query string.

        Returns:
            QueryUnderstandingModel with extracted components.
        \"\"\"
        if not query or not query.strip():
            from fastapi import HTTPException
            from starlette import status

            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=\"Query must not be empty\",
            )

        query_lower = query.lower().strip()
        query_trimmed = query.strip()

        # Start with default model
        model = QueryUnderstandingModel()

        # Step 1: Identify interest and audience
        interest, audience = self._identify_interest_and_audience(
            query_lower, query_trimmed
        )
        model.interest = interest
        model.audience = audience

        # Step 2: Extract location (city, state, country)
        location = self._extract_location(query_lower, query_trimmed)
        model.location = location

        # Step 3: Determine target type
        model.target_type = self._determine_target_type(
            interest, audience, model.location
        )

        return model

    def _identify_interest_and_audience(
        self, query_lower: str, query_trimmed: str
    ) -> tuple[Optional[str], Optional[str]]:
        \"\"\"Identify interest and audience from the query.

        Returns:
            Tuple of (interest, audience) or (None, None) if not found.
        \"\"\"
        # Check for known interest patterns
        interest_patterns = {
            \"football\": (\"Football\", \"Football lovers\"),
            \"soccer\": (\"Football\", \"Football lovers\"),
            \"cricket\": (\"Cricket\", \"Cricket lovers\"),
            \"digital marketing\": (\"Digital marketing\", \"Agency owners\"),
            \"marketing\": (\"Digital marketing\", \"Agency owners\"),
            \"startup\": (\"Startups\", \"Startup founders\"),
            \"startups\": (\"Startups\", \"Startup founders\"),
            \"restaurant\": (\"Restaurants\", \"Restaurant owners\"),
            \"restaurants\": (\"Restaurants\", \"Restaurant owners\"),
        }

        for pattern_key, (interest, audience) in interest_patterns.items():
            if pattern_key in query_lower:
                return interest, audience

        # Fallback: try to extract based on common structures
        ownership_keywords = [\"owners\", \"founders\", \"leaders\", \"managers\", \"executives\"]
        interest_keywords = [\"lovers\", \"enthusiasts\", \"fans\", \"supporters\"]

        has_ownership = any(kw in query_lower for kw in ownership_keywords)
        has_interest = any(kw in query_lower for kw in interest_keywords)

        if has_ownership and not model.interest:
            interest_val = self._extract_keyword_before(query_lower, ownership_keywords)
            if interest_val:
                return interest_val, f\"{interest_val} owners\" if interest_val else None

        if has_interest and not model.interest:
            interest_val = self._extract_keyword_before(query_lower, interest_keywords)
            if interest_val:
                return interest_val, f\"{interest_val} lovers\" if interest_val else None

        # Try fallback interest extraction
        fallback = self._try_fallback_interest(query_trimmed)
        if fallback:
            return fallback

        return None, None

    def _extract_keyword_before(self, query: str, keywords: list[str]) -> Optional[str]:
        \"\"\"Extract a keyword that appears before any of the given keywords.\"\"\"
        for kw in keywords:
            idx = query.find(kw)
            if idx != -1:
                before = query[:idx].strip()
                if before:
                    return before
        return None

    def _try_fallback_interest(self, query: str) -> Optional[tuple]:
        \"\"\"Try to extract interest using fallback patterns.

        Returns:
            Tuple of (interest, audience) or None.
        \"\"\"
        if \" in \" in query.lower():
            parts = query.lower().split(\" in \", 1)
            potential_interest = parts[0].strip()
            if potential_interest:
                interest_map = {
                    \"football\": (\"Football\", \"Football lovers\"),
                    \"cricket\": (\"Cricket\", \"Cricket lovers\"),
                    \"digital marketing\": (\"Digital marketing\", \"Agency owners\"),
                    \"startups\": (\"Startups\", \"Startup founders\"),
                    \"restaurants\": (\"Restaurants\", \"Restaurant owners\"),
                }
                if potential_interest in interest_map:
                    return interest_map[potential_interest]

        return None
'''

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print(f'Written {file_path}')