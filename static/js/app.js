/**
 * Main application module 
 */

class App {
    constructor() {
        this.isInitialized = false;
    }

    /**
     * Initialize the application
     */
    async init() {
        console.log('Initializing NoteTool...');

        // Setup WebSocket handlers
        this._setupWebSocketHandlers();

        // Connect to WebSocket
        wsClient.connect();

        // Setup UI handlers
        this._setupUIHandlers();

        // Check LLM status
        this._checkLLMStatus();

        this.isInitialized = true;
        console.log('NoteTool initialized');
    }

    /**
     * Setup WebSocket event handlers
     */
    _setupWebSocketHandlers() {
        wsClient.on('open', () => {
            ui.setStatus('ready', 'Connecté');
            this._checkLLMStatus();
        });

        wsClient.on('close', () => {
            ui.setStatus('error', 'Déconnecté');
            ui.setLLMStatus(false);
        });

        wsClient.on('status', (data) => {
            ui.setStatus(data.status, data.details);
        });

        wsClient.on('chat', (data) => {
            ui.addChatMessage(data.type, data.content, data.timestamp);
        });

        wsClient.on('transcription', (data) => {
            ui.appendNoteText(data.text);
        });

        wsClient.on('correction', (data) => {
            ui.setNoteText(data.corrected);
        });

        wsClient.on('full_text', (data) => {
            ui.setNoteText(data.text);
        });

        wsClient.on('error', (data) => {
            ui.showError(data.message);
        });
    }

    /**
     * Setup UI event handlers
     */
    _setupUIHandlers() {
        // Record button
        ui.recordBtn.addEventListener('click', async () => {
            await this._startRecording();
        });

        // Stop button
        ui.stopBtn.addEventListener('click', () => {
            this._stopRecording();
        });

        // Review button
        ui.reviewBtn.addEventListener('click', () => {
            wsClient.sendChat('/review');
        });

        // Send button
        ui.sendBtn.addEventListener('click', () => {
            const message = ui.getChatInput();
            if (message) {
                ui.addChatMessage('user', message);
                wsClient.sendChat(message);
            }
        });

        // Note editor changes - sync with server
        ui.noteEditor.addEventListener('blur', () => {
            wsClient.sendControl('set_text', { text: ui.getNoteText() });
        });
    }

    /**
     * Start recording
     */
    async _startRecording() {
        try {
            // Initialize audio if needed
            if (!audioCapture.audioContext) {
                await audioCapture.init();
            }

            // Setup audio callbacks
            audioCapture.onAudioData = (data) => {
                wsClient.sendBinary(data);
            };

            audioCapture.onLevelChange = (level) => {
                ui.setAudioLevel(level);
            };

            // Start recording
            audioCapture.start();
            ui.setRecordingState(true);

            // Notify server
            wsClient.sendControl('start_recording');

        } catch (error) {
            console.error('Failed to start recording:', error);
            ui.showError(error.message);
        }
    }

    /**
     * Stop recording
     */
    _stopRecording() {
        audioCapture.stop();
        ui.setRecordingState(false);
        wsClient.sendControl('stop_recording');
    }

    /**
     * Check LLM connection status
     */
    async _checkLLMStatus() {
        try {
            const response = await fetch('/health');
            const data = await response.json();
            ui.setLLMStatus(data.services?.llm?.available || false);
        } catch (error) {
            console.error('Failed to check LLM status:', error);
            ui.setLLMStatus(false);
        }
    }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    const app = new App();
    app.init();
});
