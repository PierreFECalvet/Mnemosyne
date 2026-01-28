/**
 * UI management module 
 */

class UI {
    constructor() {
        // Elements
        this.noteEditor = document.getElementById('note-editor');
        this.chatMessages = document.getElementById('chat-messages');
        this.chatInput = document.getElementById('chat-input');
        this.sendBtn = document.getElementById('send-btn');
        this.recordBtn = document.getElementById('record-btn');
        this.stopBtn = document.getElementById('stop-btn');
        this.reviewBtn = document.getElementById('review-btn');
        this.statusIndicator = document.getElementById('status-indicator');
        this.statusText = document.getElementById('status-text');
        this.llmStatus = document.getElementById('llm-status');
        this.wordCount = document.getElementById('word-count');
        this.audioLevelBar = document.getElementById('audio-level-bar');
        this.recordingTime = document.getElementById('recording-time');

        this.recordingStartTime = null;
        this.recordingTimer = null;

        this._setupEventListeners();
    }

    /**
     * Setup event listeners
     */
    _setupEventListeners() {
        // Note editor word count
        this.noteEditor.addEventListener('input', () => {
            this._updateWordCount();
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            // Space to toggle recording (when not in input)
            if (e.code === 'Space' && document.activeElement !== this.chatInput && document.activeElement !== this.noteEditor) {
                e.preventDefault();
                if (audioCapture.getIsRecording()) {
                    this.stopBtn.click();
                } else {
                    this.recordBtn.click();
                }
            }

            // Enter to send chat
            if (e.code === 'Enter' && document.activeElement === this.chatInput) {
                e.preventDefault();
                this.sendBtn.click();
            }

            // Ctrl+R to review
            if (e.ctrlKey && e.code === 'KeyR') {
                e.preventDefault();
                this.reviewBtn.click();
            }
        });
    }

    /**
     * Update word count display
     */
    _updateWordCount() {
        const text = this.noteEditor.value.trim();
        const words = text ? text.split(/\s+/).length : 0;
        this.wordCount.textContent = `${words} mot${words !== 1 ? 's' : ''}`;
    }

    /**
     * Set status display
     */
    setStatus(status, details = '') {
        this.statusIndicator.className = `status-indicator ${status}`;
        this.statusText.textContent = details || this._getStatusText(status);
    }

    /**
     * Get default status text
     */
    _getStatusText(status) {
        const texts = {
            'ready': 'Prêt',
            'recording': 'Enregistrement...',
            'processing': 'Traitement...',
            'transcribing': 'Transcription...',
            'error': 'Erreur'
        };
        return texts[status] || status;
    }

    /**
     * Set LLM connection status
     */
    setLLMStatus(connected) {
        this.llmStatus.textContent = `LLM: ${connected ? 'OK' : 'Non connecté'}`;
        this.llmStatus.className = `llm-status ${connected ? 'connected' : 'disconnected'}`;
    }

    /**
     * Add chat message
     */
    addChatMessage(type, content, timestamp = null) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${type}`;

        const contentSpan = document.createElement('span');
        contentSpan.textContent = content;
        messageDiv.appendChild(contentSpan);

        if (timestamp) {
            const timeSpan = document.createElement('span');
            timeSpan.className = 'timestamp';
            const date = new Date(timestamp);
            timeSpan.textContent = date.toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' });
            messageDiv.appendChild(timeSpan);
        }

        this.chatMessages.appendChild(messageDiv);
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    /**
     * Clear chat messages
     */
    clearChat() {
        this.chatMessages.innerHTML = '';
    }

    /**
     * Get chat input value and clear
     */
    getChatInput() {
        const value = this.chatInput.value.trim();
        this.chatInput.value = '';
        return value;
    }

    /**
     * Set note editor text
     */
    setNoteText(text) {
        this.noteEditor.value = text;
        this._updateWordCount();
    }

    /**
     * Get note editor text
     */
    getNoteText() {
        return this.noteEditor.value;
    }

    /**
     * Append text to note editor
     */
    appendNoteText(text) {
        const current = this.noteEditor.value;
        this.noteEditor.value = current + (current ? ' ' : '') + text;
        this._updateWordCount();
        // Scroll to bottom
        this.noteEditor.scrollTop = this.noteEditor.scrollHeight;
    }

    /**
     * Set audio level visualization
     */
    setAudioLevel(level) {
        this.audioLevelBar.style.width = `${level}%`;
    }

    /**
     * Start recording timer
     */
    startRecordingTimer() {
        this.recordingStartTime = Date.now();
        this.recordingTime.textContent = '00:00';

        this.recordingTimer = setInterval(() => {
            const elapsed = Math.floor((Date.now() - this.recordingStartTime) / 1000);
            const minutes = Math.floor(elapsed / 60).toString().padStart(2, '0');
            const seconds = (elapsed % 60).toString().padStart(2, '0');
            this.recordingTime.textContent = `${minutes}:${seconds}`;
        }, 1000);
    }

    /**
     * Stop recording timer
     */
    stopRecordingTimer() {
        if (this.recordingTimer) {
            clearInterval(this.recordingTimer);
            this.recordingTimer = null;
        }
    }

    /**
     * Update UI for recording state
     */
    setRecordingState(isRecording) {
        if (isRecording) {
            this.recordBtn.disabled = true;
            this.recordBtn.classList.add('recording');
            this.stopBtn.disabled = false;
            this.startRecordingTimer();
        } else {
            this.recordBtn.disabled = false;
            this.recordBtn.classList.remove('recording');
            this.stopBtn.disabled = true;
            this.stopRecordingTimer();
            this.setAudioLevel(0);
        }
    }

    /**
     * Show error message
     */
    showError(message) {
        this.addChatMessage('error', message);
        this.setStatus('error', message);
    }
}

// Global instance
const ui = new UI();
