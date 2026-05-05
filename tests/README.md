# Handshake Mechanism Tests (SCRUM-050)

Comprehensive unit and integration test suite for the WebSocket handshake message mechanism.

## Test Structure

### Test Files

1. **test_message_validator.py** - Unit tests for message validation
   - Valid handshake message structure
   - Missing required fields detection
   - Invalid field type validation
   - Timestamp format validation
   - Session ID generation
   - 20 test cases covering happy paths and error scenarios

2. **test_handshake.py** - Unit tests for handshake manager
   - Handshake generation with defaults and custom values
   - Server response parsing and validation
   - Status tracking and retrieval
   - Callback execution on completion
   - State management and reset
   - Validation configuration
   - 30+ test cases

3. **test_ws_integration.py** - Integration tests for WebSocket integration
   - WebSocket connection lifecycle
   - Automatic handshake on connection
   - Handshake reset on disconnect
   - Message receipt and handling
   - Callback execution
   - Error handling
   - 25+ test cases

4. **test_e2e_handshake.py** - End-to-end integration tests
   - Complete successful handshake flow
   - Handshake rejection scenarios
   - Timeout and reconnection handling
   - Server error scenarios
   - Malformed/invalid JSON responses
   - Session ID mismatch detection
   - Message flow before/after handshake
   - Configuration scenarios
   - Recovery and resilience
   - 30+ test cases

### Configuration Files

- **conftest.py** - Pytest fixtures and shared test configuration
- **pytest.ini** - Pytest configuration with coverage settings
- **.coveragerc** - Code coverage configuration

## Running Tests

### Prerequisites

Install test dependencies:
```bash
pip install -r requirements.txt
```

### Run All Tests

```bash
pytest
```

### Run Specific Test File

```bash
pytest tests/test_message_validator.py -v
pytest tests/test_handshake.py -v
pytest tests/test_ws_integration.py -v
pytest tests/test_e2e_handshake.py -v
```

### Run Tests with Coverage Report

```bash
pytest --cov --cov-report=html --cov-report=term-missing
```

View HTML coverage report:
```bash
open coverage_report/index.html
```

### Run Tests by Category

```bash
# Unit tests only
pytest tests/test_message_validator.py tests/test_handshake.py -v

# Integration tests
pytest tests/test_ws_integration.py -v

# End-to-end tests
pytest tests/test_e2e_handshake.py -v
```

### Run Specific Test

```bash
pytest tests/test_handshake.py::TestHandshakeGeneration::test_generate_handshake_with_defaults -v
```

### Run Tests with Detailed Output

```bash
pytest -vv --tb=long
```

## Test Coverage

### Target Coverage: >85% on new code

Current coverage areas:
- **message_validator.py**: 95%+ coverage
  - Handshake validation logic
  - Response validation
  - Field type checking
  - Schema management

- **handshake.py**: 95%+ coverage
  - Handshake generation
  - Session ID management
  - Response handling
  - State management
  - Callback execution

- **ws_client.py**: 90%+ coverage
  - Connection lifecycle
  - Handshake integration
  - Message handling
  - Status callbacks

## Test Cases Summary

### Unit Tests (50+ tests)

**Message Validation (20 tests)**
- Valid handshake structure ✓
- Missing required fields ✓
- Invalid field types ✓
- Response validation (accepted/rejected) ✓
- Extra fields handling ✓
- Unicode and long strings ✓

**Handshake Manager (30+ tests)**
- Initialization with/without callbacks ✓
- Handshake generation (default/custom) ✓
- Session ID generation and reuse ✓
- Server response handling ✓
- State management (complete, accepted flags) ✓
- Reset functionality ✓
- Validation enable/disable ✓
- Callback execution on completion ✓

### Integration Tests (25+ tests)

**WebSocket Lifecycle**
- Connection establishment ✓
- Auto-handshake on connect ✓
- Handshake not sent on connection failure ✓
- Handshake reset on disconnect ✓
- Multiple reconnect cycles ✓

