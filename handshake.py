import json
from typing import Dict, Any, Optional
from datetime import datetime


class HandshakeValidator:
    """Validates handshake messages before sending."""

    REQUIRED_FIELDS = ["action", "clientId", "protocolVersion"]
    OPTIONAL_FIELDS = ["token", "timestamp", "deviceInfo"]

    @staticmethod
    def validate(message: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate a handshake message.
        
        Args:
            message: The message dictionary to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(message, dict):
            return False, "Message must be a dictionary"

        # Check required fields
        for field in HandshakeValidator.REQUIRED_FIELDS:
            if field not in message:
                return False, f"Missing required field: {field}"

        # Validate action is handshake
        if message.get("action") != "handshake":
            return False, "Action must be 'handshake'"

        # Validate clientId is not empty
        if not message.get("clientId"):
            return False, "clientId cannot be empty"

        # Validate protocolVersion format
        protocol_version = message.get("protocolVersion")
        if not isinstance(protocol_version, str) or not protocol_version:
            return False, "protocolVersion must be a non-empty string"

        # Validate token format if provided
        if "token" in message and not isinstance(message.get("token"), str):
            return False, "token must be a string"

        return True, None


class HandshakeMessageBuilder:
    """Builds handshake messages with dynamic field support."""

    DEFAULT_PROTOCOL_VERSION = "1.0"

    @staticmethod
    def build(
        client_id: str,
        protocol_version: Optional[str] = None,
        token: Optional[str] = None,
        timestamp: Optional[str] = None,
        device_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Build a handshake message with configurable fields.

        Args:
            client_id: Unique client identifier
            protocol_version: Protocol version (default: 1.0)
            token: Authentication token (optional)
            timestamp: ISO format timestamp (auto-generated if not provided)
            device_info: Additional device information (optional)

        Returns:
            Handshake message dictionary
        """
        if protocol_version is None:
            protocol_version = HandshakeMessageBuilder.DEFAULT_PROTOCOL_VERSION

        if timestamp is None:
            timestamp = datetime.utcnow().isoformat() + "Z"

        message = {
            "action": "handshake",
            "clientId": client_id,
            "protocolVersion": protocol_version,
            "timestamp": timestamp,
        }

        if token:
            message["token"] = token

        if device_info:
            message["deviceInfo"] = device_info

        return message

    @staticmethod
    def build_from_config(config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Build a handshake message from a configuration dictionary.

        Args:
            config: Configuration dictionary with fields matching build() parameters

        Returns:
            Handshake message dictionary
        """
        return HandshakeMessageBuilder.build(
            client_id=config.get("clientId"),
            protocol_version=config.get("protocolVersion"),
            token=config.get("token"),
            timestamp=config.get("timestamp"),
            device_info=config.get("deviceInfo"),
        )


class HandshakeManager:
    """Manages handshake communication with the server."""

    def __init__(self, logger):
        """Initialize HandshakeManager with a logger."""
        self.logger = logger
        self.handshake_sent = False
        self.handshake_response_received = False
        self.last_handshake_config = None

    def prepare_handshake(self, client_id: str, **kwargs) -> tuple[bool, Optional[Dict[str, Any]]]:
        """
        Prepare a handshake message for sending.

        Args:
            client_id: Unique client identifier
            **kwargs: Additional handshake configuration parameters

        Returns:
            Tuple of (success, message_dict or error_message)
        """
        try:
            message = HandshakeMessageBuilder.build(
                client_id=client_id,
                protocol_version=kwargs.get("protocol_version"),
                token=kwargs.get("token"),
                timestamp=kwargs.get("timestamp"),
                device_info=kwargs.get("device_info"),
            )

            is_valid, error = HandshakeValidator.validate(message)
            if not is_valid:
                self.logger.log(f"Handshake validation failed: {error}")
                return False, error

            self.last_handshake_config = message
            return True, message

        except Exception as exc:
            error_msg = f"Error preparing handshake: {exc}"
            self.logger.log(error_msg)
            return False, error_msg

    def mark_sent(self) -> None:
        """Mark that handshake has been sent."""
        self.handshake_sent = True
        self.logger.log("Handshake message sent to server")

    def mark_response_received(self, response: str) -> None:
        """Mark that handshake response has been received from server."""
        self.handshake_response_received = True
        self.logger.log(f"Handshake response received: {response}")

    def reset(self) -> None:
        """Reset handshake state."""
        self.handshake_sent = False
        self.handshake_response_received = False
        self.last_handshake_config = None
        self.logger.log("Handshake state reset")
