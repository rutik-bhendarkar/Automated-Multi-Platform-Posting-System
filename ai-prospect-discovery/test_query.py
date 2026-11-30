"""Test script for query_service.py"""

import sys
import os

# Add the project to path
sys.path.insert(0, r"d:\Automated-Multi-Platform-Posting-System")

from app.services.query_service import QueryUnderstandingService
from app.schemas import QueryUnderstandingModel

def test_query(query: str, description: str):
    """Test a query and print the result."""
    print(f"\n{'='*60}")
    print(f"Test: {description}")
    print(f"Input: {query}")
    print(f"{'='*60}")
    
    try:
        service = QueryUnderstandingService()
        result = service.parse_query(query)
        print(f"Interest: {result.interest}")
        print(f"Audience: {result.audience}")
        print(f"Location: {result.location}")
        print(f"Target Type: {result.target_type}")
        
        # Validate the model
        model = QueryUnderstandingModel(
            interest=result.interest,
            audience=result.audience,
            location=result.location,
            target_type=result.target_type
        )
        print(f"Model validated successfully!")
        
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")

# Run test cases from the project requirements
test_query(
    "Football lovers in Washington DC in USA",
    "Example 1: Football lovers"
)

test_query(
    "Digital marketing agency owners in New York USA",
    "Example 2: Digital marketing agency owners"
)

test_query(
    "Startup founders in London UK",
    "Example 3: Startup founders"
)

test_query(
    "Cricket lovers in Ahmedabad India",
    "Example 4: Cricket lovers"
)

test_query(
    "Restaurant owners in Dubai UAE",
    "Example 5: Restaurant owners"
)

# Additional test cases
test_query(
    "Digital marketing agency owners in New York",
    "Business owners in NY without country"
)

test_query(
    "Football lovers",
    "Query without location"
)

test_query(
    "Tech enthusiasts in Berlin Germany",
    "Unfamiliar location"
)

test_query(
    "Marketing consultants in Sydney Australia",
    "Marketing consultants"
)