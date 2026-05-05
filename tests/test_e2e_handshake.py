"""
End-to-end integration tests for handshake mechanism

Tests complete scenarios including timeout handling, retry logic,
server errors, and complex interaction patterns.
"""

import pytest
import json
import time
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from handshake import HandshakeManager
from ws_client import WebSocketManager
from message_validator import MessageValidator


class TestE2EHandshakeWithUI:
    """End-to-end tests simulating UI integration"""

    def test_e2e_connect_and_handshake_success(self):
        """Test complete connect and handshake success flow"""
        # Setup
        mock_logger = Mock()
        completion_callback = Mock()
        handshake_manager = HandshakeManager(
            mock_logger,
            on_handshake_complete=completion_callback
        )
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Verify initial state
        assert handshake_manager.session_id is None
        assert ws_manager.connected is False
        
        # Simulate connection and handshake
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Verify handshake was sent
        assert ws_manager.connected is True
        assert mock_ws_app.send.called
        
        # Extract handshake that was sent
        sent_msg = mock_ws_app.send.call_args[0][0]
        handshake_payload = json.loads(sent_msg)
        
        assert handshake_payload["action"] == "handshake"
        assert handshake_manager.session_id is not None
        
        # Simulate server response
        response = {
            "action": "handshake_response",
            "session_id": handshake_manager.session_id,
            "status": "accepted",
            "server_capabilities": ["tcp", "tls"],
        }
        response_msg = json.dumps(response)
        ws_manager._on_message(None, response_msg)
        
        # Verify handshake completed successfully
        assert handshake_manager.handshake_complete is True
        assert handshake_manager.handshake_accepted is True
        assert handshake_manager.server_capabilities == ["tcp", "tls"]
        completion_callback.assert_called_once_with(True, "Handshake accepted")

    def test_e2e_connect_and_handshake_rejection(self):
        """Test handshake rejection flow"""
        mock_logger = Mock()
        completion_callback = Mock()
        handshake_manager = HandshakeManager(
            mock_logger,
            on_handshake_complete=completion_callback
        )
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Simulate connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Simulate rejection response
        response = {
            "action": "handshake_response",
            "session_id": handshake_manager.session_id,
            "status": "rejected",
            "reason": "Incompatible version",
        }
        response_msg = json.dumps(response)
        ws_manager._on_message(None, response_msg)
        
        # Verify handshake was rejected
        assert handshake_manager.handshake_complete is True
        assert handshake_manager.handshake_accepted is False
        completion_callback.assert_called_once()
        args = completion_callback.call_args[0]
        assert args[0] is False
        assert "rejected" in args[1].lower()


class TestE2ETimeoutScenarios:
    """Tests for timeout and delay scenarios"""

    def test_e2e_multiple_handshake_attempts(self):
        """Test multiple handshake attempts with reset"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        session_ids = []
        
        # First connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        payload1 = json.loads(mock_ws_app.send.call_args[0][0])
        session_ids.append(payload1["session_id"])
        
        # Disconnect
        ws_manager._on_close(None, 1000, "Normal")
        handshake_manager.reset()
        
        # Second connection
        mock_ws_app.reset_mock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        payload2 = json.loads(mock_ws_app.send.call_args[0][0])
        session_ids.append(payload2["session_id"])
        
        # Session IDs should be different
        assert session_ids[0] != session_ids[1]
        assert len(set(session_ids)) == 2

    def test_e2e_rapid_disconnect_reconnect(self):
        """Test rapid disconnect and reconnect cycles"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        for i in range(3):
            # Connect
            mock_ws_app = MagicMock()
            ws_manager.ws_app = mock_ws_app
            ws_manager._on_open(None)
            
            assert ws_manager.connected is True
            
            # Disconnect immediately
            ws_manager._on_close(None, 1000, "Normal")
            handshake_manager.reset()
            
            assert ws_manager.connected is False


