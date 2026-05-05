import json
from typing import Dict, Any, Optional, List


class MessageValidator:
    """Validates message structures including handshake, commands, and responses."""

    HANDSHAKE_SCHEMA = {
        "action": str,
        "session_id": str,
        "client_version": str,
        "client_capabilities": list,
        "timestamp": str,
    }

    COMMAND_ACTIONS = {"ping", "login", "subscribe", "echo", "handshake"}

    @staticmethod
    def validate_handshake(payload: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate a handshake message structure.
        
        Args:
            payload: The message payload to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(payload, dict):
            return False, "Payload must be a dictionary"

        # Check for required fields
        required_fields = ["action", "session_id", "client_version", "timestamp"]
        for field in required_fields:
            if field not in payload:
                return False, f"Missing required field: {field}"

        # Validate action is 'handshake'
        if payload.get("action") != "handshake":
            return False, "Action must be 'handshake'"

        # Validate field types
        if not isinstance(payload.get("session_id"), str):
            return False, "session_id must be a string"

        if not isinstance(payload.get("client_version"), str):
            return False, "client_version must be a string"

        if not isinstance(payload.get("timestamp"), str):
            return False, "timestamp must be a string"

        # Validate optional capabilities field
        if "client_capabilities" in payload:
            if not isinstance(payload.get("client_capabilities"), list):
                return False, "client_capabilities must be a list"

        return True, None

    @staticmethod
    def validate_handshake_response(
        payload: Dict[str, Any],
    ) -> tuple[bool, Optional[str]]:
        """
        Validate a server handshake response.
        
        Args:
            payload: The response payload to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(payload, dict):
            return False, "Response must be a dictionary"

        # Check for required fields
        if "action" not in payload or payload.get("action") != "handshake_response":
            return False, "Response action must be 'handshake_response'"

        if "session_id" not in payload:
            return False, "Missing session_id in response"

        if "status" not in payload:
            return False, "Missing status in response"

        # Validate status
        valid_statuses = {"accepted", "rejected"}
        if payload.get("status") not in valid_statuses:
            return False, f"Status must be one of {valid_statuses}"

        return True, None

    @staticmethod
    def validate_message(payload: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate a general message structure.
        
        Args:
            payload: The message payload to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(payload, dict):
            return False, "Payload must be a dictionary"

        if "action" not in payload:
            return False, "Missing 'action' field"

        action = payload.get("action")
        if not isinstance(action, str):
            return False, "action must be a string"

        return True, None

    @staticmethod
    def get_schema(message_type: str = "handshake") -> Dict[str, Any]:
        """
        Get the validation schema for a message type.
        
        Args:
            message_type: Type of message (e.g., 'handshake')
            
        Returns:
            Schema dictionary
        """
        schemas = {
            "handshake": MessageValidator.HANDSHAKE_SCHEMA,
        }
        return schemas.get(message_type, {})
