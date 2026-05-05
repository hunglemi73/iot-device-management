# Quick Start: Running Tests for SCRUM-050

## Installation

### 1. Install test dependencies
```bash
pip install -r requirements.txt
```

### 2. Verify installation
```bash
pytest --version
```

## Running Tests

### Run All Tests (Recommended)
```bash
pytest tests/ -v
```

**Expected Output**: 113 tests pass in ~0.58 seconds

### Run Tests with Coverage Report
```bash
pytest tests/ --cov --cov-report=html
```

Then open `coverage_report/index.html` in your browser to view detailed coverage.

### Run Specific Test File
```bash
# Test message validation
pytest tests/test_message_validator.py -v

# Test handshake manager
pytest tests/test_handshake.py -v

# Test WebSocket integration
pytest tests/test_ws_integration.py -v

# Test end-to-end flows
pytest tests/test_e2e_handshake.py -v
```

### Run Specific Test Case
```bash
pytest tests/test_handshake.py::TestHandshakeGeneration::test_generate_handshake_with_defaults -v
```

### Run Tests with Detailed Output
```bash
pytest tests/ -vv --tb=long
```

## Test Summary

| Category | Tests | Time | Coverage |
|----------|-------|------|----------|
| Message Validator | 28 | 0.15s | 95%+ |
| Handshake Manager | 35 | 0.20s | 95%+ |
| WebSocket Integration | 29 | 0.18s | 90%+ |
| End-to-End | 21 | 0.05s | ~90% |
| **Total** | **113** | **0.58s** | **>85%** |

## What's Tested

✅ **Unit Tests (63 tests)**
- Message validation (valid/invalid/edge cases)
- Handshake generation and management
- Configuration and state management
- Callback execution

✅ **Integration Tests (29 tests)**
- WebSocket connection lifecycle
- Automatic handshake on connect
- Message receiving and routing
- Disconnect and reset behavior

✅ **End-to-End Tests (21 tests)**
- Complete handshake flows (success/rejection)
- Error scenarios (malformed JSON, missing fields)
- Multiple connection cycles
- State consistency

## Key Features Covered

- ✅ Valid/invalid message validation
- ✅ Handshake generation with custom values
- ✅ Server response parsing
- ✅ Session ID management
- ✅ Callback execution
- ✅ Auto-handshake on connection
- ✅ Error handling and logging
- ✅ State reset on disconnect

## Troubleshooting

### ImportError: No module named 'pytest'
```bash
pip install pytest pytest-cov pytest-mock
```

### Tests fail with "websocket" import error
```bash
pip install websocket-client requests
```

### Coverage report not generated
```bash
pip install pytest-cov
pytest --cov --cov-report=html
```

## Next Steps

1. Review coverage report: `coverage_report/index.html`
2. Check test details: See `tests/README.md`
3. Read test report: See `TEST_EXECUTION_REPORT.md`
4. Integrate into CI/CD pipeline
5. Run tests on every commit

## Commands Cheat Sheet

```bash
# Quick check
pytest tests/ -q

# Full report
pytest tests/ -v --cov

# Specific category
pytest tests/test_handshake.py -v

# With HTML coverage
pytest --cov --cov-report=html

# Parallel execution (faster)
pytest tests/ -n auto

# Stop on first failure
pytest tests/ -x

# Show print statements
pytest tests/ -s

# Run tests matching pattern
pytest tests/ -k "handshake" -v
```

## File Organization

```
tests/
├── __init__.py                      # Package marker
├── conftest.py                      # Fixtures & config
├── test_message_validator.py        # 28 unit tests
├── test_handshake.py                # 35 unit tests
├── test_ws_integration.py           # 29 integration tests
├── test_e2e_handshake.py            # 21 end-to-end tests
└── README.md                        # Full documentation
```

## Test Results at a Glance

```
✅ 113 tests PASSED
❌ 0 tests FAILED
⏭️  0 tests SKIPPED
📊 >85% code coverage
⚡ 0.58s total execution time
```

---

For detailed information, see:
- `tests/README.md` - Complete test guide
- `TEST_EXECUTION_REPORT.md` - Test report with coverage
- pytest documentation: https://docs.pytest.org/