class TestE2EServerErrorScenarios:
    """Tests for server error and edge case scenarios"""

    def test_e2e_malformed_server_response(self):
        """Test handling of malformed server response"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Send malformed response
        ws_manager._on_message(None, "not json at all {]")
        
        # Should handle gracefully without crash
        assert handshake_manager.handshake_complete is False

    def test_e2e_invalid_json_response(self):
        """Test handling of invalid JSON response"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
        )
        
        # Send invalid JSON
        invalid_responses = [
            '{"incomplete": json',
            '{"unquoted_key": value}',
            'just plain text',
        ]
        
        for response in invalid_responses:
            ws_manager._on_message(None, response)

    def test_e2e_session_id_mismatch(self):
        """Test handling session ID mismatch from server"""
        mock_logger = Mock()
        completion_callback = Mock()
        handshake_manager = HandshakeManager(
            mock_logger,
            on_handshake_complete=completion_callback
        )
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Send response with wrong session ID
        response = {
            "action": "handshake_response",
            "session_id": "wrong-session-id",
            "status": "accepted",
        }
        ws_manager._on_message(None, json.dumps(response))
        
        # Should reject
        assert handshake_manager.handshake_accepted is False
        completion_callback.assert_not_called()

    def test_e2e_missing_response_fields(self):
        """Test handling response with missing fields"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
        )
        
        # Connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Send incomplete response
        incomplete_responses = [
            {"action": "handshake_response"},
            {"session_id": "id", "status": "accepted"},
            {"action": "handshake_response", "session_id": "id"},
        ]
        
        for response in incomplete_responses:
            ws_manager._on_message(None, json.dumps(response))
            assert handshake_manager.handshake_accepted is False


class TestE2EValidationIntegration:
    """Tests for validation layer integration"""

    def test_e2e_validation_enabled_strict_checking(self):
        """Test strict validation enabled"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        handshake_manager.set_validation_enabled(True)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Generate handshake
        payload = handshake_manager.generate_handshake()
        
        # Validate directly
        is_valid, error = MessageValidator.validate_handshake(payload)
        assert is_valid is True

    def test_e2e_validation_disabled_bypass(self):
        """Test validation disabled allows invalid payloads"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        handshake_manager.set_validation_enabled(False)
        
        # Invalid payload should still work with validation disabled
        invalid_payload = {"action": "wrong", "data": "test"}
        is_valid, error = handshake_manager.validate_handshake_message(invalid_payload)
        
        assert is_valid is True
        assert error is None

    def test_e2e_response_validation_success(self):
        """Test response validation on success"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        # Generate handshake
        payload = handshake_manager.generate_handshake()
        session_id = payload["session_id"]
        
        # Create valid response
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
        }
        
        # Validate response directly
        is_valid, error = MessageValidator.validate_handshake_response(response)
        assert is_valid is True


