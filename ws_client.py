import json
import threading
from typing import Callable, Optional

from websocket import WebSocketApp
from utilities import HandshakeValidator


class WebSocketManager:
    def __init__(
        self,
        logger,
        on_message: Optional[Callable[[str], None]] = None,
        on_status_change: Optional[Callable[[bool], None]] = None,
        on_handshake_response: Optional[Callable[[dict], None]] = None,
    ) -> None:
        self.logger = logger
        self.on_message = on_message
        self.on_status_change = on_status_change
        self.on_handshake_response = on_handshake_response
        self.ws_app = None
        self.ws_thread = None
        self.connected = False
        self.handshake_config = None
        self.handshake_sent = False

    def set_handshake_config(self, auto_send: bool = True, clientId: str = None, token: str = None) -> None:
        """
        Configure handshake behavior.
        
        Args:
            auto_send: Whether to automatically send handshake after connection
            clientId: Client identifier for handshake
            token: Authentication token for handshake
        """
        from utilities import HandshakeConfig
        self.handshake_config = HandshakeConfig(auto_send=auto_send, clientId=clientId, token=token)
        self.logger.log(f"Handshake config set: auto_send={auto_send}, clientId={clientId}")

    def connect(self, ws_url: str) -> None:
        if self.connected:
            self.logger.log("WebSocket is already connected.")
            return

        if not ws_url:
            self.logger.log("WebSocket URL is empty.")
            return

        self.logger.log(f"Connecting to WebSocket: {ws_url}")
        self.handshake_sent = False

        def run_ws() -> None:
            self.ws_app = WebSocketApp(
                ws_url,
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
            )
            try:
                self.ws_app.run_forever()
            except Exception as exc:
                self.logger.log(f"WebSocket run_forever exception: {exc}")

        self.ws_thread = threading.Thread(target=run_ws, daemon=True)
        self.ws_thread.start()

    def disconnect(self) -> None:
        if self.ws_app is None:
            self.logger.log("No active WebSocket connection.")
            return

        self.logger.log("Disconnecting WebSocket...")
        self.handshake_sent = False
        try:
            self.ws_app.close()
        except Exception as exc:
            self.logger.log(f"Disconnect error: {exc}")

    def send_json(self, payload: dict) -> None:
        if not self.connected or self.ws_app is None:
            self.logger.log("Cannot send via WebSocket: not connected.")
            return

        try:
            raw_payload = json.dumps(payload)
            self.ws_app.send(raw_payload)
            self.logger.log(f"Sent WebSocket message: {raw_payload}")
        except Exception as exc:
            self.logger.log(f"WebSocket send error: {exc}")

    def send_handshake(self, clientId: str = None, token: str = None) -> bool:
        """
        Send a handshake message to establish communication contract.
        
        Args:
            clientId: Client identifier
            token: Authentication token
            
        Returns:
            True if handshake was sent, False otherwise
        """
        # Use provided values or fall back to config
        clientId = clientId or (self.handshake_config.clientId if self.handshake_config else "client-001")
        token = token or (self.handshake_config.token if self.handshake_config else "replace-me")
        
        handshake_payload = {
            "action": "handshake",
            "clientId": clientId,
            "token": token,
            "version": "1.0",
        }
        
        # Validate handshake
        is_valid, error_msg = HandshakeValidator.validate(handshake_payload)
        if not is_valid:
            self.logger.log(f"Handshake validation failed: {error_msg}")
            return False
        
        self.logger.log(f"Handshake validation passed. Sending handshake for clientId: {clientId}")
        self.send_json(handshake_payload)
        self.handshake_sent = True
        return True

    def _set_connected(self, value: bool) -> None:
        self.connected = value
        if self.on_status_change:
            self.on_status_change(value)

    def _on_open(self, _ws) -> None:
        self._set_connected(True)
        self.logger.log("WebSocket connected.")
        
        # Auto-send handshake if configured
        if self.handshake_config and self.handshake_config.auto_send and not self.handshake_sent:
            self.logger.log("Auto-sending handshake message...")
            self.send_handshake()

    def _on_message(self, _ws, message: str) -> None:
        # Check if this is a handshake response
        try:
            data = json.loads(message)
            if data.get("action") == "handshake_response":
                self.logger.log(f"Handshake response received: {message}")
                if self.on_handshake_response:
                    self.on_handshake_response(data)
                return
        except (json.JSONDecodeError, AttributeError):
            pass
        
        # Handle regular messages
        if self.on_message:
            self.on_message(message)
        else:
            self.logger.log(f"WebSocket received: {message}")

    def _on_error(self, _ws, error) -> None:
        self.logger.log(f"WebSocket error: {error}")

    def _on_close(self, _ws, close_status_code, close_msg) -> None:
        self._set_connected(False)
        self.handshake_sent = False
        self.logger.log(f"WebSocket closed. code={close_status_code}, message={close_msg}")
