"""
Unit tests for message_validator.py

Tests the MessageValidator class including handshake validation,
response validation, and field type checking.
"""

import pytest
from datetime import datetime
from unittest.mock import Mock

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from message_validator import MessageValidator


class TestMessageValidatorHandshake:
    """Tests for handshake message validation"""

    def test_validate_handshake_valid_message(self):
        """Test validation of a valid handshake message"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True
        assert error is None

    def test_validate_handshake_with_capabilities(self):
        """Test validation of handshake with client capabilities"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "client_capabilities": ["websocket", "ping", "subscribe"],
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True
        assert error is None

    def test_validate_handshake_missing_required_field(self):
        """Test validation fails when required field is missing"""
        required_fields = ["action", "session_id", "client_version", "timestamp"]
        
        for field in required_fields:
            payload = {
                "action": "handshake",
                "session_id": "test-session-123",
                "client_version": "1.0.0",
                "timestamp": datetime.utcnow().isoformat() + "Z",
            }
            del payload[field]
            
            is_valid, error = MessageValidator.validate_handshake(payload)
            assert is_valid is False
            assert f"Missing required field: {field}" in error

    def test_validate_handshake_wrong_action(self):
        """Test validation fails when action is not 'handshake'"""
        payload = {
            "action": "ping",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "Action must be 'handshake'" in error

    def test_validate_handshake_invalid_session_id_type(self):
        """Test validation fails when session_id is not a string"""
        payload = {
            "action": "handshake",
            "session_id": 123,  # Invalid: not a string
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "session_id must be a string" in error

    def test_validate_handshake_invalid_client_version_type(self):
        """Test validation fails when client_version is not a string"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": 1.0,  # Invalid: not a string
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "client_version must be a string" in error

    def test_validate_handshake_invalid_timestamp_type(self):
        """Test validation fails when timestamp is not a string"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "timestamp": 1234567890,  # Invalid: not a string
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "timestamp must be a string" in error

    def test_validate_handshake_invalid_capabilities_type(self):
        """Test validation fails when capabilities is not a list"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "client_capabilities": "websocket,ping",  # Invalid: not a list
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "client_capabilities must be a list" in error

    def test_validate_handshake_payload_not_dict(self):
        """Test validation fails when payload is not a dictionary"""
        payload = "not a dict"
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is False
        assert "Payload must be a dictionary" in error


class TestMessageValidatorResponse:
    """Tests for handshake response validation"""

    def test_validate_handshake_response_accepted(self):
        """Test validation of accepted handshake response"""
        payload = {
            "action": "handshake_response",
            "session_id": "test-session-123",
            "status": "accepted",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is True
        assert error is None

    def test_validate_handshake_response_rejected(self):
        """Test validation of rejected handshake response"""
        payload = {
            "action": "handshake_response",
            "session_id": "test-session-123",
            "status": "rejected",
            "reason": "Invalid credentials",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is True
        assert error is None

    def test_validate_handshake_response_missing_action(self):
        """Test validation fails when action field is missing"""
        payload = {
            "session_id": "test-session-123",
            "status": "accepted",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "action must be 'handshake_response'" in error

    def test_validate_handshake_response_wrong_action(self):
        """Test validation fails when action is not 'handshake_response'"""
        payload = {
            "action": "ping",
            "session_id": "test-session-123",
            "status": "accepted",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "action must be 'handshake_response'" in error

    def test_validate_handshake_response_missing_session_id(self):
        """Test validation fails when session_id is missing"""
        payload = {
            "action": "handshake_response",
            "status": "accepted",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "Missing session_id in response" in error

    def test_validate_handshake_response_missing_status(self):
        """Test validation fails when status is missing"""
        payload = {
            "action": "handshake_response",
            "session_id": "test-session-123",
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "Missing status in response" in error

    def test_validate_handshake_response_invalid_status(self):
        """Test validation fails when status is invalid"""
        payload = {
            "action": "handshake_response",
            "session_id": "test-session-123",
            "status": "pending",  # Invalid status
        }
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "Status must be one of" in error

    def test_validate_handshake_response_not_dict(self):
        """Test validation fails when response is not a dictionary"""
        payload = ["action", "handshake_response"]
        is_valid, error = MessageValidator.validate_handshake_response(payload)
        assert is_valid is False
        assert "Response must be a dictionary" in error


class TestMessageValidatorGeneral:
    """Tests for general message validation"""

    def test_validate_message_valid(self):
        """Test validation of a valid general message"""
        payload = {"action": "ping"}
        is_valid, error = MessageValidator.validate_message(payload)
        assert is_valid is True
        assert error is None

    def test_validate_message_missing_action(self):
        """Test validation fails when action is missing"""
        payload = {"data": "some data"}
        is_valid, error = MessageValidator.validate_message(payload)
        assert is_valid is False
        assert "Missing 'action' field" in error

    def test_validate_message_invalid_action_type(self):
        """Test validation fails when action is not a string"""
        payload = {"action": 123}
        is_valid, error = MessageValidator.validate_message(payload)
        assert is_valid is False
        assert "action must be a string" in error

    def test_validate_message_payload_not_dict(self):
        """Test validation fails when payload is not a dictionary"""
        payload = "not a dict"
        is_valid, error = MessageValidator.validate_message(payload)
        assert is_valid is False
        assert "Payload must be a dictionary" in error


class TestMessageValidatorSchema:
    """Tests for schema retrieval"""

    def test_get_schema_handshake(self):
        """Test getting handshake schema"""
        schema = MessageValidator.get_schema("handshake")
        assert "action" in schema
        assert "session_id" in schema
        assert "client_version" in schema
        assert "timestamp" in schema
        assert schema["action"] == str
        assert schema["session_id"] == str

    def test_get_schema_unknown_type(self):
        """Test getting schema for unknown message type returns empty dict"""
        schema = MessageValidator.get_schema("unknown_type")
        assert schema == {}

    def test_get_schema_default_is_handshake(self):
        """Test that default schema type is handshake"""
        schema_default = MessageValidator.get_schema()
        schema_explicit = MessageValidator.get_schema("handshake")
        assert schema_default == schema_explicit


@pytest.mark.parametrize("action", ["ping", "login", "subscribe", "echo", "handshake"])
def test_command_actions_constants(action):
    """Test that all valid actions are in COMMAND_ACTIONS"""
    assert action in MessageValidator.COMMAND_ACTIONS


class TestMessageValidatorEdgeCases:
    """Tests for edge cases and boundary conditions"""

    def test_validate_handshake_empty_capabilities_list(self):
        """Test validation with empty capabilities list"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "client_capabilities": [],  # Empty list
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True

    def test_validate_handshake_with_extra_fields(self):
        """Test validation ignores extra fields not in schema"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-123",
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "extra_field": "should be ignored",
            "another_extra": 123,
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True

    def test_validate_handshake_with_unicode_session_id(self):
        """Test validation with unicode characters in session_id"""
        payload = {
            "action": "handshake",
            "session_id": "test-session-üñíçödé",
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True

    def test_validate_handshake_with_very_long_session_id(self):
        """Test validation with very long session_id"""
        payload = {
            "action": "handshake",
            "session_id": "x" * 1000,
            "client_version": "1.0.0",
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True
