"""
Integration tests for WebSocket client and handshake integration

Tests the interaction between WebSocketManager and HandshakeManager,
including connection lifecycle, handshake flow, and message handling.
"""

import pytest
import json
import threading
import time
from unittest.mock import Mock, patch, MagicMock, call

# Add parent directory to path for imports
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ws_client import WebSocketManager
from handshake import HandshakeManager


class TestWebSocketConnectionLifecycle:
    """Tests for WebSocket connection lifecycle with handshake"""

    def test_ws_manager_initialization(self):
        """Test WebSocketManager initialization"""
        mock_logger = Mock()
        mock_handshake = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
            auto_handshake=True,
        )
        
        assert manager.logger == mock_logger
        assert manager.handshake_manager == mock_handshake
        assert manager.auto_handshake is True
        assert manager.connected is False

    def test_ws_manager_connect_empty_url(self):
        """Test connect with empty URL"""
        mock_logger = Mock()
        manager = WebSocketManager(logger=mock_logger)
        
        manager.connect("")
        
        mock_logger.log.assert_called()
        assert "URL is empty" in mock_logger.log.call_args[0][0]

    def test_ws_manager_already_connected(self):
        """Test connect when already connected"""
        mock_logger = Mock()
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = True
        
        manager.connect("ws://localhost:8765")
        
        mock_logger.log.assert_called()
        assert "already connected" in mock_logger.log.call_args[0][0].lower()

    def test_ws_manager_disconnect_no_connection(self):
        """Test disconnect when no connection exists"""
        mock_logger = Mock()
        manager = WebSocketManager(logger=mock_logger)
        
        manager.disconnect()
        
        mock_logger.log.assert_called()
        assert "No active" in mock_logger.log.call_args[0][0]

    def test_ws_manager_send_json_not_connected(self):
        """Test send_json when not connected"""
        mock_logger = Mock()
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = False
        
        manager.send_json({"action": "ping"})
        
        mock_logger.log.assert_called()
        assert "not connected" in mock_logger.log.call_args[0][0].lower()

    def test_ws_manager_on_error(self):
        """Test error handling"""
        mock_logger = Mock()
        manager = WebSocketManager(logger=mock_logger)
        
        manager._on_error(None, "Test error message")
        
        mock_logger.log.assert_called()
        assert "error" in mock_logger.log.call_args[0][0].lower()

    def test_ws_manager_set_connected_true(self):
        """Test setting connected status to True"""
        mock_logger = Mock()
        mock_status_callback = Mock()
        manager = WebSocketManager(
            logger=mock_logger,
            on_status_change=mock_status_callback,
        )
        
        manager._set_connected(True)
        
        assert manager.connected is True
        mock_status_callback.assert_called_once_with(True)

    def test_ws_manager_set_connected_false(self):
        """Test setting connected status to False"""
        mock_logger = Mock()
        mock_status_callback = Mock()
        manager = WebSocketManager(
            logger=mock_logger,
            on_status_change=mock_status_callback,
        )
        manager.connected = True
        
        manager._set_connected(False)
        
        assert manager.connected is False
        mock_status_callback.assert_called_once_with(False)


class TestHandshakeSendingOnConnection:
    """Tests for automatic handshake sending on connection"""

    @patch("ws_client.WebSocketApp")
    def test_send_handshake_on_open_with_auto_handshake(self, mock_ws_app_class):
        """Test handshake is sent on open when auto_handshake is True"""
        mock_logger = Mock()
        mock_handshake = Mock()
        mock_handshake.generate_handshake.return_value = {
            "action": "handshake",
            "session_id": "test-123",
            "client_version": "1.0.0",
            "client_capabilities": ["websocket"],
            "timestamp": "2026-03-27T12:00:00Z",
        }
        mock_handshake.validate_handshake_message.return_value = (True, None)
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
            auto_handshake=True,
        )
        
        # Mock the WebSocketApp instance
        mock_ws_instance = MagicMock()
        mock_ws_app_class.return_value = mock_ws_instance
        manager.ws_app = mock_ws_instance
        
        manager._on_open(None)
        
        assert manager.connected is True
        mock_handshake.generate_handshake.assert_called_once()
        mock_ws_instance.send.assert_called_once()

    def test_no_handshake_when_auto_handshake_disabled(self):
        """Test handshake is not sent when auto_handshake is False"""
        mock_logger = Mock()
        mock_handshake = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
            auto_handshake=False,
        )
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        manager._on_open(None)
        
        mock_handshake.generate_handshake.assert_not_called()
        mock_ws_instance.send.assert_not_called()

    def test_no_handshake_when_no_manager(self):
        """Test no handshake sent when no handshake manager"""
        mock_logger = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=None,
            auto_handshake=True,
        )
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        # Should not raise exception
        manager._on_open(None)
        
        assert manager.connected is True
        mock_ws_instance.send.assert_not_called()

    def test_handshake_validation_failure_on_open(self):
        """Test handshake not sent if validation fails"""
        mock_logger = Mock()
        mock_handshake = Mock()
        mock_handshake.generate_handshake.return_value = {"invalid": "payload"}
        mock_handshake.validate_handshake_message.return_value = (False, "Invalid payload")
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
            auto_handshake=True,
        )
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        manager._on_open(None)
        
        mock_logger.log.assert_called()
        assert "validation failed" in mock_logger.log.call_args_list[1][0][0].lower()
        mock_ws_instance.send.assert_not_called()


