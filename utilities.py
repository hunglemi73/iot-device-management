from datetime import datetime


DEFAULT_COMMANDS = [
    {
        "name": "Handshake",
        "payload": {
            "action": "handshake",
            "clientId": "client-001",
            "token": "replace-me",
            "version": "1.0",
            "timestamp": "2026-03-27T12:00:00Z",
        },
    },
    {
        "name": "Ping",
        "payload": {
            "action": "ping",
            "timestamp": "2026-03-27T12:00:00Z",
        },
    },
    {
        "name": "Login",
        "payload": {
            "action": "login",
            "username": "demo_user",
            "token": "replace-me",
        },
    },
    {
        "name": "Subscribe",
        "payload": {
            "action": "subscribe",
            "channel": "events",
        },
    },
    {
        "name": "Echo",
        "payload": {
            "action": "echo",
            "message": "hello from tkinter client",
        },
    },
    {
        "name": "HTTP POST sample",
        "payload": {
            "method": "POST",
            "path": "/api/commands",
            "headers": {
                "Content-Type": "application/json",
            },
            "body": {
                "action": "status",
            },
            "timeout": 10,
        },
    },
]


class AppLogger:
    def __init__(self, callback) -> None:
        self.callback = callback

    def log(self, message: str) -> None:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.callback(f"[{timestamp}] {message}\n")


class HandshakeValidator:
    """Validates handshake message structure and required fields."""
    
    REQUIRED_FIELDS = ["action", "clientId", "token"]
    
    @staticmethod
    def validate(payload: dict) -> tuple[bool, str]:
        """
        Validate handshake message.
        
        Args:
            payload: The handshake message payload
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not isinstance(payload, dict):
            return False, "Payload must be a dictionary"
        
        if payload.get("action") != "handshake":
            return False, "Action must be 'handshake'"
        
        missing_fields = [
            field for field in HandshakeValidator.REQUIRED_FIELDS
            if field not in payload or not payload[field]
        ]
        
        if missing_fields:
            return False, f"Missing required fields: {', '.join(missing_fields)}"
        
        return True, ""


class HandshakeConfig:
    """Configuration for handshake behavior."""
    
    def __init__(self, auto_send: bool = True, clientId: str = None, token: str = None):
        """
        Initialize handshake configuration.
        
        Args:
            auto_send: Whether to automatically send handshake after connection
            clientId: Client identifier for handshake
            token: Authentication token for handshake
        """
        self.auto_send = auto_send
        self.clientId = clientId or "client-001"
        self.token = token or "replace-me"