class TestE2EMessageFlow:
    """Tests for complete message flow scenarios"""

    def test_e2e_handshake_then_regular_messages(self):
        """Test sending regular messages after handshake"""
        mock_logger = Mock()
        message_callback = Mock()
        
        handshake_manager = HandshakeManager(mock_logger)
        ws_manager = WebSocketManager(
            mock_logger,
            on_message=message_callback,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Simulate connection and handshake
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Simulate successful handshake response
        session_id = handshake_manager.session_id
        response = {
            "action": "handshake_response",
            "session_id": session_id,
            "status": "accepted",
        }
        ws_manager._on_message(None, json.dumps(response))
        
        # Now send regular messages
        regular_msg1 = json.dumps({"action": "ping", "id": 1})
        regular_msg2 = json.dumps({"action": "data", "value": "test"})
        
        ws_manager._on_message(None, regular_msg1)
        ws_manager._on_message(None, regular_msg2)
        
        # Verify all messages were processed
        assert message_callback.call_count >= 2
        calls = message_callback.call_args_list
        assert regular_msg1 in [call[0][0] for call in calls]
        assert regular_msg2 in [call[0][0] for call in calls]

    def test_e2e_multiple_messages_during_handshake(self):
        """Test handling multiple messages while handshake pending"""
        mock_logger = Mock()
        message_callback = Mock()
        
        handshake_manager = HandshakeManager(mock_logger)
        ws_manager = WebSocketManager(
            mock_logger,
            on_message=message_callback,
            handshake_manager=handshake_manager,
        )
        
        # Connection
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        
        # Receive messages before handshake completes
        messages = [
            json.dumps({"action": "ping"}),
            json.dumps({"action": "data", "val": 1}),
            json.dumps({"action": "subscribe", "channel": "events"}),
        ]
        
        for msg in messages:
            ws_manager._on_message(None, msg)
        
        # All should be received
        assert message_callback.call_count == 3


class TestE2EConfigurationScenarios:
    """Tests for configuration and setup scenarios"""

    def test_e2e_auto_handshake_disabled_then_manual_send(self):
        """Test manual handshake when auto_handshake disabled"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=False,  # Disabled
        )
        
        # Connect
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Auto handshake should not be sent
        ws_manager.ws_app.send.assert_not_called()
        
        # Manually send handshake
        handshake_payload = handshake_manager.generate_handshake()
        is_valid, _ = handshake_manager.validate_handshake_message(handshake_payload)
        assert is_valid is True
        
        ws_manager.send_json(handshake_payload)
        ws_manager.ws_app.send.assert_called_once()

    def test_e2e_custom_handshake_fields(self):
        """Test custom fields in handshake"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        custom_fields = {
            "device_id": "device-001",
            "platform": "linux",
            "environment": "production",
        }
        
        payload = handshake_manager.generate_handshake(
            additional_fields=custom_fields
        )
        
        # Verify custom fields
        for key, value in custom_fields.items():
            assert payload[key] == value
        
        # Verify standard fields still present
        assert payload["action"] == "handshake"
        assert payload["session_id"] is not None

    def test_e2e_different_client_versions(self):
        """Test handshake with different client versions"""
        mock_logger = Mock()
        
        versions = ["0.9.0", "1.0.0", "2.0.0", "3.0.0-beta"]
        
        for version in versions:
            handshake_manager = HandshakeManager(mock_logger)
            payload = handshake_manager.generate_handshake(client_version=version)
            
            assert payload["client_version"] == version
            is_valid, _ = MessageValidator.validate_handshake(payload)
            assert is_valid is True


class TestE2ERecoveryScenarios:
    """Tests for error recovery and resilience"""

    def test_e2e_recovery_from_connection_error(self):
        """Test recovery after connection error"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # First attempt fails
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_error(None, "Connection refused")
        
        # Disconnect
        ws_manager._on_close(None, 1006, "Abnormal closure")
        handshake_manager.reset()
        
        # Second attempt succeeds
        mock_ws_app = MagicMock()
        ws_manager.ws_app = mock_ws_app
        ws_manager._on_open(None)
        
        # Should have sent new handshake
        mock_ws_app.send.assert_called()

    def test_e2e_state_consistency(self):
        """Test state consistency throughout lifecycle"""
        mock_logger = Mock()
        handshake_manager = HandshakeManager(mock_logger)
        
        ws_manager = WebSocketManager(
            mock_logger,
            handshake_manager=handshake_manager,
            auto_handshake=True,
        )
        
        # Check initial state
        status = handshake_manager.get_status()
        assert status["session_id"] is None
        assert status["complete"] is False
        
        # After generation
        payload = handshake_manager.generate_handshake()
        status = handshake_manager.get_status()
        assert status["session_id"] is not None
        assert status["complete"] is False
        
        # After rejection
        response = {
            "action": "handshake_response",
            "session_id": status["session_id"],
            "status": "rejected",
        }
        handshake_manager.handle_server_response(json.dumps(response))
        status = handshake_manager.get_status()
        assert status["complete"] is True
        assert status["accepted"] is False
        
        # After reset
        handshake_manager.reset()
        status = handshake_manager.get_status()
        assert status["session_id"] is None
        assert status["complete"] is False
