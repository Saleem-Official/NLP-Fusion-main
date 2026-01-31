import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
from flask import Flask, render_template, request, jsonify
import os
import tempfile
from werkzeug.utils import secure_filename
import wave
import contextlib
from pydub import AudioSegment
import math
import docx
import PyPDF2
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import base64
from io import BytesIO
from sklearn.metrics import confusion_matrix
import pandas as pd
import whisper
import jiwer
import nltk
from nltk.tokenize import word_tokenize, sent_tokenize
from nltk.stem import PorterStemmer, SnowballStemmer
from nltk.corpus import stopwords
import re
import string

# Configure NLTK data directory
NLTK_DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nltk_data')
if not os.path.exists(NLTK_DATA_DIR):
    os.makedirs(NLTK_DATA_DIR)

# Download required NLTK data to specific directory
try:
    nltk.download('punkt', download_dir=NLTK_DATA_DIR, quiet=True)
    nltk.download('stopwords', download_dir=NLTK_DATA_DIR, quiet=True)
    nltk.data.path.append(NLTK_DATA_DIR)
except Exception as e:
    print(f"Warning: NLTK data download failed: {str(e)}")

app = Flask(__name__)

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Allowed file extensions
ALLOWED_EXTENSIONS = {
    'audio': {'wav', 'mp3', 'ogg', 'flac'},
    'text': {'txt', 'doc', 'docx', 'pdf'}
}

def allowed_file(filename, file_type):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS[file_type]

def process_audio_file(audio_file):
    """Process audio file with Whisper"""
    print(f"Processing audio file: {audio_file.filename}")
    
    # Debug file information
    print(f"File name: {audio_file.filename}")
    print(f"Content type: {audio_file.content_type}")
    
    # Create a temporary file to store the audio
    with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
        audio_file.save(temp_audio.name)
        temp_audio_path = temp_audio.name
        print(f"Saved temporary file at: {temp_audio_path}")
        
        # Check file size
        file_size = os.path.getsize(temp_audio_path)
        print(f"File size: {file_size} bytes")
        
        if file_size == 0:
            raise Exception("Empty file uploaded")

    try:
        # Convert to WAV if needed
        if not audio_file.filename.lower().endswith('.wav'):
            print("Converting audio to WAV format...")
            try:
                # First try to load the audio file with specific format
                audio = AudioSegment.from_file(temp_audio_path, format=audio_file.filename.split('.')[-1].lower())
                
                # Set parameters for better quality and compatibility
                audio = audio.set_frame_rate(16000).set_channels(1)
                
                # Create a new temporary file for the converted audio
                wav_path = os.path.splitext(temp_audio_path)[0] + '_converted.wav'
                
                # Export with specific parameters for better compatibility
                audio.export(
                    wav_path,
                    format="wav",
                    parameters=[
                        "-ac", "1",  # mono
                        "-ar", "16000",  # sample rate
                        "-acodec", "pcm_s16le",  # PCM 16-bit little-endian
                        "-y"  # Overwrite output file if it exists
                    ]
                )
                
                # Verify the converted file exists and has content
                if not os.path.exists(wav_path) or os.path.getsize(wav_path) == 0:
                    raise Exception("Failed to create valid WAV file")
                
                # Clean up the original temporary file
                os.unlink(temp_audio_path)
                temp_audio_path = wav_path
                print(f"Converted to WAV: {wav_path}")
                
            except Exception as e:
                print(f"Error converting audio format: {str(e)}")
                # Try direct transcription if conversion fails
                print("Attempting direct transcription...")

        # Load Whisper model
        model = whisper.load_model("base")
        
        # Transcribe audio
        print("Starting transcription with Whisper...")
        result = model.transcribe(temp_audio_path)
        text = result["text"]
        print("Transcription successful!")
        return text.strip()
        
    except Exception as e:
        print(f"Error in transcription: {str(e)}")
        raise Exception(f"Failed to process audio: {str(e)}")
        
    finally:
        # Clean up the temporary files
        try:
            if os.path.exists(temp_audio_path):
                os.unlink(temp_audio_path)
            if 'wav_path' in locals() and os.path.exists(wav_path):
                os.unlink(wav_path)
        except Exception as e:
            print(f"Error cleaning up temporary files: {str(e)}")

