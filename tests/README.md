# Tests

This directory contains integration and unit tests for the Sherlock OpenAI platform.

## Test Files

- `test_agent_no_tools.py` - Tests for agents without external tools
- `test_api_flow.py` - API endpoint integration tests
- `test_file_tools.py` - File upload/download workflow tests

## Test Fixtures

The `fixtures/` directory contains test data files used by the test suite.

## Running Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_api_flow.py

# Run with coverage
pytest --cov=backend tests/
```
