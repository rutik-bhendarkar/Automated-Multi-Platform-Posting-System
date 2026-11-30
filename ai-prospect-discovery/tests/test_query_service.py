"""Tests for the query understanding service."""

import pytest

from app.services.query_service import QueryUnderstandingService


class TestQueryUnderstandingService:
    """Tests for QueryUnderstandingService."""

    def setup_method(self):
        """Set up test fixtures."""
        self.service = QueryUnderstandingService()

    def test_parse_football_lovers_washington_dc(self):
        """Test parsing 'Football lovers in Washington DC in USA'."""
        result = self.service.parse_query("Football lovers in Washington DC in USA")
        assert result.interest == "Football"
        assert result.audience == "Football lovers"
        assert result.location.city == "Washington DC"
        assert result.location.state == "District of Columbia"
        assert result.location.country == "USA"
        assert result.target_type == "individual"

    def test_parse_digital_marketing_agency_new_york(self):
        """Test parsing 'Digital marketing agency owners in New York USA'."""
        result = self.service.parse_query("Digital marketing agency owners in New York USA")
        assert result.interest == "Digital marketing"
        assert result.audience == "Agency owners"
        assert result.location.city == "New York"
        assert result.location.state == "New York"
        assert result.location.country == "USA"
        assert result.target_type == "business"

    def test_parse_startup_founders_london_uk(self):
        """Test parsing 'Startup founders in London UK'."""
        result = self.service.parse_query("Startup founders in London UK")
        assert result.interest == "Startups"
        assert result.audience == "Startup founders"
        assert result.location.city == "London"
        assert result.location.state is None
        assert result.location.country == "UK"
        assert result.target_type == "individual"

    def test_parse_cricket_lovers_ahmedabad_india(self):
        """Test parsing 'Cricket lovers in Ahmedabad India'."""
        result = self.service.parse_query("Cricket lovers in Ahmedabad India")
        assert result.interest == "Cricket"
        assert result.audience == "Cricket lovers"
        assert result.location.city == "Ahmedabad"
        assert result.location.state == "Gujarat"
        assert result.location.country == "India"
        assert result.target_type == "individual"

    def test_parse_restaurant_owners_dubai_uae(self):
        """Test parsing 'Restaurant owners in Dubai UAE'."""
        result = self.service.parse_query("Restaurant owners in Dubai UAE")
        assert result.interest == "Restaurants"
        assert result.audience == "Restaurant owners"
        assert result.location.city == "Dubai"
        assert result.location.state is None
        assert result.location.country == "UAE"
        assert result.target_type == "business"

    def test_query_without_location(self):
        """Test parsing query without location."""
        result = self.service.parse_query("Football lovers")
        assert result.interest == "Football"
        assert result.audience == "Football lovers"
        assert result.location is None
        assert result.target_type == "individual"

    def test_query_unknown_interest(self):
        """Test parsing query with unfamiliar interest."""
        result = self.service.parse_query("Gardening enthusiasts in Seattle USA")
        assert result.interest is not None or result.audience is not None
        # Should not crash, even with unfamiliar query
        assert result.target_type in ["individual", "business", "unknown"]

    def test_business_vs_individual_detection(self):
        """Test business vs individual target type detection."""
        # Business-related queries
        business_result = self.service.parse_query("Digital marketing agency owners in New York USA")
        assert business_result.target_type == "business"

        # Individual-related queries
        individual_result = self.service.parse_query("Football lovers in London UK")
        assert individual_result.target_type == "individual"