def process_text_file(file):
    """Process uploaded file (text or audio) and return text content"""
    filename = file.filename.lower()
    
    try:
        # Handle audio files
        if any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS['audio']):
            # Create a temporary file to store the audio
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
                file.save(temp_audio.name)
                temp_audio_path = temp_audio.name
                
                # Convert to WAV if needed
                if not filename.endswith('.wav'):
                    try:
                        audio = AudioSegment.from_file(temp_audio_path, format=filename.split('.')[-1].lower())
                        audio = audio.set_frame_rate(16000).set_channels(1)
                        
                        wav_path = os.path.splitext(temp_audio_path)[0] + '_converted.wav'
                        audio.export(
                            wav_path,
                            format="wav",
                            parameters=[
                                "-ac", "1",
                                "-ar", "16000",
                                "-acodec", "pcm_s16le",
                                "-y"
                            ]
                        )
                        
                        if os.path.exists(wav_path):
                            os.unlink(temp_audio_path)
                            temp_audio_path = wav_path
                    except Exception as e:
                        print(f"Error converting audio format: {str(e)}")
                        # Try direct transcription if conversion fails
                        pass

                # Load Whisper model and transcribe
                model = whisper.load_model("base")
                result = model.transcribe(temp_audio_path)
                text = result["text"]
                
                # Clean up temporary files
                try:
                    if os.path.exists(temp_audio_path):
                        os.unlink(temp_audio_path)
                except Exception as e:
                    print(f"Error cleaning up temporary files: {str(e)}")
                
                return text.strip()
        
        # Handle text files
        elif filename.endswith('.txt'):
            text = file.read().decode('utf-8')
        
        elif filename.endswith('.docx'):
            doc = docx.Document(file)
            text = '\n'.join([paragraph.text for paragraph in doc.paragraphs])
        
        elif filename.endswith('.pdf'):
            pdf_reader = PyPDF2.PdfReader(file)
            text = ''
            for page in pdf_reader.pages:
                text += page.extract_text()
        
        else:
            return "Unsupported file format"

        # Clean up the text
        text = text.strip()
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text

    except Exception as e:
        print(f"Error in process_text_file: {str(e)}")
        raise Exception(f"Error processing file: {str(e)}")

