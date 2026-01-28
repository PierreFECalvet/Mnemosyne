/**
 * Audio capture module using Web Audio API 
 */

class AudioCapture {
    constructor() {
        this.mediaStream = null;
        this.audioContext = null;
        this.processor = null;
        this.source = null;
        this.isRecording = false;
        this.sampleRate = 16000;
        this.onAudioData = null;
        this.onLevelChange = null;
    }

    /**
     * Initialize audio capture
     */
    async init() {
        try {
            // Request microphone access
            this.mediaStream = await navigator.mediaDevices.getUserMedia({
                audio: {
                    channelCount: 1,
                    sampleRate: this.sampleRate,
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Create audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)({
                sampleRate: this.sampleRate
            });

            // Create source from media stream
            this.source = this.audioContext.createMediaStreamSource(this.mediaStream);

            // Create script processor for raw audio access
            // Buffer size: 4096 samples, mono input, mono output
            this.processor = this.audioContext.createScriptProcessor(4096, 1, 1);

            this.processor.onaudioprocess = (event) => {
                if (!this.isRecording) return;

                const inputData = event.inputBuffer.getChannelData(0);

                // Calculate audio level for visualization
                if (this.onLevelChange) {
                    const level = this._calculateLevel(inputData);
                    this.onLevelChange(level);
                }

                // Convert to 16-bit PCM and send
                if (this.onAudioData) {
                    const pcmData = this._floatTo16BitPCM(inputData);
                    this.onAudioData(pcmData);
                }
            };

            console.log('Audio capture initialized');
            return true;

        } catch (error) {
            console.error('Failed to initialize audio:', error);
            throw new Error(`Impossible d'accéder au microphone: ${error.message}`);
        }
    }

    /**
     * Start recording
     */
    start() {
        if (!this.audioContext || !this.source || !this.processor) {
            throw new Error('Audio not initialized');
        }

        // Resume audio context if suspended
        if (this.audioContext.state === 'suspended') {
            this.audioContext.resume();
        }

        // Connect the audio graph
        this.source.connect(this.processor);
        this.processor.connect(this.audioContext.destination);

        this.isRecording = true;
        console.log('Recording started');
    }

    /**
     * Stop recording
     */
    stop() {
        this.isRecording = false;

        // Disconnect the audio graph
        if (this.processor) {
            this.processor.disconnect();
        }
        if (this.source) {
            this.source.disconnect();
        }

        // Reset level
        if (this.onLevelChange) {
            this.onLevelChange(0);
        }

        console.log('Recording stopped');
    }

    /**
     * Clean up resources
     */
    destroy() {
        this.stop();

        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach(track => track.stop());
        }

        if (this.audioContext) {
            this.audioContext.close();
        }

        this.mediaStream = null;
        this.audioContext = null;
        this.processor = null;
        this.source = null;
    }

    /**
     * Convert float32 audio to 16-bit PCM
     */
    _floatTo16BitPCM(float32Array) {
        const buffer = new ArrayBuffer(float32Array.length * 2);
        const view = new DataView(buffer);

        for (let i = 0; i < float32Array.length; i++) {
            // Clamp the value
            let s = Math.max(-1, Math.min(1, float32Array[i]));
            // Convert to 16-bit
            s = s < 0 ? s * 0x8000 : s * 0x7FFF;
            view.setInt16(i * 2, s, true); // little-endian
        }

        return buffer;
    }

    /**
     * Calculate RMS level of audio buffer
     */
    _calculateLevel(buffer) {
        let sum = 0;
        for (let i = 0; i < buffer.length; i++) {
            sum += buffer[i] * buffer[i];
        }
        const rms = Math.sqrt(sum / buffer.length);
        // Convert to percentage (0-100)
        return Math.min(100, rms * 300);
    }

    /**
     * Check if recording
     */
    getIsRecording() {
        return this.isRecording;
    }
}

// Global instance
const audioCapture = new AudioCapture();