class TestHandshakeResetOnDisconnect:
    """Tests for handshake reset on disconnect"""

    def test_handshake_reset_on_disconnect(self):
        """Test handshake state is reset on disconnect"""
        mock_logger = Mock()
        mock_handshake = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
        )
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        manager.disconnect()
        
        mock_handshake.reset.assert_called_once()

    def test_no_reset_when_no_manager(self):
        """Test no error when no handshake manager on disconnect"""
        mock_logger = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=None,
        )
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        # Should not raise exception
        manager.disconnect()


class TestMessageReceival:
    """Tests for message receipt and handshake response handling"""

    def test_on_message_with_handshake_response(self):
        """Test _on_message handles handshake response"""
        mock_logger = Mock()
        mock_handshake = Mock()
        mock_handshake.handshake_complete = False
        mock_handshake.handle_server_response.return_value = True
        mock_message_callback = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_message=mock_message_callback,
            handshake_manager=mock_handshake,
        )
        
        response_msg = json.dumps({
            "action": "handshake_response",
            "session_id": "test-123",
            "status": "accepted",
        })
        
        manager._on_message(None, response_msg)
        
        mock_handshake.handle_server_response.assert_called_once()
        mock_message_callback.assert_called_once_with(response_msg)

    def test_on_message_regular_message_after_handshake(self):
        """Test regular message is passed through after handshake"""
        mock_logger = Mock()
        mock_handshake = Mock()
        mock_handshake.handshake_complete = True
        mock_message_callback = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_message=mock_message_callback,
            handshake_manager=mock_handshake,
        )
        
        regular_msg = json.dumps({"action": "ping", "data": "test"})
        
        manager._on_message(None, regular_msg)
        
        mock_message_callback.assert_called_once_with(regular_msg)

    def test_on_message_no_callback(self):
        """Test _on_message logs message when no callback"""
        mock_logger = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_message=None,
        )
        
        msg = json.dumps({"action": "ping"})
        
        manager._on_message(None, msg)
        
        mock_logger.log.assert_called()
        assert "received" in mock_logger.log.call_args[0][0].lower()

    def test_on_message_invalid_json(self):
        """Test _on_message handles invalid JSON gracefully"""
        mock_logger = Mock()
        mock_message_callback = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_message=mock_message_callback,
        )
        
        manager._on_message(None, "not valid json")
        
        # Should still call callback
        mock_message_callback.assert_called_once_with("not valid json")

    def test_on_close(self):
        """Test _on_close handler"""
        mock_logger = Mock()
        mock_status_callback = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_status_change=mock_status_callback,
        )
        manager.connected = True
        
        manager._on_close(None, 1000, "Normal closure")
        
        assert manager.connected is False
        mock_status_callback.assert_called_with(False)
        mock_logger.log.assert_called()


class TestSendJsonIntegration:
    """Tests for sending JSON messages"""

    def test_send_json_connected(self):
        """Test sending JSON when connected"""
        mock_logger = Mock()
        
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = True
        
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        
        payload = {"action": "ping", "data": "test"}
        manager.send_json(payload)
        
        expected_json = json.dumps(payload)
        mock_ws_instance.send.assert_called_once_with(expected_json)

    def test_send_json_with_exception(self):
        """Test send_json handles exceptions"""
        mock_logger = Mock()
        
        manager = WebSocketManager(logger=mock_logger)
        manager.connected = True
        
        mock_ws_instance = MagicMock()
        mock_ws_instance.send.side_effect = Exception("Send failed")
        manager.ws_app = mock_ws_instance
        
        manager.send_json({"action": "ping"})
        
        mock_logger.log.assert_called()
        assert "error" in mock_logger.log.call_args[0][0].lower()


