"""
Unit tests for handshake.py

Tests the HandshakeManager class including handshake generation,
response handling, state management, and callback execution.
"""

import pytest
import json
import uuid
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handshake import HandshakeManager


class TestHandshakeManagerInitialization:
    """Tests for HandshakeManager initialization"""

    def test_initialization_with_logger(self):
        """Test HandshakeManager initialization with logger"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        assert manager.logger == mock_logger
        assert manager.session_id is None
        assert manager.handshake_complete is False
        assert manager.handshake_accepted is False
        assert manager.server_capabilities == []
        assert manager.validation_enabled is True
        assert manager.on_handshake_complete is None

    def test_initialization_with_callback(self):
        """Test HandshakeManager initialization with callback"""
        mock_logger = Mock()
        mock_callback = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=mock_callback)
        
        assert manager.on_handshake_complete == mock_callback

    def test_default_constants(self):
        """Test default constant values"""
        assert HandshakeManager.DEFAULT_CLIENT_VERSION == "1.0.0"
        assert HandshakeManager.DEFAULT_CAPABILITIES == ["websocket", "ping", "subscribe", "handshake"]
        assert HandshakeManager.HANDSHAKE_TIMEOUT == 30


class TestHandshakeGeneration:
    """Tests for handshake message generation"""

    def test_generate_handshake_with_defaults(self):
        """Test generating handshake with default values"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload = manager.generate_handshake()
        
        assert payload["action"] == "handshake"
        assert isinstance(payload["session_id"], str)
        assert len(payload["session_id"]) > 0
        assert payload["client_version"] == "1.0.0"
        assert payload["client_capabilities"] == ["websocket", "ping", "subscribe", "handshake"]
        assert "timestamp" in payload
        assert payload["timestamp"].endswith("Z")

    def test_generate_handshake_creates_session_id(self):
        """Test that first handshake generation creates session_id"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        assert manager.session_id is None
        payload = manager.generate_handshake()
        assert manager.session_id is not None
        assert payload["session_id"] == manager.session_id

    def test_generate_handshake_reuses_session_id(self):
        """Test that subsequent handshakes reuse the same session_id"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload1 = manager.generate_handshake()
        session_id_1 = payload1["session_id"]
        
        payload2 = manager.generate_handshake()
        session_id_2 = payload2["session_id"]
        
        assert session_id_1 == session_id_2

    def test_generate_handshake_with_custom_version(self):
        """Test generating handshake with custom client version"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload = manager.generate_handshake(client_version="2.5.1")
        
        assert payload["client_version"] == "2.5.1"

    def test_generate_handshake_with_custom_capabilities(self):
        """Test generating handshake with custom capabilities"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        custom_caps = ["custom1", "custom2"]
        payload = manager.generate_handshake(capabilities=custom_caps)
        
        assert payload["client_capabilities"] == custom_caps

    def test_generate_handshake_with_additional_fields(self):
        """Test generating handshake with additional custom fields"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        additional = {"device_id": "device-123", "os": "Linux"}
        payload = manager.generate_handshake(additional_fields=additional)
        
        assert payload["device_id"] == "device-123"
        assert payload["os"] == "Linux"
        assert payload["action"] == "handshake"

    def test_generate_handshake_timestamp_format(self):
        """Test that timestamp is in ISO format with Z suffix"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload = manager.generate_handshake()
        
        # Should parse as ISO datetime
        timestamp_str = payload["timestamp"][:-1]  # Remove 'Z'
        dt = datetime.fromisoformat(timestamp_str)
        assert isinstance(dt, datetime)
        assert payload["timestamp"].endswith("Z")

    def test_generate_handshake_default_capabilities_copy(self):
        """Test that default capabilities list is copied, not referenced"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload1 = manager.generate_handshake()
        payload1["client_capabilities"].append("extra")
        
        payload2 = manager.generate_handshake(capabilities=None)
        
        assert "extra" not in payload2["client_capabilities"]


class TestHandshakeValidation:
    """Tests for handshake message validation"""

    def test_validate_handshake_message_valid(self):
        """Test validation of valid handshake message"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payload = manager.generate_handshake()
        is_valid, error = manager.validate_handshake_message(payload)
        
        assert is_valid is True
        assert error is None

    def test_validate_handshake_message_invalid_when_validation_disabled(self):
        """Test validation returns True when disabled"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        manager.set_validation_enabled(False)
        
        invalid_payload = {"invalid": "payload"}
        is_valid, error = manager.validate_handshake_message(invalid_payload)
        
        assert is_valid is True
        assert error is None

    def test_validate_handshake_message_invalid(self):
        """Test validation of invalid handshake message"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        invalid_payload = {"action": "ping"}  # Wrong action
        is_valid, error = manager.validate_handshake_message(invalid_payload)
        
        assert is_valid is False
        assert error is not None