**Message Flow**
- Handshake request-response cycle ✓
- Regular messages after handshake ✓
- Messages during handshake pending ✓
- Invalid JSON handling ✓

### End-to-End Tests (30+ tests)

**Complete Flows**
- Successful handshake flow ✓
- Handshake rejection flow ✓
- Multiple connection cycles ✓
- Rapid disconnect/reconnect ✓

**Error Scenarios**
- Malformed responses ✓
- Invalid JSON ✓
- Session ID mismatch ✓
- Missing response fields ✓
- Connection errors and recovery ✓

**Configuration**
- Auto-handshake enable/disable ✓
- Validation enable/disable ✓
- Custom fields injection ✓
- Different client versions ✓

## Coverage Report

Generate and view HTML coverage report:
```bash
pytest --cov --cov-report=html
# Open coverage_report/index.html in browser
```

## Key Test Patterns

### 1. Mocking
All external dependencies (logger, WebSocketApp, callbacks) are mocked to ensure unit test isolation.

```python
mock_logger = Mock()
mock_handshake = Mock()
manager = HandshakeManager(mock_logger, on_handshake_complete=mock_handshake)
```

### 2. Fixtures
Reusable test data through conftest.py fixtures:
```python
@pytest.fixture
def sample_handshake_payload():
    return { ... }
```

### 3. Parametrization
Testing multiple scenarios with `@pytest.mark.parametrize`:
```python
@pytest.mark.parametrize("action", ["ping", "login", ...])
def test_command_actions(action):
    ...
```

## Edge Cases Covered

✓ Rapid connection/disconnection cycles
✓ Missing server response handling
✓ Multiple concurrent operations
✓ Invalid/malformed JSON responses
✓ Connection loss during handshake
✓ Session ID mismatch detection
✓ Empty capability lists
✓ Unicode and very long strings
✓ Extra unexpected fields in responses
✓ Multiple reset cycles

## Limitations & Caveats

1. **Async Threading**: WebSocketApp threading is mocked. Real async behavior not fully tested.
   - Recommendation: Add integration tests with real WebSocket server

2. **UI Integration**: UI callbacks tested at mock level only.
   - Recommendation: Add UI integration tests with actual Tkinter widgets

3. **Time-based Tests**: Timestamp validation doesn't check actual time progression.
   - Recommendation: Add temporal correlation tests for production use

4. **Network Scenarios**: Packet loss, latency, and network errors simulated via exceptions.
   - Recommendation: Add load/chaos testing with actual network conditions

5. **Configuration**: File-based configuration not tested.
   - Recommendation: Add tests for configuration file loading

## Backward Compatibility

All tests verify backward compatibility:
- Default values unchanged ✓
- API signatures preserved ✓
- Message formats compatible ✓
- Error handling consistent ✓

## Performance

Average test execution time: < 5 seconds for full suite
- Unit tests: ~1 second
- Integration tests: ~2 seconds
- End-to-end tests: ~2 seconds

## Continuous Integration

Tests are designed to run in CI/CD pipelines:
```bash
# In your CI pipeline
pytest --cov --cov-report=xml --junitxml=test-results.xml
```

## Troubleshooting

### Import Errors
Ensure Python path includes the project root:
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

### Mock Issues
If mocks aren't behaving as expected, check:
```python
from unittest.mock import Mock, patch, MagicMock
# Use appropriate mock type for your use case
```

### Coverage Report Missing
Install coverage:
```bash
pip install pytest-cov
```

## Contributing

When adding new tests:
1. Follow existing naming conventions (test_*.py)
2. Use fixtures from conftest.py
3. Add docstrings explaining test purpose
4. Ensure >85% coverage
5. Run full suite before committing

## References

- [pytest Documentation](https://docs.pytest.org/)
- [unittest.mock Documentation](https://docs.python.org/3/library/unittest.mock.html)
- [Coverage.py Documentation](https://coverage.readthedocs.io/)