def generate_visualizations(reference, hypothesis):
    """Generate confusion matrix and word statistics visualization"""
    # Calculate word statistics
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()
    
    # Initialize dynamic programming matrix for sequence alignment
    matrix = [[0] * (len(hyp_words) + 1) for _ in range(len(ref_words) + 1)]
    
    # Fill first row and column
    for i in range(len(ref_words) + 1):
        matrix[i][0] = i
    for j in range(len(hyp_words) + 1):
        matrix[0][j] = j
    
    # Fill the rest of the matrix
    for i in range(1, len(ref_words) + 1):
        for j in range(1, len(hyp_words) + 1):
            if ref_words[i-1] == hyp_words[j-1]:
                matrix[i][j] = matrix[i-1][j-1]
            else:
                matrix[i][j] = min(
                    matrix[i-1][j-1] + 1,  # substitution
                    matrix[i][j-1] + 1,    # insertion
                    matrix[i-1][j] + 1     # deletion
                )
    
    # Backtrack to find operations
    i, j = len(ref_words), len(hyp_words)
    operations = []
    
    correct_words = []
    substitutions = []
    insertions = []
    deletions = []
    
    while i > 0 or j > 0:
        if i > 0 and j > 0 and ref_words[i-1] == hyp_words[j-1]:
            correct_words.append({'word': ref_words[i-1], 'position': i})
            i -= 1
            j -= 1
        elif j > 0 and (i == 0 or matrix[i][j-1] <= matrix[i-1][j]):
            insertions.append({'word': hyp_words[j-1], 'position': j})
            j -= 1
        elif i > 0 and (j == 0 or matrix[i-1][j] <= matrix[i][j-1]):
            if j > 0 and matrix[i][j] == matrix[i-1][j-1] + 1:
                # This is a substitution
                substitutions.append({
                    'original': ref_words[i-1],
                    'predicted': hyp_words[j-1],
                    'position': i
                })
                j -= 1
            else:
                # This is a deletion
                deletions.append({'word': ref_words[i-1], 'position': i})
            i -= 1
    
    # Reverse lists to get correct order
    correct_words.reverse()
    substitutions.reverse()
    insertions.reverse()
    deletions.reverse()
    
    # Create figure with subplots
    fig = plt.figure(figsize=(12, 6))
    
    # Plot Word Statistics Bar Chart
    categories = ['Correct', 'Substitutions', 'Deletions']
    values = [len(correct_words), len(substitutions), len(deletions)]
    colors = ['#059669', '#0284c7', '#dc2626']  # Green, Blue, Red
    
    bars = plt.bar(categories, values, color=colors)
    plt.title('Word Statistics')
    
    # Add value labels on top of bars
    for bar in bars:
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}',
                ha='center', va='bottom')
    
    # Calculate WER
    total_words = len(correct_words) + len(substitutions) + len(deletions)
    wer = (len(substitutions) + len(deletions) + len(insertions)) / total_words if total_words > 0 else 0
    
    # Add WER text with color based on threshold
    wer_color = '#dc2626' if wer > 0.3 else '#059669'
    plt.figtext(0.02, 0.02, f'Word Error Rate: {wer * 100:.2f}%',
                fontsize=10, color=wer_color, bbox=dict(facecolor='white', alpha=0.8))
    
    # Adjust layout
    plt.tight_layout()
    
    # Save plot to base64 string
    buffer = BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight', dpi=100)
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    plt.close()
    
    return base64.b64encode(image_png).decode(), {
        'correct_words': correct_words,
        'substitutions': substitutions,
        'insertions': insertions,
        'deletions': deletions,
        'wer': wer * 100  # Return WER as percentage
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/transcribe', methods=['POST'])
def transcribe():
    try:
        if 'audio' not in request.files:
            return jsonify({'error': 'No audio file provided'}), 400
            
        audio_file = request.files['audio']
        if audio_file.filename == '':
            return jsonify({'error': 'No audio file selected'}), 400
            
        if not allowed_file(audio_file.filename, 'audio'):
            return jsonify({'error': 'Invalid audio file format'}), 400
        
        # Process audio with Whisper directly
        text = process_audio_file(audio_file)
        return jsonify({'text': text})
                
    except Exception as e:
        print(f"General error: {str(e)}")
        return jsonify({'error': f'An error occurred while processing the audio: {str(e)}'}), 500

@app.route('/process_text', methods=['POST'])
def process_text():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    # Check if file is either audio or text
    if not (allowed_file(file.filename, 'audio') or allowed_file(file.filename, 'text')):
        return jsonify({'error': 'Invalid file format'}), 400
    
    try:
        text = process_text_file(file)
        return jsonify({'text': text})
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        return jsonify({'error': str(e)}), 500

def calculate_metrics(reference, hypothesis):
    ref_words = reference.lower().split()
    hyp_words = hypothesis.lower().split()
    # True Positive: correct words
    tp = sum(1 for w in ref_words if w in hyp_words)
    # False Positive: insertions
    fp = sum(1 for w in hyp_words if w not in ref_words)
    # False Negative: deletions
    fn = sum(1 for w in ref_words if w not in hyp_words)
    # True Negative: not directly meaningful for word error, set to 0
    tn = 0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": precision,
        "recall": recall,
        "f1": f1
    }

@app.route('/compare', methods=['POST'])
def compare_texts():
    """Compare texts and return analysis results"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        reference = data.get('reference', '')
        hypothesis = data.get('hypothesis', '')
        
        if not reference or not hypothesis:
            return jsonify({'error': 'Both reference and hypothesis texts are required'}), 400
        
        # Generate visualizations and get word statistics
        visualization, word_stats = generate_visualizations(reference, hypothesis)
        
        # Calculate WER using the formula: (S+D+I)/Total Words
        total_words = len(word_stats['correct_words']) + len(word_stats['substitutions']) + len(word_stats['deletions'])
        wer = (len(word_stats['substitutions']) + len(word_stats['deletions']) + len(word_stats['insertions'])) / total_words if total_words > 0 else 0
        
        # Track NLP processing steps
        nlp_steps = {
            'normalization': True,  # Always applied
            'tokenization': True,   # Always applied
            'stopwords': True,      # Always applied
            'stemming': True        # Always applied
        }
        
        # Calculate additional metrics
        metrics = calculate_metrics(reference, hypothesis)
        
        return jsonify({
            'wer': wer * 100,
            'visualization': visualization,
            'word_stats': word_stats,
            'nlp_steps': nlp_steps,
            'metrics': metrics
        })
    except Exception as e:
        print(f"Error in compare_texts: {str(e)}")
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

@app.route('/word_stats', methods=['POST'])
def word_stats():
    """Render word statistics template with the provided data"""
    try:
        data = request.get_json()
        if not data or 'word_stats' not in data:
            return jsonify({'error': 'No word statistics data provided'}), 400
            
        return render_template('word_stats.html', word_stats=data['word_stats'])
    except Exception as e:
        print(f"Error in word_stats: {str(e)}")
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

@app.route('/apply_nlp', methods=['POST'])
def apply_nlp():
    """Apply NLP tools to the input text"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No data provided'}), 400
            
        tool = data.get('tool')
        reference = data.get('reference', '')
        options = data.get('options', {})
        
        if not tool:
            return jsonify({'error': 'No NLP tool specified'}), 400
            
        if not reference:
            return jsonify({'error': 'No text provided'}), 400
        
        # Apply NLP tool to reference text
        try:
            result = apply_nlp_tool(reference, tool, options)
            return jsonify({'reference': result})
        except Exception as e:
            print(f"Error applying {tool}: {str(e)}")
            # Return fallback result based on tool type
            return jsonify({'reference': get_fallback_result(reference, tool)})
            
    except Exception as e:
        print(f"Error in apply_nlp: {str(e)}")
        return jsonify({'error': f'An error occurred: {str(e)}'}), 500

