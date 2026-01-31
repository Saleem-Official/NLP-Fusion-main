document.addEventListener('DOMContentLoaded', function() {
    const referenceText = document.getElementById('reference-text');
    const hypothesisText = document.getElementById('hypothesis-text');
    const compareBtn = document.getElementById('compare-btn');
    const resultsContainer = document.getElementById('results-container');
    const wordStatsContainer = document.getElementById('word-stats-container');
    const spinner = document.getElementById('spinner');
    const resultsSection = document.getElementById('results-section');

    // Initialize charts
    console.log('DOM loaded, initializing metrics charts');

    // File upload handlers
    setupFileUpload('groundTruthTextFile', 'groundTruthAudioFile', 'groundTruthFileName', referenceText);
    setupFileUpload('predictedTextFile', 'predictedAudioFile', 'predictedFileName', hypothesisText);

    // Compare button click handler
    compareBtn.addEventListener('click', compareTexts);

    // Add toggle button handlers for visualization section
    document.querySelectorAll('.toggle-btn').forEach(button => {
        button.addEventListener('click', function() {
            const targetId = this.dataset.target;
            const targetContent = document.getElementById(targetId);
            
            // Remove active class from all buttons and contents
            document.querySelectorAll('.toggle-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.toggle-content').forEach(content => {
                content.classList.remove('active');
                content.style.display = 'none';
            });
            
            // Add active class to clicked button and show content
            this.classList.add('active');
            if (targetContent) {
                targetContent.style.display = 'block';
                setTimeout(() => {
                    targetContent.classList.add('active');
                    // Reinitialize chart when visualization section is shown
                    if (targetId === 'analysisVisualization') {
                        setTimeout(() => {
                            const referenceText = document.getElementById('reference').value.trim();
                            const hypothesisText = document.getElementById('hypothesis').value.trim();
                            if (referenceText && hypothesisText) {
                                updateMetricsCharts({
                                    wer: calculateWER(referenceText, hypothesisText),
                                    word_stats: calculateWordStats(referenceText, hypothesisText),
                                    metrics: calculateMetrics(referenceText, hypothesisText)
                                });
                            }
                        }, 100);
                    }
                }, 10);
            }
        });
    });

    function setupFileUpload(textFileId, audioFileId, fileNameId, textArea) {
        const textFileInput = document.getElementById(textFileId);
        const audioFileInput = document.getElementById(audioFileId);
        const fileNameDisplay = document.getElementById(fileNameId);

        textFileInput.addEventListener('change', async (event) => {
            const file = event.target.files[0];
            if (!file) return;

            fileNameDisplay.textContent = `Selected file: ${file.name}`;
            
            const formData = new FormData();
            formData.append('file', file);

            try {
                const response = await fetch('/process_text', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || 'Failed to process file');
                }
                
                const data = await response.json();
                textArea.value = data.text;
                fileNameDisplay.textContent = 'File processed successfully!';
            } catch (error) {
                console.error('Error:', error);
                fileNameDisplay.textContent = `Error: ${error.message}`;
            }
        });

        audioFileInput.addEventListener('change', async (event) => {
            const file = event.target.files[0];
            if (!file) return;

            fileNameDisplay.textContent = `Selected file: ${file.name}`;
            
            const formData = new FormData();
            formData.append('audio', file);

            try {
                const response = await fetch('/transcribe', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.error || 'Failed to process audio file');
                }
                
                const data = await response.json();
                textArea.value = data.text;
                fileNameDisplay.textContent = 'Transcription complete!';
            } catch (error) {
                console.error('Error:', error);
                fileNameDisplay.textContent = `Error: ${error.message}`;
            }
        });
    }

    async function compareTexts() {
        if (!referenceText.value || !hypothesisText.value) {
            showError('Please enter both texts to compare');
            return;
        }

        showSpinner();

        try {
            const response = await fetch('/compare', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    reference: referenceText.value,
                    hypothesis: hypothesisText.value
                })
            });

            const data = await response.json();
            
            if (response.ok) {
                // Show results section
                resultsSection.style.display = 'block';
                
                // Update WER
                const werBox = document.getElementById('werBox');
                const errorRate = document.getElementById('errorRate');
                if (werBox && errorRate) {
                    errorRate.textContent = `${data.wer.toFixed(2)}%`;
                    werBox.className = data.wer > 50 ? 'error-box high-error mb-4' : 'error-box mb-4';
                }
                
                // Update word lists
                updateWordLists(data.word_stats);
                
                // Update metrics charts
                updateMetricsCharts(data);
                
                // Update text differences
                updateTextDifferences();
            } else {
                showError(data.error || 'An error occurred during comparison');
            }
        } catch (error) {
            showError('Failed to compare texts');
        } finally {
            hideSpinner();
        }
    }

    function updateWordStats(wordStats) {
        // Update stats display
        const stats = wordStatsContainer.querySelectorAll('.stat-value');
        stats[0].textContent = wordStats.correct_words.length;
        stats[1].textContent = wordStats.substitutions.length;
        stats[2].textContent = wordStats.insertions.length;
        stats[3].textContent = wordStats.deletions.length;
        
        // Show word stats with animation
        wordStatsContainer.style.display = 'block';
        setTimeout(() => {
            wordStatsContainer.classList.add('visible');
        }, 10);
    }

    function displayResults(data) {
        resultsContainer.innerHTML = `
            <div class="visualization-container">
                <div class="visualization-card">
                    <h3>ML Analysis</h3>
                    <img src="data:image/png;base64,${data.visualization}" alt="ML Analysis" style="width: 100%;">
                </div>
            </div>
            <div class="wer-display">
                <h3>Word Error Rate: ${data.wer.toFixed(2)}%</h3>
            </div>
        `;
    }

    function showError(message) {
        resultsContainer.innerHTML = `
            <div class="error-message">
                <p>${message}</p>
            </div>
        `;
    }

    function showSpinner() {
        spinner.style.display = 'block';
        resultsContainer.style.opacity = '0.5';
    }

    function hideSpinner() {
        spinner.style.display = 'none';
        resultsContainer.style.opacity = '1';
    }

    function calculateWER(reference, hypothesis) {
        // ... existing code ...
    }

    function updateTextDifferences() {
        const referenceText = document.getElementById('reference').value.trim();
        const hypothesisText = document.getElementById('hypothesis').value.trim();
        const mergedDiff = document.getElementById('mergedDiff');
        
        if (!mergedDiff) return;
        
        const stats = calculateWordStats(referenceText, hypothesisText);
        let htmlSegments = [];
        
        // Create a map of indices to their operations for efficient lookup
        const operationsMap = new Map();
        
        // Map correct words
        stats.correct_words.forEach(({word, refIndex, hypIndex}) => {
            operationsMap.set(`${refIndex},${hypIndex}`, {
                type: 'correct',
                word: word
            });
        });
        
        // Map substitutions
        stats.substitutions.forEach(({refWord, hypWord, refIndex, hypIndex}) => {
            operationsMap.set(`${refIndex},${hypIndex}`, {
                type: 'substitute',
                refWord: refWord,
                hypWord: hypWord
            });
        });
        
        // Map insertions
        stats.insertions.forEach(({word, hypIndex}) => {
            operationsMap.set(`-1,${hypIndex}`, {
                type: 'insert',
                word: word
            });
        });
        
        // Map deletions
        stats.deletions.forEach(({word, refIndex}) => {
            operationsMap.set(`${refIndex},-1`, {
                type: 'delete',
                word: word
            });
        });
        
        // Generate HTML based on operations
        let i = 0;
        let j = 0;
        const refWords = referenceText.split(/\s+/);
        const hypWords = hypothesisText.split(/\s+/);
        
        while (i < refWords.length || j < hypWords.length) {
            const op = operationsMap.get(`${i},${j}`);
            if (op) {
                switch (op.type) {
                    case 'correct':
                        htmlSegments.push(`<span class="word-correct">${op.word}</span>`);
                        i++;
                        j++;
                        break;
                    case 'substitute':
                        htmlSegments.push(`<span class="word-delete">${op.refWord}</span><span class="word-substitute">${op.hypWord}</span>`);
                        i++;
                        j++;
                        break;
                    case 'insert':
                        htmlSegments.push(`<span class="word-insert">${op.word}</span>`);
                        j++;
                        break;
                    case 'delete':
                        htmlSegments.push(`<span class="word-delete">${op.word}</span>`);
                        i++;
                        break;
                }
            } else if (operationsMap.get(`${i},-1`)) {
                const op = operationsMap.get(`${i},-1`);
                htmlSegments.push(`<span class="word-delete">${op.word}</span>`);
                i++;
            } else if (operationsMap.get(`-1,${j}`)) {
                const op = operationsMap.get(`-1,${j}`);
                htmlSegments.push(`<span class="word-insert">${op.word}</span>`);
                j++;
            } else {
                // If no operation is found, treat as substitution
                if (i < refWords.length && j < hypWords.length) {
                    htmlSegments.push(`<span class="word-delete">${refWords[i]}</span><span class="word-substitute">${hypWords[j]}</span>`);
                    i++;
                    j++;
                } else if (i < refWords.length) {
                    htmlSegments.push(`<span class="word-delete">${refWords[i]}</span>`);
                    i++;
                } else if (j < hypWords.length) {
                    htmlSegments.push(`<span class="word-insert">${hypWords[j]}</span>`);
                    j++;
                }
            }
        }
        
        // Join segments with spaces and update the display
        mergedDiff.innerHTML = htmlSegments.join(' ');
    }

    function calculateWordStats(reference, hypothesis) {
        const refWords = reference.toLowerCase().split(/\s+/);
        const hypWords = hypothesis.toLowerCase().split(/\s+/);
        
        const correct_words = [];
        const substitutions = [];
        const insertions = [];
        const deletions = [];
        
        // Create a matrix for dynamic programming alignment
        const matrix = Array(refWords.length + 1).fill().map(() => 
            Array(hypWords.length + 1).fill(0)
        );
        
        // Initialize first row and column
        for (let i = 0; i <= refWords.length; i++) matrix[i][0] = i;
        for (let j = 0; j <= hypWords.length; j++) matrix[0][j] = j;
        
        // Fill the matrix using dynamic programming
        for (let i = 1; i <= refWords.length; i++) {
            for (let j = 1; j <= hypWords.length; j++) {
                if (refWords[i - 1] === hypWords[j - 1]) {
                    matrix[i][j] = matrix[i - 1][j - 1]; // Match
                } else {
                    matrix[i][j] = Math.min(
                        matrix[i - 1][j - 1] + 1, // Substitution
                        matrix[i - 1][j] + 1,     // Deletion
                        matrix[i][j - 1] + 1      // Insertion
                    );
                }
            }
        }
        
        // Backtrack to find operations
        let i = refWords.length;
        let j = hypWords.length;
        
        while (i > 0 || j > 0) {
            if (i > 0 && j > 0 && refWords[i - 1] === hypWords[j - 1]) {
                // Correct word (match)
                correct_words.unshift({
                    word: refWords[i - 1],
                    refIndex: i - 1,
                    hypIndex: j - 1
                });
                i--;
                j--;
            } else if (i > 0 && j > 0 && matrix[i][j] === matrix[i - 1][j - 1] + 1) {
                // Substitution
                substitutions.unshift({
                    refWord: refWords[i - 1],
                    hypWord: hypWords[j - 1],
                    refIndex: i - 1,
                    hypIndex: j - 1
                });
                i--;
                j--;
            } else if (j > 0 && (i === 0 || matrix[i][j] === matrix[i][j - 1] + 1)) {
                // Insertion
                insertions.unshift({
                    word: hypWords[j - 1],
                    hypIndex: j - 1
                });
                j--;
            } else {
                // Deletion
                deletions.unshift({
                    word: refWords[i - 1],
                    refIndex: i - 1
                });
                i--;
            }
        }
        
        return {
            correct_words,
            substitutions,
            insertions,
            deletions,
            total_words: refWords.length,
            metrics: {
                accuracy: correct_words.length / refWords.length,
                substitution_rate: substitutions.length / refWords.length,
                insertion_rate: insertions.length / refWords.length,
                deletion_rate: deletions.length / refWords.length
            }
        };
    }

    function updateContent(targetId) {
        const targetContent = document.getElementById(targetId);
        if (!targetContent) return;

        // Update content based on reference text
        const referenceText = referenceInput.value.trim();
        const hypothesisText = hypothesisInput.value.trim();

        switch(targetId) {
            case 'nlpAnalysis':
                if (referenceText) {
                    document.getElementById('originalText').textContent = referenceText;
                }
                break;

            case 'analysisVisualization':
                if (referenceText && hypothesisText) {
                    updateMetricsCharts({
                        wer: calculateWER(referenceText, hypothesisText),
                        word_stats: calculateWordStats(referenceText, hypothesisText),
                        metrics: calculateMetrics(referenceText, hypothesisText)
                    });
                }
                break;

            case 'textDifference':
                if (referenceText && hypothesisText) {
                    updateTextDifferences();
                }
                break;
        }
    }

    function updateWordLists(stats) {
        // Update correct words list
        const correctWordsList = document.getElementById('correctWordsList');
        if (correctWordsList) {
            correctWordsList.innerHTML = stats.correct_words.map(word => 
                `<div class="word-item">${word.word}</div>`
            ).join('');
        }
        
        // Update substitutions list
        const substitutionsList = document.getElementById('substitutionsList');
        if (substitutionsList) {
            substitutionsList.innerHTML = stats.substitutions.map(sub => 
                `<div class="word-item substitution">
                    ${sub.original} <span class="arrow">→</span> ${sub.predicted}
                </div>`
            ).join('');
        }
        
        // Update deletions list
        const deletionsList = document.getElementById('deletionsList');
        if (deletionsList) {
            deletionsList.innerHTML = stats.deletions.map(word => 
                `<div class="word-item">${word.word}</div>`
            ).join('');
        }
    }

    function updateMetricsCharts(data) {
        // Implementation of updateMetricsCharts function
    }

    // Add window resize handler to maintain chart responsiveness
    window.addEventListener('resize', function() {
        Object.values(Chart.instances).forEach(chart => {
            chart.resize();
        });
    });
}); 