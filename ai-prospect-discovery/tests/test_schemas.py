"""Tests for Pydantic schemas."""

import pytest

from app.schemas import (
    QueryUnderstandingModel,
    LocationModel,
    QueryRequestModel,
    QueryResponseModel,
    ProspectModel,
    SocialLinkModel,
    ErrorResponseModel,
)


class TestQueryUnderstandingModel:
    """Tests for QueryUnderstandingModel."""

    def test_valid_model(self):
        """Test creating a valid QueryUnderstandingModel."""
        model = QueryUnderstandingModel(
            interest="Football",
            audience="Football lovers",
            location=LocationModel(city="Washington DC", state="District of Columbia", country="USA"),
            target_type="individual",
        )
        assert model.interest == "Football"
        assert model.audience == "Football lovers"
        assert model.location.city == "Washington DC"
        assert model.location.state == "District of Columbia"
        assert model.location.country == "USA"
        assert model.target_type == "individual"

    def test_model_with_null_location(self):
        """Test QueryUnderstandingModel with null location."""
        model = QueryUnderstandingModel(
            interest="Startups",
            audience="Startup founders",
            location=None,
            target_type="individual",
        )
        assert model.interest == "Startups"
        assert model.location is None
        assert model.target_type == "individual"

    def test_model_default_target_type(self):
        """Test QueryUnderstandingModel with default target_type."""
        model = QueryUnderstandingModel(
            interest="Football",
            audience="Football lovers",
        )
        assert model.target_type == "unknown"


class TestLocationModel:
    """Tests for LocationModel."""

    def test_full_location(self):
        """Test LocationModel with all fields."""
        model = LocationModel(city="New York", state="New York", country="USA")
        assert model.city == "New York"
        assert model.state == "New York"
        assert model.country == "USA"

    def test_city_only(self):
        """Test LocationModel with city only."""
        model = LocationModel(city="London")
        assert model.city == "London"
        assert model.state is None
        assert model.country is None

    def test_country_only(self):
        """Test LocationModel with country only."""
        model = LocationModel(country="USA")
        assert model.country == "USA"
        assert model.city is None
        assert model.state is None


class TestQueryRequestModel:
    """Tests for QueryRequestModel."""

    def test_valid_query(self):
        """Test creating a valid QueryRequestModel."""
        model = QueryRequestModel(query="Football lovers in Washington DC in USA")
        assert model.query == "Football lovers in Washington DC in USA"

    def test_whitespace_query_rejected(self):
        """Test that whitespace-only queries are rejected."""
        with pytest.raises(ValueError):
            QueryRequestModel(query="   ")

    def test_empty_query_rejected(self):
        """Test that empty queries are rejected."""
        with pytest.raises(ValueError):
            QueryRequestModel(query="")

    def test_long_query_rejected(self):
        """Test that queries exceeding max length are rejected."""
        long_query = "x" * 501
        with pytest.raises(ValueError):
            QueryRequestModel(query=long_query)


class TestProspectModel:
    """Tests for ProspectModel."""

    def test_valid_prospect(self):
        """Test creating a valid ProspectModel."""
        model = ProspectModel(
            name="John Doe",
            location="New York, USA",
            social_links=[
                SocialLink(platform="linkedin", link="https://linkedin.com/in/johndoe")
            ],
        )
        assert model.name == "John Doe"
        assert model.location == "New York, USA"
        assert len(model.social_links) == 1

    def test_prospect_no_social_links(self):
        """Test ProspectModel with no social links."""
        model = ProspectModel(name="Jane Doe", location="London, UK")
        assert model.name == "Jane Doe"
        assert model.location == "London, UK"
        assert model.social_links == []

    def test_prospect_invalid_name(self):
        """Test ProspectModel with invalid name."""
        with pytest.raises(ValueError):
            ProspectModel(name="   ", location="Test")

    def test_social_link_valid(self):
        """Test SocialLinkModel with valid link."""
        model = SocialLink(platform="Twitter", link="https://twitter.com/johndoe")
        assert model.platform == "Twitter"
        assert model.link == "https://twitter.com/johndoe"

    def test_social_link_invalid_platform(self):
        """Test SocialLinkModel with empty platform."""
        with pytest.raises(ValueError):
            SocialLink(platform="", link="https://example.com")

    def test_social_link_invalid_link(self):
        """Test SocialLinkModel with non-http link."""
        with pytest.raises(ValueError):
            SocialLink(platform="Test", link="ftp://example.com")