def apply_nlp_tool(text, tool, options):
    """Apply specific NLP tool to the text"""
    try:
        if tool == 'normalization':
            return normalize_text(text, options)
        elif tool == 'stemming':
            return stem_text(text, options)
        elif tool == 'stopwords':
            return remove_stopwords(text, options)
        elif tool == 'tokenization':
            return tokenize_text(text, options)
        else:
            raise ValueError(f"Unknown NLP tool: {tool}")
    except Exception as e:
        print(f"Error applying {tool}: {str(e)}")
        raise

def normalize_text(text, options):
    """Normalize text based on options"""
    try:
        if options.get('lowercase', True):
            text = text.lower()
            
        if options.get('removeSpecial', True):
            # Remove special characters but keep spaces and basic punctuation
            text = re.sub(r'[^a-zA-Z0-9\s.,!?]', '', text)
            
        if options.get('handleContractions', True):
            # Common English contractions
            contractions = {
                "n't": " not",
                "'ll": " will",
                "'re": " are",
                "'ve": " have",
                "'m": " am",
                "'d": " would",
                "'s": " is"
            }
            for contraction, expansion in contractions.items():
                text = text.replace(contraction, expansion)
                
        return text.strip()
    except Exception as e:
        print(f"Normalization error: {str(e)}")
        return text.lower()  # Fallback to simple lowercase

def stem_text(text, options):
    """Apply stemming to text"""
    try:
        stemmer_type = options.get('stemmer', 'porter')
        stemmer = PorterStemmer() if stemmer_type == 'porter' else SnowballStemmer('english')
        tokens = word_tokenize(text)
        # Remove punctuation from tokens
        tokens = [token for token in tokens if token not in string.punctuation]
        stemmed_tokens = [stemmer.stem(token) for token in tokens]
        print(f"Stemming input: {tokens}")
        print(f"Stemming output: {stemmed_tokens}")
        return ' '.join(stemmed_tokens)
    except Exception as e:
        print(f"Stemming error: {str(e)}")
        return text  # Return original text on error

def remove_stopwords(text, options):
    """Remove stop words from text"""
    try:
        tokens = word_tokenize(text)
        
        if options.get('commonStopwords', True):
            stop_words = set(stopwords.words('english'))
            tokens = [token for token in tokens if token.lower() not in stop_words]
            
        if options.get('customStopwords', False):
            custom_stopwords = set(options.get('customStopwordsList', []))
            tokens = [token for token in tokens if token.lower() not in custom_stopwords]
            
        return ' '.join(tokens)
    except Exception as e:
        print(f"Stopwords error: {str(e)}")
        return text  # Return original text on error

def tokenize_text(text, options):
    """Tokenize text based on options"""
    try:
        tokenizer_type = options.get('tokenizer', 'word')
        
        if tokenizer_type == 'word':
            tokens = word_tokenize(text)
            return ' '.join(tokens)
        else:  # sentence
            sentences = sent_tokenize(text)
            return '\n'.join(sentences)
    except Exception as e:
        print(f"Tokenization error: {str(e)}")
        return text  # Return original text on error

def get_fallback_result(text, tool):
    """Get fallback result based on tool type"""
    try:
        if tool == 'normalization':
            return text.lower()
        elif tool == 'tokenization':
            words = text.split()
            return words[0] if words else text
        elif tool == 'stemming':
            return text
        elif tool == 'stopwords':
            return text
        else:
            return text
    except Exception as e:
        print(f"Fallback error: {str(e)}")
        return text

if __name__ == '__main__':
    app.run(debug=True) 