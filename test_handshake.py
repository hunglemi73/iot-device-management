import unittest
import json
from unittest.mock import Mock, patch, MagicMock
from utilities import HandshakeValidator, HandshakeConfig, AppLogger
from ws_client import WebSocketManager


class TestHandshakeValidator(unittest.TestCase):
    """Test cases for HandshakeValidator class."""
    
    def test_valid_handshake_payload(self):
        """Test validation of a valid handshake payload."""
        payload = {
            "action": "handshake",
            "clientId": "client-001",
            "token": "test-token",
        }
        is_valid, error_msg = HandshakeValidator.validate(payload)
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")
    
    def test_invalid_action(self):
        """Test validation fails with wrong action."""
        payload = {
            "action": "ping",
            "clientId": "client-001",
            "token": "test-token",
        }
        is_valid, error_msg = HandshakeValidator.validate(payload)
        self.assertFalse(is_valid)
        self.assertIn("Action must be 'handshake'", error_msg)
    
    def test_missing_required_fields(self):
        """Test validation fails with missing fields."""
        payload = {
            "action": "handshake",
            "clientId": "client-001",
        }
        is_valid, error_msg = HandshakeValidator.validate(payload)
        self.assertFalse(is_valid)
        self.assertIn("Missing required fields", error_msg)
        self.assertIn("token", error_msg)


class TestHandshakeConfig(unittest.TestCase):
    """Test cases for HandshakeConfig class."""
    
    def test_default_config(self):
        """Test default handshake configuration."""
        config = HandshakeConfig()
        self.assertTrue(config.auto_send)
        self.assertEqual(config.clientId, "client-001")
        self.assertEqual(config.token, "replace-me")
    
    def test_custom_config(self):
        """Test custom handshake configuration."""
        config = HandshakeConfig(auto_send=False, clientId="my-client", token="my-token")
        self.assertFalse(config.auto_send)
        self.assertEqual(config.clientId, "my-client")
        self.assertEqual(config.token, "my-token")


class TestWebSocketManagerHandshake(unittest.TestCase):
    """Test cases for WebSocketManager handshake functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.mock_logger = Mock(spec=AppLogger)
        self.mock_logger.log = Mock()
        self.ws_manager = WebSocketManager(logger=self.mock_logger)
    
    def test_set_handshake_config(self):
        """Test setting handshake configuration."""
        self.ws_manager.set_handshake_config(
            auto_send=False,
            clientId="test-client",
            token="test-token"
        )
        self.assertIsNotNone(self.ws_manager.handshake_config)
        self.assertFalse(self.ws_manager.handshake_config.auto_send)
        self.assertEqual(self.ws_manager.handshake_config.clientId, "test-client")
        self.assertEqual(self.ws_manager.handshake_config.token, "test-token")
    
    def test_send_handshake_valid(self):
        """Test sending a valid handshake message."""
        self.ws_manager.connected = True
        self.ws_manager.ws_app = Mock()
        
        result = self.ws_manager.send_handshake(clientId="client-001", token="token-123")
        
        self.assertTrue(result)
        self.assertTrue(self.ws_manager.handshake_sent)
        self.mock_logger.log.assert_called()
    
    def test_send_handshake_not_connected(self):
        """Test sending handshake when not connected."""
        self.ws_manager.connected = False
        
        result = self.ws_manager.send_handshake(clientId="client-001", token="token-123")
        
        self.assertTrue(result)  # send_handshake still returns True for validation
        self.mock_logger.log.assert_called()
    
    def test_send_handshake_with_config(self):
        """Test sending handshake using config values."""
        self.ws_manager.connected = True
        self.ws_manager.ws_app = Mock()
        self.ws_manager.set_handshake_config(
            auto_send=True,
            clientId="config-client",
            token="config-token"
        )
        
        result = self.ws_manager.send_handshake()
        
        self.assertTrue(result)
        self.assertTrue(self.ws_manager.handshake_sent)
    
    def test_handshake_sent_flag_reset_on_disconnect(self):
        """Test that handshake_sent flag is reset on disconnect."""
        self.ws_manager.connected = True
        self.ws_manager.ws_app = Mock()
        self.ws_manager.handshake_sent = True
        
        self.ws_manager.disconnect()
        
        self.assertFalse(self.ws_manager.handshake_sent)
    
    def test_on_message_handshake_response(self):
        """Test handling handshake response message."""
        mock_callback = Mock()
        self.ws_manager.on_handshake_response = mock_callback
        
        response = json.dumps({"action": "handshake_response", "status": "success"})
        self.ws_manager._on_message(None, response)
        
        mock_callback.assert_called_once()


class TestHandshakeIntegration(unittest.TestCase):
    """Integration tests for handshake workflow."""
    
    def test_full_handshake_workflow(self):
        """Test complete handshake workflow."""
        mock_logger = Mock(spec=AppLogger)
        mock_logger.log = Mock()
        
        ws_manager = WebSocketManager(logger=mock_logger)
        ws_manager.set_handshake_config(
            auto_send=True,
            clientId="integration-test",
            token="integration-token"
        )
        
        ws_manager.connected = True
        ws_manager.ws_app = Mock()
        
        result = ws_manager.send_handshake()
        
        self.assertTrue(result)
        self.assertTrue(ws_manager.handshake_sent)


if __name__ == "__main__":
    unittest.main()
