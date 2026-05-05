import json
import uuid
from datetime import datetime
from typing import Callable, Optional, Dict, Any

from message_validator import MessageValidator


class HandshakeManager:
    """
    Manages the handshake process with the server.
    
    Handles:
    - Generating handshake messages with client capabilities
    - Validating handshake messages
    - Tracking handshake state
    - Managing session identifiers
    - Parsing server responses
    """

    DEFAULT_CLIENT_VERSION = "1.0.0"
    DEFAULT_CAPABILITIES = ["websocket", "ping", "subscribe", "handshake"]
    HANDSHAKE_TIMEOUT = 30  # seconds

    def __init__(
        self,
        logger,
        on_handshake_complete: Optional[Callable[[bool, str], None]] = None,
    ) -> None:
        """
        Initialize the HandshakeManager.
        
        Args:
            logger: AppLogger instance for logging
            on_handshake_complete: Callback when handshake completes
        """
        self.logger = logger
        self.on_handshake_complete = on_handshake_complete
        self.session_id = None
        self.handshake_complete = False
        self.handshake_accepted = False
        self.server_capabilities = []
        self.validation_enabled = True

    def generate_handshake(
        self,
        client_version: Optional[str] = None,
        capabilities: Optional[list] = None,
        additional_fields: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Generate a handshake message payload.
        
        Args:
            client_version: Client version string (default: DEFAULT_CLIENT_VERSION)
            capabilities: List of client capabilities (default: DEFAULT_CAPABILITIES)
            additional_fields: Additional custom fields to include
            
        Returns:
            Dictionary with handshake payload
        """
        if not self.session_id:
            self.session_id = str(uuid.uuid4())

        if client_version is None:
            client_version = self.DEFAULT_CLIENT_VERSION

        if capabilities is None:
            capabilities = self.DEFAULT_CAPABILITIES.copy()

        payload = {
            "action": "handshake",
            "session_id": self.session_id,
            "client_version": client_version,
            "client_capabilities": capabilities,
            "timestamp": datetime.utcnow().isoformat() + "Z",
        }

        # Add any additional custom fields
        if additional_fields:
            payload.update(additional_fields)

        return payload

    def validate_handshake_message(
        self, payload: Dict[str, Any]
    ) -> tuple[bool, Optional[str]]:
        """
        Validate a handshake message.
        
        Args:
            payload: The handshake payload to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not self.validation_enabled:
            return True, None

        return MessageValidator.validate_handshake(payload)

    def handle_server_response(self, message: str) -> bool:
        """
        Handle a server response to the handshake.
        
        Args:
            message: Raw message from server
            
        Returns:
            True if handshake was accepted, False otherwise
        """
        try:
            payload = json.loads(message)
        except json.JSONDecodeError as exc:
            self.logger.log(f"Handshake: Failed to parse server response: {exc}")
            return False

        # Check if this is a handshake response
        if payload.get("action") != "handshake_response":
            return False

        # Validate response
        if self.validation_enabled:
            is_valid, error_msg = MessageValidator.validate_handshake_response(
                payload
            )
            if not is_valid:
                self.logger.log(
                    f"Handshake: Invalid server response - {error_msg}"
                )
                return False

        # Verify session ID matches
        if payload.get("session_id") != self.session_id:
            self.logger.log(
                f"Handshake: Session ID mismatch. "
                f"Expected {self.session_id}, got {payload.get('session_id')}"
            )
            return False

        # Check status
        status = payload.get("status")
        if status == "accepted":
            self.handshake_accepted = True
            self.handshake_complete = True

            # Extract server capabilities if provided
            if "server_capabilities" in payload:
                self.server_capabilities = payload.get("server_capabilities", [])

            self.logger.log(
                f"Handshake: Accepted with session {self.session_id}. "
                f"Server capabilities: {self.server_capabilities}"
            )

            if self.on_handshake_complete:
                self.on_handshake_complete(True, "Handshake accepted")

            return True
        else:
            self.handshake_complete = True
            reason = payload.get("reason", "Unknown reason")
            self.logger.log(f"Handshake: Rejected - {reason}")

            if self.on_handshake_complete:
                self.on_handshake_complete(False, f"Handshake rejected: {reason}")

            return False

    def reset(self) -> None:
        """Reset handshake state for a new connection."""
        self.session_id = None
        self.handshake_complete = False
        self.handshake_accepted = False
        self.server_capabilities = []
        self.logger.log("Handshake: State reset for new connection")

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current handshake status.
        
        Returns:
            Dictionary with status information
        """
        return {
            "session_id": self.session_id,
            "complete": self.handshake_complete,
            "accepted": self.handshake_accepted,
            "server_capabilities": self.server_capabilities,
        }

    def set_validation_enabled(self, enabled: bool) -> None:
        """
        Enable or disable message validation.
        
        Args:
            enabled: Whether validation should be enabled
        """
        self.validation_enabled = enabled
        self.logger.log(
            f"Handshake: Message validation {'enabled' if enabled else 'disabled'}"
        )
