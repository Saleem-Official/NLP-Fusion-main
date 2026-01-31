class TTSHighlighter {
    constructor() {
        this.synthesis = window.speechSynthesis;
        this.isSpeaking = false;
        this.currentUtterance = null;
        this.wordElements = [];
        this.currentWordIndex = -1;
        this.init();
    }

    init() {
        const button = document.createElement('button');
        button.id = 'ttsButton';
        button.innerHTML = '🔊';
        button.setAttribute('aria-label', 'Read text aloud');
        button.className = 'tts-button';
        document.body.appendChild(button);

        const style = document.createElement('style');
        style.textContent = `
            .tts-button {
                background: none;
                border: none;
                cursor: pointer;
                font-size: 24px;
                padding: 8px;
                border-radius: 50%;
                transition: all 0.3s;
            }
            .tts-button:hover {
                background-color: rgba(0, 0, 0, 0.1);
            }
            .tts-button.active {
                color: #007bff;
            }
            .word {
                display: inline;
                padding: 0 2px;
                border-radius: 2px;
            }
            .word.active {
                background-color: #007bff;
                color: white;
            }
        `;
        document.head.appendChild(style);

        button.addEventListener('click', () => this.toggleSpeech());
    }

    prepareText() {
        const container = document.getElementById('textToRead');
        if (!container) return;

        const text = container.textContent;
        const words = text.split(/\s+/);
        
        container.innerHTML = words.map(word => 
            `<span class="word">${word}</span>`
        ).join(' ');
        
        this.wordElements = Array.from(container.getElementsByClassName('word'));
    }

    toggleSpeech() {
        if (this.isSpeaking) {
            this.stopSpeech();
        } else {
            this.startSpeech();
        }
    }

    startSpeech() {
        const container = document.getElementById('textToRead');
        if (!container) return;

        this.prepareText();
        const text = container.textContent;
        
        this.currentUtterance = new SpeechSynthesisUtterance(text);
        this.currentUtterance.rate = 1.0;
        this.currentUtterance.pitch = 1.0;

        let wordIndex = 0;
        const wordBoundary = 0.1;

        this.currentUtterance.onboundary = (event) => {
            if (event.name === 'word') {
                this.highlightWord(wordIndex);
                wordIndex++;
            }
        };

        this.currentUtterance.onstart = () => {
            this.isSpeaking = true;
            document.getElementById('ttsButton').classList.add('active');
        };

        this.currentUtterance.onend = () => {
            this.resetHighlighting();
            this.isSpeaking = false;
            document.getElementById('ttsButton').classList.remove('active');
        };

        this.currentUtterance.onerror = (event) => {
            console.error('Speech synthesis error:', event);
            this.resetHighlighting();
            this.isSpeaking = false;
            document.getElementById('ttsButton').classList.remove('active');
        };

        this.synthesis.speak(this.currentUtterance);
    }

    stopSpeech() {
        this.synthesis.cancel();
        this.resetHighlighting();
        this.isSpeaking = false;
        document.getElementById('ttsButton').classList.remove('active');
    }

    highlightWord(index) {
        if (this.currentWordIndex >= 0 && this.currentWordIndex < this.wordElements.length) {
            this.wordElements[this.currentWordIndex].classList.remove('active');
        }
        
        if (index >= 0 && index < this.wordElements.length) {
            this.wordElements[index].classList.add('active');
            this.currentWordIndex = index;
        }
    }

    resetHighlighting() {
        this.wordElements.forEach(element => element.classList.remove('active'));
        this.currentWordIndex = -1;
    }
}

document.addEventListener('DOMContentLoaded', () => {
    new TTSHighlighter();
}); 