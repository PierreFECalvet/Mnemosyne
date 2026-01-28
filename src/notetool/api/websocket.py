""" WebSocket handlers for real-time communication."""

import asyncio
import base64
import json
import logging
from datetime import datetime
from typing import Optional

from fastapi import WebSocket, WebSocketDisconnect

from ..config import settings
from ..models.schemas import MessageType
from ..services.audio_processor import AudioProcessor
from ..services.llm_service import llm_service
from ..services.stt_service import stt_service

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manage WebSocket connections."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"New WebSocket connection. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def send_message(self, websocket: WebSocket, message: dict):
        """Send a message to a specific client."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending message: {e}")

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting: {e}")


manager = ConnectionManager()


class NoteSession:
    """Session for managing a note-taking session."""

    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.audio_processor = AudioProcessor()
        self.current_text = ""
        self.text_history: list[str] = []
        self.is_recording = False

    async def send_status(self, status: str, details: str = ""):
        """Send a status update to the client."""
        await manager.send_message(
            self.websocket,
            {
                "type": "status",
                "data": {"status": status, "details": details},
            },
        )

    async def send_chat(self, msg_type: MessageType, content: str):
        """Send a chat message to the client."""
        await manager.send_message(
            self.websocket,
            {
                "type": "chat",
                "data": {
                    "type": msg_type.value,
                    "content": content,
                    "timestamp": datetime.now().isoformat(),
                },
            },
        )

    async def send_transcription(self, text: str, is_final: bool = True):
        """Send transcription result to the client."""
        await manager.send_message(
            self.websocket,
            {
                "type": "transcription",
                "data": {"text": text, "is_final": is_final},
            },
        )

    async def send_correction(self, original: str, corrected: str):
        """Send a text correction to the client."""
        await manager.send_message(
            self.websocket,
            {
                "type": "correction",
                "data": {"original": original, "corrected": corrected},
            },
        )

    async def send_error(self, error: str):
        """Send an error message to the client."""
        await manager.send_message(
            self.websocket,
            {"type": "error", "data": {"message": error}},
        )

    def save_text_state(self):
        """Save current text state for undo."""
        self.text_history.append(self.current_text)
        # Keep last 10 states
        if len(self.text_history) > 10:
            self.text_history.pop(0)

    def undo(self) -> Optional[str]:
        """Undo last text modification."""
        if self.text_history:
            self.current_text = self.text_history.pop()
            return self.current_text
        return None

    async def process_audio(self, audio_data: bytes):
        """Process incoming audio data."""
        self.audio_processor.add_chunk(audio_data)

        # Check if we have enough audio to transcribe
        if self.audio_processor.get_buffer_duration_ms() >= settings.chunk_duration_ms:
            await self.transcribe_buffer()

    async def transcribe_buffer(self):
        """Transcribe the audio buffer."""
        audio = self.audio_processor.get_audio_data()
        if audio is None or len(audio) == 0:
            return

        # Check for silence
        if self.audio_processor.is_silence(audio):
            logger.debug("Silence detected, skipping transcription")
            return

        await self.send_status("transcribing", "Transcription en cours...")

        try:
            # Run transcription in thread pool to not block
            loop = asyncio.get_event_loop()
            text = await loop.run_in_executor(None, stt_service.transcribe, audio)

            if text.strip():
                self.save_text_state()
                self.current_text += (" " if self.current_text else "") + text
                await self.send_transcription(text)
                await self.send_status("ready", "Prêt")

        except Exception as e:
            logger.error(f"Transcription error: {e}")
            await self.send_error(f"Erreur de transcription: {e}")
            await self.send_status("error", str(e))

    async def handle_command(self, command: str, args: str = ""):
        """Handle a chat command."""
        command = command.lower().strip()

        if command == "/help":
            await self.send_chat(MessageType.ASSISTANT, llm_service.get_help())

        elif command == "/review":
            if not self.current_text:
                await self.send_chat(MessageType.ASSISTANT, "Aucun texte à réviser.")
                return

            await self.send_status("processing", "Révision en cours...")
            await self.send_chat(MessageType.SYSTEM, "Révision du texte en cours...")

            try:
                corrected = await llm_service.review_text(self.current_text)
                self.save_text_state()
                original = self.current_text
                self.current_text = corrected
                await self.send_correction(original, corrected)
                await self.send_chat(MessageType.ASSISTANT, "Texte corrigé avec succès.")
                await self.send_status("ready", "Prêt")
            except Exception as e:
                await self.send_error(f"Erreur lors de la révision: {e}")
                await self.send_status("error", str(e))

        elif command == "/correct":
            if not args:
                await self.send_chat(
                    MessageType.ASSISTANT,
                    "Usage: /correct [mot] - Spécifiez le mot à corriger.",
                )
                return

            await self.send_status("processing", "Correction en cours...")

            try:
                correction = await llm_service.correct_word(args, self.current_text)
                await self.send_chat(MessageType.ASSISTANT, correction)
                await self.send_status("ready", "Prêt")
            except Exception as e:
                await self.send_error(f"Erreur lors de la correction: {e}")
                await self.send_status("error", str(e))

        elif command == "/context":
            if not args:
                await self.send_chat(
                    MessageType.ASSISTANT,
                    "Usage: /context [info] - Ajoutez du contexte pour améliorer la transcription.",
                )
                return

            llm_service.add_context(args)
            await self.send_chat(
                MessageType.ASSISTANT,
                f"Contexte ajouté: {args}",
            )

        elif command == "/style":
            if not self.current_text:
                await self.send_chat(MessageType.ASSISTANT, "Aucun texte à améliorer.")
                return

            await self.send_status("processing", "Amélioration du style...")
            await self.send_chat(MessageType.SYSTEM, "Amélioration du style en cours...")

            try:
                improved = await llm_service.improve_style(self.current_text)
                self.save_text_state()
                original = self.current_text
                self.current_text = improved
                await self.send_correction(original, improved)
                await self.send_chat(MessageType.ASSISTANT, "Style amélioré.")
                await self.send_status("ready", "Prêt")
            except Exception as e:
                await self.send_error(f"Erreur lors de l'amélioration: {e}")
                await self.send_status("error", str(e))

        elif command == "/undo":
            previous = self.undo()
            if previous is not None:
                await self.send_correction(self.current_text, previous)
                await self.send_chat(MessageType.ASSISTANT, "Modification annulée.")
            else:
                await self.send_chat(
                    MessageType.ASSISTANT,
                    "Rien à annuler.",
                )

        else:
            # Treat as a general question to the LLM
            await self.send_status("processing", "Réflexion...")

            try:
                response = await llm_service.complete(command)
                await self.send_chat(MessageType.ASSISTANT, response)
                await self.send_status("ready", "Prêt")
            except Exception as e:
                await self.send_error(f"Erreur: {e}")
                await self.send_status("error", str(e))


async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint handler."""
    await manager.connect(websocket)
    session = NoteSession(websocket)

    # Send welcome message
    await session.send_chat(
        MessageType.SYSTEM,
        "Bienvenue! Tapez /help pour voir les commandes disponibles.",
    )
    await session.send_status("ready", "Prêt à enregistrer")

    try:
        while True:
            # Receive message
            data = await websocket.receive()

            if "text" in data:
                # JSON message (commands, control)
                try:
                    message = json.loads(data["text"])
                    msg_type = message.get("type")

                    if msg_type == "command":
                        cmd = message.get("data", {}).get("command", "")
                        args = message.get("data", {}).get("args", "")
                        await session.handle_command(cmd, args)

                    elif msg_type == "chat":
                        # User message - could be a command or question
                        content = message.get("data", {}).get("content", "")
                        if content.startswith("/"):
                            parts = content.split(" ", 1)
                            cmd = parts[0]
                            args = parts[1] if len(parts) > 1 else ""
                            await session.handle_command(cmd, args)
                        else:
                            await session.handle_command(content)

                    elif msg_type == "control":
                        action = message.get("data", {}).get("action")
                        if action == "start_recording":
                            session.is_recording = True
                            await session.send_status("recording", "Enregistrement...")
                        elif action == "stop_recording":
                            session.is_recording = False
                            # Transcribe any remaining audio
                            await session.transcribe_buffer()
                            await session.send_status("ready", "Prêt")
                        elif action == "get_text":
                            await manager.send_message(
                                websocket,
                                {
                                    "type": "full_text",
                                    "data": {"text": session.current_text},
                                },
                            )
                        elif action == "set_text":
                            session.save_text_state()
                            session.current_text = message.get("data", {}).get(
                                "text", ""
                            )

                except json.JSONDecodeError:
                    logger.warning("Received invalid JSON")

            elif "bytes" in data:
                # Binary audio data
                if session.is_recording:
                    await session.process_audio(data["bytes"])

    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        manager.disconnect(websocket)