class TestWebSocketIntegrationEdgeCases:
    """Tests for edge cases in WebSocket integration"""

    def test_multiple_connection_attempts(self):
        """Test multiple connection attempts"""
        mock_logger = Mock()
        
        manager = WebSocketManager(logger=mock_logger)
        
        # Set connected flag to simulate active connection
        manager.connected = True
        
        # Try to connect while already connected
        manager.connect("ws://localhost:8765")
        
        # Should warn about already connected
        calls = mock_logger.log.call_args_list
        assert len(calls) > 0
        assert any("already connected" in call[0][0].lower() for call in calls)

    def test_message_after_disconnect(self):
        """Test sending message after disconnect"""
        mock_logger = Mock()
        mock_handshake = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
        )
        manager.connected = False
        manager.ws_app = None
        
        manager.send_json({"action": "ping"})
        
        mock_logger.log.assert_called()
        assert "not connected" in mock_logger.log.call_args[0][0].lower()

    def test_handshake_response_no_manager(self):
        """Test receiving handshake response without manager"""
        mock_logger = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=None,
        )
        
        response = json.dumps({
            "action": "handshake_response",
            "session_id": "test-123",
            "status": "accepted",
        })
        
        # Should not raise exception
        manager._on_message(None, response)

    def test_disconnect_with_exception(self):
        """Test disconnect handles exceptions gracefully"""
        mock_logger = Mock()
        
        manager = WebSocketManager(logger=mock_logger)
        
        mock_ws_instance = MagicMock()
        mock_ws_instance.close.side_effect = Exception("Close failed")
        manager.ws_app = mock_ws_instance
        
        manager.disconnect()
        
        mock_logger.log.assert_called()
        assert "error" in mock_logger.log.call_args_list[-1][0][0].lower()


class TestWebSocketHandshakeFlow:
    """Tests for complete WebSocket handshake flow"""

    def test_complete_successful_handshake_flow(self):
        """Test complete successful handshake flow"""
        mock_logger = Mock()
        mock_handshake = MagicMock()
        mock_handshake.handshake_complete = False
        mock_handshake.generate_handshake.return_value = {
            "action": "handshake",
            "session_id": "test-123",
        }
        mock_handshake.validate_handshake_message.return_value = (True, None)
        mock_handshake.handle_server_response.return_value = True
        
        mock_on_complete = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            handshake_manager=mock_handshake,
            auto_handshake=True,
        )
        
        # Simulate connection
        mock_ws_instance = MagicMock()
        manager.ws_app = mock_ws_instance
        manager._on_open(None)
        
        # Simulate server response
        manager.handshake_manager.handshake_complete = True
        response = json.dumps({
            "action": "handshake_response",
            "session_id": "test-123",
            "status": "accepted",
        })
        manager._on_message(None, response)
        
        # Verify handshake was initiated
        mock_handshake.generate_handshake.assert_called()
        mock_ws_instance.send.assert_called()

    def test_handshake_response_without_handshake_sent(self):
        """Test receiving handshake response without sending request"""
        mock_logger = Mock()
        
        manager = WebSocketManager(logger=mock_logger)
        
        response = json.dumps({
            "action": "handshake_response",
            "session_id": "unknown",
            "status": "accepted",
        })
        
        # Should handle gracefully
        manager._on_message(None, response)
        
        mock_logger.log.assert_called()

    def test_interleaved_messages_during_handshake(self):
        """Test receiving regular messages while handshake pending"""
        mock_logger = Mock()
        mock_handshake = Mock()
        mock_handshake.handshake_complete = False
        mock_handshake.handle_server_response.return_value = False
        mock_callback = Mock()
        
        manager = WebSocketManager(
            logger=mock_logger,
            on_message=mock_callback,
            handshake_manager=mock_handshake,
        )
        
        msg1 = json.dumps({"action": "ping"})
        manager._on_message(None, msg1)
        
        # Should still call the regular message callback
        mock_callback.assert_called_with(msg1)
