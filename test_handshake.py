import unittest
from datetime import datetime
from unittest.mock import Mock, MagicMock, patch, call
from handshake import HandshakeValidator, HandshakeMessageBuilder, HandshakeManager


class TestHandshakeValidator(unittest.TestCase):
    """Test cases for HandshakeValidator"""

    def test_validate_valid_message(self):
        """Test validation of a valid handshake message"""
        message = {
            "action": "handshake",
            "clientId": "test-client",
            "protocolVersion": "1.0",
            "timestamp": "2026-05-05T10:00:00Z"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_validate_valid_message_with_token(self):
        """Test validation of handshake message with token"""
        message = {
            "action": "handshake",
            "clientId": "test-client",
            "protocolVersion": "1.0",
            "timestamp": "2026-05-05T10:00:00Z",
            "token": "auth-token"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertTrue(is_valid)
        self.assertIsNone(error)

    def test_validate_invalid_not_dict(self):
        """Test validation fails for non-dictionary input"""
        is_valid, error = HandshakeValidator.validate("not a dict")
        self.assertFalse(is_valid)
        self.assertIn("dictionary", error)

    def test_validate_missing_action(self):
        """Test validation fails when action is missing"""
        message = {
            "clientId": "test-client",
            "protocolVersion": "1.0"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("action", error)

    def test_validate_missing_clientId(self):
        """Test validation fails when clientId is missing"""
        message = {
            "action": "handshake",
            "protocolVersion": "1.0"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("clientId", error)

    def test_validate_missing_protocolVersion(self):
        """Test validation fails when protocolVersion is missing"""
        message = {
            "action": "handshake",
            "clientId": "test-client"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("protocolVersion", error)

    def test_validate_wrong_action(self):
        """Test validation fails when action is not handshake"""
        message = {
            "action": "login",
            "clientId": "test-client",
            "protocolVersion": "1.0"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("handshake", error)

    def test_validate_empty_clientId(self):
        """Test validation fails when clientId is empty"""
        message = {
            "action": "handshake",
            "clientId": "",
            "protocolVersion": "1.0"
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("clientId", error)

    def test_validate_empty_protocolVersion(self):
        """Test validation fails when protocolVersion is empty"""
        message = {
            "action": "handshake",
            "clientId": "test-client",
            "protocolVersion": ""
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("protocolVersion", error)

    def test_validate_invalid_token_type(self):
        """Test validation fails when token is not a string"""
        message = {
            "action": "handshake",
            "clientId": "test-client",
            "protocolVersion": "1.0",
            "token": 12345
        }
        is_valid, error = HandshakeValidator.validate(message)
        self.assertFalse(is_valid)
        self.assertIn("token", error)


class TestHandshakeMessageBuilder(unittest.TestCase):
    """Test cases for HandshakeMessageBuilder"""

    def test_build_basic_handshake(self):
        """Test building a basic handshake message"""
        message = HandshakeMessageBuilder.build(client_id="test-client")
        
        self.assertEqual(message["action"], "handshake")
        self.assertEqual(message["clientId"], "test-client")
        self.assertEqual(message["protocolVersion"], "1.0")
        self.assertIn("timestamp", message)

    def test_build_with_custom_protocol_version(self):
        """Test building handshake with custom protocol version"""
        message = HandshakeMessageBuilder.build(
            client_id="test-client",
            protocol_version="2.0"
        )
        
        self.assertEqual(message["protocolVersion"], "2.0")

    def test_build_with_token(self):
        """Test building handshake with authentication token"""
        message = HandshakeMessageBuilder.build(
            client_id="test-client",
            token="secret-token"
        )
        
        self.assertEqual(message["token"], "secret-token")

    def test_build_with_custom_timestamp(self):
        """Test building handshake with custom timestamp"""
        custom_timestamp = "2026-05-05T10:00:00Z"
        message = HandshakeMessageBuilder.build(
            client_id="test-client",
            timestamp=custom_timestamp
        )
        
        self.assertEqual(message["timestamp"], custom_timestamp)

    def test_build_with_device_info(self):
        """Test building handshake with device information"""
        device_info = {
            "model": "IoT-Model-X",
            "firmware": "1.2.3"
        }
        message = HandshakeMessageBuilder.build(
            client_id="test-client",
            device_info=device_info
        )
        
        self.assertEqual(message["deviceInfo"], device_info)

    def test_build_auto_generates_timestamp(self):
        """Test that timestamp is auto-generated when not provided"""
        with patch("handshake.datetime") as mock_datetime:
            mock_datetime.utcnow.return_value.isoformat.return_value = "2026-05-05T10:00:00"
            
            message = HandshakeMessageBuilder.build(client_id="test-client")
            
            self.assertIn("timestamp", message)
            self.assertTrue(message["timestamp"].endswith("Z"))

    def test_build_from_config(self):
        """Test building handshake from configuration dictionary"""
        config = {
            "clientId": "config-client",
            "protocolVersion": "1.5",
            "token": "config-token",
            "deviceInfo": {"model": "X1"}
        }
        
        message = HandshakeMessageBuilder.build_from_config(config)
        
        self.assertEqual(message["clientId"], "config-client")
        self.assertEqual(message["protocolVersion"], "1.5")
        self.assertEqual(message["token"], "config-token")
        self.assertEqual(message["deviceInfo"], {"model": "X1"})

    def test_build_from_config_with_missing_fields(self):
        """Test building from config with missing optional fields"""
        config = {"clientId": "minimal-client"}
        
        message = HandshakeMessageBuilder.build_from_config(config)
        
        self.assertEqual(message["clientId"], "minimal-client")
        self.assertEqual(message["protocolVersion"], "1.0")
        self.assertNotIn("token", message)
        self.assertNotIn("deviceInfo", message)


class TestHandshakeManager(unittest.TestCase):
    """Test cases for HandshakeManager"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_logger = Mock()
        self.manager = HandshakeManager(self.mock_logger)

    def test_init(self):
        """Test HandshakeManager initialization"""
        self.assertFalse(self.manager.handshake_sent)
        self.assertFalse(self.manager.handshake_response_received)
        self.assertIsNone(self.manager.last_handshake_config)

    def test_prepare_handshake_success(self):
        """Test successful handshake preparation"""
        success, result = self.manager.prepare_handshake(
            client_id="test-client",
            token="test-token"
        )
        
        self.assertTrue(success)
        self.assertIsInstance(result, dict)
        self.assertEqual(result["action"], "handshake")
        self.assertEqual(result["clientId"], "test-client")
        self.assertEqual(result["token"], "test-token")

    def test_prepare_handshake_stores_config(self):
        """Test that prepare_handshake stores the configuration"""
        self.manager.prepare_handshake(client_id="test-client")
        
        self.assertIsNotNone(self.manager.last_handshake_config)
        self.assertEqual(self.manager.last_handshake_config["clientId"], "test-client")

    def test_prepare_handshake_validation_failure(self):
        """Test handshake preparation with validation failure"""
        # Missing clientId
        success, result = self.manager.prepare_handshake(client_id="")
        
        self.assertFalse(success)
        self.assertIsInstance(result, str)
        self.mock_logger.log.assert_called()

    def test_prepare_handshake_exception_handling(self):
        """Test exception handling in prepare_handshake"""
        # Pass invalid type for clientId to trigger exception
        success, result = self.manager.prepare_handshake(client_id=None)
        
        self.assertFalse(success)
        self.mock_logger.log.assert_called()

    def test_mark_sent(self):
        """Test marking handshake as sent"""
        self.manager.mark_sent()
        
        self.assertTrue(self.manager.handshake_sent)
        self.mock_logger.log.assert_called()

    def test_mark_response_received(self):
        """Test marking handshake response as received"""
        response_msg = '{"status": "ok"}'
        self.manager.mark_response_received(response_msg)
        
        self.assertTrue(self.manager.handshake_response_received)
        self.mock_logger.log.assert_called()

    def test_reset(self):
        """Test resetting handshake state"""
        # Set state
        self.manager.handshake_sent = True
        self.manager.handshake_response_received = True
        self.manager.last_handshake_config = {"test": "config"}
        
        # Reset
        self.manager.reset()
        
        self.assertFalse(self.manager.handshake_sent)
        self.assertFalse(self.manager.handshake_response_received)
        self.assertIsNone(self.manager.last_handshake_config)
        self.mock_logger.log.assert_called()

    def test_multiple_handshake_attempts(self):
        """Test multiple handshake preparation attempts"""
        self.manager.prepare_handshake(client_id="client-1")
        first_config = self.manager.last_handshake_config
        
        self.manager.prepare_handshake(client_id="client-2", token="token-2")
        second_config = self.manager.last_handshake_config
        
        self.assertNotEqual(first_config["clientId"], second_config["clientId"])
        self.assertEqual(second_config["token"], "token-2")


class TestHandshakeIntegration(unittest.TestCase):
    """Integration tests for handshake functionality"""

    def test_full_handshake_workflow(self):
        """Test complete handshake workflow"""
        mock_logger = Mock()
        manager = HandshakeManager(mock_logger)
        
        # Prepare handshake
        success, message = manager.prepare_handshake(
            client_id="integration-test",
            protocol_version="1.0",
            token="test-token",
            device_info={"model": "test"}
        )
        
        self.assertTrue(success)
        
        # Validate message structure
        is_valid, error = HandshakeValidator.validate(message)
        self.assertTrue(is_valid)
        
        # Mark as sent
        manager.mark_sent()
        self.assertTrue(manager.handshake_sent)
        
        # Simulate response
        manager.mark_response_received('{"status": "acknowledged"}')
        self.assertTrue(manager.handshake_response_received)
        
        # Reset for reconnection
        manager.reset()
        self.assertFalse(manager.handshake_sent)

    def test_handshake_with_all_optional_fields(self):
        """Test handshake with all optional fields included"""
        config = {
            "clientId": "full-test",
            "protocolVersion": "1.0",
            "token": "full-token",
            "timestamp": "2026-05-05T10:00:00Z",
            "deviceInfo": {
                "model": "IoT-X",
                "firmware": "2.0.0",
                "platform": "Linux"
            }
        }
        
        message = HandshakeMessageBuilder.build_from_config(config)
        is_valid, error = HandshakeValidator.validate(message)
        
        self.assertTrue(is_valid)
        self.assertEqual(len(message), 6)  # All fields present


if __name__ == "__main__":
    unittest.main()
