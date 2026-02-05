document.addEventListener('DOMContentLoaded', () => {
    const themeToggle = document.getElementById('theme-toggle');
    const body = document.body;
    const analyzeBtn = document.getElementById('analyze-btn');
    const newsText = document.getElementById('news-text');
    const resultContainer = document.getElementById('result-container');
    const loader = document.getElementById('loader');
    const resultContent = document.getElementById('result-content');
    const resultIcon = document.getElementById('result-icon');
    const resultTitle = document.getElementById('result-title');
    const resultDesc = document.getElementById('result-desc');

    // Theme Handling
    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;

    if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
        body.classList.add('dark-mode');
        themeToggle.innerHTML = '<i class="fa-solid fa-sun"></i>';
    }

    themeToggle.addEventListener('click', () => {
        body.classList.toggle('dark-mode');
        const isDark = body.classList.contains('dark-mode');
        themeToggle.innerHTML = isDark ? '<i class="fa-solid fa-sun"></i>' : '<i class="fa-solid fa-moon"></i>';
        localStorage.setItem('theme', isDark ? 'dark' : 'light');
    });

    // Prediction Logic
    analyzeBtn.addEventListener('click', async () => {
        const text = newsText.value.trim();

        if (!text) {
            alert('Please enter some text to analyze.');
            return;
        }

        // Show UI State
        resultContainer.classList.remove('hidden');
        loader.classList.remove('hidden');
        resultContent.classList.add('hidden');
        analyzeBtn.disabled = true;
        analyzeBtn.style.opacity = '0.7';

        try {
            const response = await fetch('/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ text: text })
            });

            const data = await response.json();

            // Simulate a small delay for the "AI thinking" effect if response is too fast
            await new Promise(r => setTimeout(r, 800));

            loader.classList.add('hidden');
            resultContent.classList.remove('hidden');

            if (response.ok) {
                // Update UI based on prediction
                if (response.ok) {
                    // Update UI based on prediction
                    if (data.prediction === 'FAKE') {
                        resultIcon.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i>';
                        resultIcon.className = 'icon-box is-fake';
                        resultTitle.innerText = 'Fake News';
                        resultTitle.style.color = 'var(--danger-color)';
                    } else {
                        resultIcon.innerHTML = '<i class="fa-solid fa-shield-check"></i>';
                        resultIcon.className = 'icon-box is-real';
                        resultTitle.innerText = 'Real News';
                        resultTitle.style.color = 'var(--success-color)';
                    }

                    // Show Reasoning
                    resultDesc.innerHTML = `
                    <strong>Analysis:</strong> ${data.reasoning}<br><br>
                    <strong>Sources Found:</strong>
                    <ul style="text-align: left; margin-top: 10px; list-style: none; font-size: 0.9em;">
                        ${data.sources.map(s => `<li><a href="${s.url}" target="_blank" style="color: var(--primary-color); text-decoration: none;">🔗 ${s.title}</a></li>`).join('') || '<li>No direct sources found.</li>'}
                    </ul>
                `;

                } else {
                    resultTitle.innerText = 'Error';
                    resultDesc.innerText = data.error || 'Something went wrong.';
                }
            } else {
                resultTitle.innerText = 'Error';
                resultDesc.innerText = data.error || 'Something went wrong.';
            }

        } catch (error) {
            loader.classList.add('hidden');
            resultContent.classList.remove('hidden');
            resultTitle.innerText = 'Error';
            resultDesc.innerText = 'Failed to connect to the server. Please try again.';
            console.error('Error:', error);
        } finally {
            analyzeBtn.disabled = false;
            analyzeBtn.style.opacity = '1';
        }
    });
});
