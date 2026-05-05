"""
Pytest configuration and shared fixtures for handshake tests
"""

import pytest
from unittest.mock import Mock


@pytest.fixture
def mock_logger():
    """Fixture providing a mock logger"""
    return Mock()


@pytest.fixture
def mock_callback():
    """Fixture providing a mock callback"""
    return Mock()


@pytest.fixture
def sample_handshake_payload():
    """Fixture providing a sample valid handshake payload"""
    return {
        "action": "handshake",
        "session_id": "test-session-123",
        "client_version": "1.0.0",
        "client_capabilities": ["websocket", "ping", "subscribe"],
        "timestamp": "2026-03-27T12:00:00Z",
    }


@pytest.fixture
def sample_handshake_response():
    """Fixture providing a sample handshake response"""
    return {
        "action": "handshake_response",
        "session_id": "test-session-123",
        "status": "accepted",
        "server_capabilities": ["tcp", "tls"],
    }


@pytest.fixture
def sample_rejection_response():
    """Fixture providing a sample rejection response"""
    return {
        "action": "handshake_response",
        "session_id": "test-session-123",
        "status": "rejected",
        "reason": "Invalid credentials",
    }