class TestServerResponseHandling:
    """Tests for handling server responses"""

    def test_handle_server_response_accepted(self):
        """Test handling accepted handshake response"""
        mock_logger = Mock()
        mock_callback = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=mock_callback)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
            "server_capabilities": ["tcp", "udp"],
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is True
        assert manager.handshake_accepted is True
        assert manager.handshake_complete is True
        assert manager.server_capabilities == ["tcp", "udp"]
        mock_callback.assert_called_once_with(True, "Handshake accepted")

    def test_handle_server_response_rejected(self):
        """Test handling rejected handshake response"""
        mock_logger = Mock()
        mock_callback = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=mock_callback)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "rejected",
            "reason": "Invalid version",
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is False
        assert manager.handshake_accepted is False
        assert manager.handshake_complete is True
        mock_callback.assert_called_once()
        assert "rejected" in mock_callback.call_args[0][1].lower()

    def test_handle_server_response_invalid_json(self):
        """Test handling invalid JSON response"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        
        result = manager.handle_server_response("not valid json")
        
        assert result is False
        mock_logger.log.assert_called()
        assert "Failed to parse" in mock_logger.log.call_args[0][0]

    def test_handle_server_response_wrong_action(self):
        """Test handling response with wrong action type"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        
        response = {
            "action": "ping",
            "session_id": manager.session_id,
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is False

    def test_handle_server_response_session_id_mismatch(self):
        """Test handling response with mismatched session ID"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        
        response = {
            "action": "handshake_response",
            "session_id": "different-session-id",
            "status": "accepted",
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is False
        mock_logger.log.assert_called()
        assert "Session ID mismatch" in mock_logger.log.call_args[0][0]

    def test_handle_server_response_no_session_id_generated(self):
        """Test handling response when no handshake was generated"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        response = {
            "action": "handshake_response",
            "session_id": "some-id",
            "status": "accepted",
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is False

    def test_handle_server_response_validation_disabled(self):
        """Test handling response with validation disabled"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        manager.set_validation_enabled(False)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is True


class TestStateManagement:
    """Tests for handshake state management"""

    def test_reset_state(self):
        """Test resetting handshake state"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        # Set some state
        manager.generate_handshake()
        manager.handshake_complete = True
        manager.handshake_accepted = True
        manager.server_capabilities = ["tcp"]
        
        # Reset
        manager.reset()
        
        assert manager.session_id is None
        assert manager.handshake_complete is False
        assert manager.handshake_accepted is False
        assert manager.server_capabilities == []
        mock_logger.log.assert_called()

    def test_get_status_initial(self):
        """Test getting status in initial state"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        status = manager.get_status()
        
        assert status["session_id"] is None
        assert status["complete"] is False
        assert status["accepted"] is False
        assert status["server_capabilities"] == []

    def test_get_status_after_generation(self):
        """Test getting status after handshake generation"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        status = manager.get_status()
        
        assert status["session_id"] == manager.session_id
        assert status["complete"] is False
        assert status["accepted"] is False

    def test_get_status_after_acceptance(self):
        """Test getting status after handshake acceptance"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
            "server_capabilities": ["custom"],
        }
        
        manager.handle_server_response(json.dumps(response))
        status = manager.get_status()
        
        assert status["complete"] is True
        assert status["accepted"] is True
        assert status["server_capabilities"] == ["custom"]


class TestValidationConfiguration:
    """Tests for validation configuration"""

    def test_set_validation_enabled(self):
        """Test enabling validation"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.set_validation_enabled(True)
        
        assert manager.validation_enabled is True
        mock_logger.log.assert_called()
        assert "enabled" in mock_logger.log.call_args[0][0]

    def test_set_validation_disabled(self):
        """Test disabling validation"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.set_validation_enabled(False)
        
        assert manager.validation_enabled is False
        mock_logger.log.assert_called()
        assert "disabled" in mock_logger.log.call_args[0][0]


class TestCallbackExecution:
    """Tests for callback execution"""

    def test_callback_on_accepted_handshake(self):
        """Test callback is executed on accepted handshake"""
        mock_logger = Mock()
        mock_callback = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=mock_callback)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
        }
        
        manager.handle_server_response(json.dumps(response))
        
        mock_callback.assert_called_once()
        args = mock_callback.call_args[0]
        assert args[0] is True  # Accepted flag
        assert "accepted" in args[1].lower()

    def test_callback_on_rejected_handshake(self):
        """Test callback is executed on rejected handshake"""
        mock_logger = Mock()
        mock_callback = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=mock_callback)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "rejected",
            "reason": "Test rejection",
        }
        
        manager.handle_server_response(json.dumps(response))
        
        mock_callback.assert_called_once()
        args = mock_callback.call_args[0]
        assert args[0] is False  # Rejected flag
        assert "rejected" in args[1].lower()

    def test_no_callback_when_none(self):
        """Test no error when callback is None"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger, on_handshake_complete=None)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
        }
        
        # Should not raise exception
        result = manager.handle_server_response(json.dumps(response))
        assert result is True


class TestHandshakeManagerEdgeCases:
    """Tests for edge cases and boundary conditions"""

    def test_multiple_reset_cycles(self):
        """Test multiple reset cycles"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        for _ in range(3):
            manager.generate_handshake()
            old_session_id = manager.session_id
            manager.reset()
            
            manager.generate_handshake()
            new_session_id = manager.session_id
            
            assert old_session_id != new_session_id

    def test_handle_response_with_extra_fields(self):
        """Test handling response with extra fields"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
            "extra_field": "should be ignored",
            "server_capabilities": ["tcp"],
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is True

    def test_generate_handshake_multiple_times_same_session(self):
        """Test generating multiple handshakes maintains same session"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        payloads = []
        for _ in range(5):
            payload = manager.generate_handshake()
            payloads.append(payload)
        
        # All should have same session_id
        session_ids = [p["session_id"] for p in payloads]
        assert len(set(session_ids)) == 1

    def test_server_capabilities_empty_list(self):
        """Test handling response with empty server capabilities"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        manager.generate_handshake()
        session_id = manager.session_id
        
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
            "server_capabilities": [],
        }
        
        result = manager.handle_server_response(json.dumps(response))
        
        assert result is True
        assert manager.server_capabilities == []
