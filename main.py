"""
AI Resume Builder - Tailor your resume to job descriptions.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, render_template_string, request, jsonify

from src.config.settings import Settings
from src.services.ai_service import AIService
from src.services.resume_service import ResumeService
from src.services.form_scraper_service import FormScraperService
from src.utils.logger import setup_logging, get_logger

# Load environment variables
load_dotenv()

# Initialize logging
setup_logging(level="INFO")
logger = get_logger(__name__)

# Flask app
app = Flask(__name__)

# HTML Template - Resume Builder Only
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>🎯 AI Resume Builder</title>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0a0a0a;
            min-height: 100vh;
            padding: 20px;
            color: #e0e0e0;
        }
        .container { max-width: 1000px; margin: 0 auto; }
        .header {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 30px;
            margin-bottom: 30px;
            border: 1px solid #2a2a2a;
            text-align: center;
        }
        h1 { 
            color: #ffffff; 
            font-size: 36px; 
            margin-bottom: 10px;
            background: linear-gradient(45deg, #00ff88, #00ccff);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        .subtitle { color: #888; font-size: 16px; }
        .card {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 30px;
            border: 1px solid #2a2a2a;
            margin-bottom: 20px;
        }
        .card h2 { 
            color: #ffffff; 
            font-size: 22px; 
            margin-bottom: 20px;
            border-bottom: 2px solid #2a2a2a;
            padding-bottom: 10px;
        }
        .form-group { margin-bottom: 20px; }
        label { 
            display: block; 
            font-weight: 600; 
            margin-bottom: 8px; 
            color: #e0e0e0; 
            font-size: 15px; 
        }
        input[type="text"], textarea, select {
            width: 100%;
            padding: 14px;
            border: 1px solid #2a2a2a;
            border-radius: 8px;
            font-size: 15px;
            background: #0a0a0a;
            color: #e0e0e0;
            font-family: inherit;
        }
        textarea {
            min-height: 150px;
            resize: vertical;
        }
        input:focus, textarea:focus, select:focus { 
            outline: none; 
            border-color: #00ff88; 
            background: #1a1a1a; 
        }
        button {
            background: linear-gradient(45deg, #00ff88, #00ccff);
            color: #0a0a0a;
            border: none;
            padding: 16px 32px;
            font-size: 16px;
            font-weight: 700;
            border-radius: 8px;
            cursor: pointer;
            width: 100%;
            transition: transform 0.2s;
        }
        button:hover { transform: translateY(-2px); }
        button:disabled {
            background: #2a2a2a;
            color: #666;
            cursor: not-allowed;
            transform: none;
        }
        .status {
            background: #0a0a0a;
            border: 1px solid #2a2a2a;
            border-radius: 8px;
            padding: 15px;
            margin-top: 15px;
            font-size: 14px;
            display: none;
        }
        .status.show { display: block; }
        .status.success { border-color: #00ff88; color: #00ff88; }
        .status.error { border-color: #ff4444; color: #ff4444; }
        .status.loading { border-color: #00ccff; color: #00ccff; }
        .spinner {
            display: inline-block;
            width: 14px;
            height: 14px;
            border: 2px solid rgba(0, 204, 255, 0.3);
            border-radius: 50%;
            border-top-color: #00ccff;
            animation: spin 1s linear infinite;
            margin-right: 8px;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        .input-method {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
        }
        .radio-option {
            flex: 1;
            background: #0a0a0a;
            border: 2px solid #2a2a2a;
            border-radius: 8px;
            padding: 15px;
            cursor: pointer;
            transition: all 0.2s;
        }
        .radio-option:hover { border-color: #3a3a3a; }
        .radio-option.active { 
            border-color: #00ff88; 
            background: rgba(0, 255, 136, 0.05);
        }
        .radio-option input[type="radio"] { display: none; }
        .radio-option label { 
            cursor: pointer; 
            margin: 0;
            color: #999;
            font-weight: 500;
        }
        .radio-option.active label { color: #00ff88; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎯 AI Resume Builder</h1>
            <p class="subtitle">Tailor your resume to any job description using AI</p>
        </div>

        <div class="card">
            <h2>📄 Build Tailored Resume</h2>
            
            <div class="form-group">
                <label>AI Model</label>
                <select id="aiModel">
                    <option value="llama3.1">Llama 3.1 (Recommended)</option>
                    <option value="deepseek-r1">DeepSeek R1</option>
                    <option value="codellama">Code Llama</option>
                    <option value="mistral">Mistral</option>
                </select>
            </div>

            <div class="form-group">
                <label>Input Method</label>
                <div class="input-method">
                    <div class="radio-option active" id="urlOption">
                        <input type="radio" name="inputMethod" value="url" id="urlRadio" checked>
                        <label for="urlRadio">📎 Job URL</label>
                    </div>
                    <div class="radio-option" id="textOption">
                        <input type="radio" name="inputMethod" value="text" id="textRadio">
                        <label for="textRadio">📝 Job Description Text</label>
                    </div>
                </div>
            </div>

            <div class="form-group" id="urlInput">
                <label>Job URL</label>
                <input type="text" id="jobUrl" placeholder="https://jobs.ashbyhq.com/company/job-id">
            </div>

            <div class="form-group" id="textInputs" style="display: none;">
                <label>Job Description</label>
                <textarea id="jobDescription" placeholder="Paste the full job description here (company name and job title will be extracted automatically)..."></textarea>
            </div>

            <button id="buildBtn" onclick="buildResume()">🚀 Build Tailored Resume</button>

            <div id="status" class="status"></div>
        </div>
    </div>

    <script>
        const urlOption = document.getElementById('urlOption');
        const textOption = document.getElementById('textOption');
        const urlInput = document.getElementById('urlInput');
        const textInputs = document.getElementById('textInputs');

        urlOption.addEventListener('click', () => {
            document.getElementById('urlRadio').checked = true;
            urlOption.classList.add('active');
            textOption.classList.remove('active');
            urlInput.style.display = 'block';
            textInputs.style.display = 'none';
        });

        textOption.addEventListener('click', () => {
            document.getElementById('textRadio').checked = true;
            textOption.classList.add('active');
            urlOption.classList.remove('active');
            urlInput.style.display = 'none';
            textInputs.style.display = 'block';
        });

        function showStatus(message, type) {
            const status = document.getElementById('status');
            status.className = 'status show ' + type;
            status.innerHTML = message;
        }

        async function buildResume() {
            const buildBtn = document.getElementById('buildBtn');
            const aiModel = document.getElementById('aiModel').value;
            const inputMethod = document.querySelector('input[name="inputMethod"]:checked').value;
            
            let jobUrl = '';
            let jobDescription = '';

            if (inputMethod === 'url') {
                jobUrl = document.getElementById('jobUrl').value.trim();
                if (!jobUrl) {
                    showStatus('❌ Please enter a job URL', 'error');
                    return;
                }
            } else {
                jobDescription = document.getElementById('jobDescription').value.trim();
                
                if (!jobDescription) {
                    showStatus('❌ Please paste the job description', 'error');
                    return;
                }
            }

            buildBtn.disabled = true;
            showStatus('<span class="spinner"></span>Building tailored resume...', 'loading');

            try {
                const response = await fetch('/build_resume', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        job_url: jobUrl,
                        job_description: jobDescription,
                        ai_model: aiModel,
                        input_method: inputMethod
                    })
                });

                const data = await response.json();

                if (data.success) {
                    showStatus('✅ Resume built successfully!<br><br>📁 Saved to: ' + data.resume_path, 'success');
                } else {
                    showStatus('❌ Error: ' + data.error, 'error');
                }
            } catch (error) {
                showStatus('❌ Error: ' + error.message, 'error');
            } finally {
                buildBtn.disabled = false;
            }
        }
    </script>
</body>
</html>
'''


@app.route('/')
def index():
    """Serve the main page."""
    return render_template_string(HTML_TEMPLATE)


@app.route('/build_resume', methods=['POST'])
def build_resume():
    """Build a tailored resume for a job."""
    try:
        data = request.json
        job_url = data.get('job_url', '').strip()
        job_description = data.get('job_description', '').strip()
        ai_model = data.get('ai_model', 'llama3.1')
        input_method = data.get('input_method', 'url')
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📄 BUILDING TAILORED RESUME")
        logger.info(f"{'='*70}")
        logger.info(f"🤖 AI Model: {ai_model}")
        logger.info(f"📥 Input Method: {input_method}")
        
        # Load settings
        settings = Settings.from_json("config.json")
        settings.ai_settings.model = ai_model
        
        # Initialize services
        ai_service = AIService(settings)
        resume_service = ResumeService(settings, ai_service)
        
        # If URL method, extract job details
        if input_method == 'url' and job_url:
            logger.info(f"🔍 Extracting job details from URL...")
            logger.info(f"   URL: {job_url}")
            form_scraper = FormScraperService()
            job_data = form_scraper.extract_job_details(job_url)
            
            if not job_data:
                logger.error(f"   ❌ Failed to extract job details from URL")
                return jsonify({'success': False, 'error': 'Failed to extract job details from URL'}), 400
            
            company_name = job_data.get('company', 'Unknown')
            job_title = job_data.get('job_title', 'Unknown')
            job_description = job_data.get('job_description', '')
            
            logger.info(f"   ✅ Extracted from URL:")
            logger.info(f"      Company: {company_name}")
            logger.info(f"      Title: {job_title}")
            logger.info(f"      Description length: {len(job_description)} chars")
        else:
            # Text input method - extract company and title from job description using AI
            logger.info(f"🤖 Extracting company and job title from job description using AI...")
            logger.info(f"   Input description length: {len(job_description)} chars")
            logger.info(f"   First 200 chars: {job_description[:200]}...")
            
            extraction_prompt = f"""Extract ONLY the company name and job title from this job description.

Job Description:
{job_description}

Instructions:
1. Find the company name (e.g., "Dose", "Google", "Microsoft", "Acme Corp")
2. Find the job title/position (e.g., "Senior Fullstack Engineer", "Software Engineer", "Data Scientist")
3. Output EXACTLY 2 lines with NO extra text:
   - Line 1: Company name only
   - Line 2: Job title only

CRITICAL: Do NOT include phrases like "Here is", "Company:", "Title:", or any explanations.
CRITICAL: Output ONLY the company name on line 1 and job title on line 2.

Example:
Dose
Senior Fullstack Engineer"""

            logger.info(f"\n{'='*70}")
            logger.info(f"🤖 AI EXTRACTION PROMPT")
            logger.info(f"{'='*70}")
            logger.info(f"Prompt length: {len(extraction_prompt)} chars")
            logger.info(f"Job description length in prompt: {len(job_description)} chars")
            logger.info(f"{'='*70}")

            try:
                extraction_result = ai_service.generate_completion(extraction_prompt).strip()
                
                logger.info(f"\n{'='*70}")
                logger.info(f"✅ AI EXTRACTION RESPONSE")
                logger.info(f"{'='*70}")
                logger.info(f"Raw response:\n{extraction_result}")
                logger.info(f"{'='*70}")
                
                # Remove common AI prefixes from the entire response first
                response_clean = extraction_result
                prefixes_to_remove = [
                    'here are the two lines of output:',
                    'here are the two lines:',
                    'here is the output:',
                    'here are:',
                    'here is:',
                    'output:',
                    'response:',
                    'sure, here you go:',
                    'example:'
                ]
                for prefix in prefixes_to_remove:
                    if response_clean.lower().startswith(prefix):
                        response_clean = response_clean[len(prefix):].strip()
                        logger.info(f"   Removed prefix: '{prefix}'")
                        break
                
                # Split into lines and filter out empty ones
                lines = [line.strip() for line in response_clean.split('\n') if line.strip()]
                
                # Remove any remaining label prefixes from individual lines
                cleaned_lines = []
                for line in lines:
                    # Skip lines that are just labels
                    if line.lower() in ['company name:', 'job title:', 'company:', 'title:', 'line 1:', 'line 2:']:
                        continue
                    # Remove label prefixes
                    for label in ['company name:', 'company:', 'job title:', 'title:', 'line 1:', 'line 2:']:
                        if line.lower().startswith(label):
                            line = line[len(label):].strip()
                    if line:  # Only add non-empty lines
                        cleaned_lines.append(line)
                
                logger.info(f"\n   Cleaned lines ({len(cleaned_lines)}):")
                for i, line in enumerate(cleaned_lines, 1):
                    logger.info(f"      Line {i}: {line}")
                
                # Extract company and title
                company_name = cleaned_lines[0] if len(cleaned_lines) > 0 else 'Company'
                job_title = cleaned_lines[1] if len(cleaned_lines) > 1 else 'Position'
                
                logger.info(f"\n   ✅ Final extracted values:")
                logger.info(f"      Company: {company_name}")
                logger.info(f"      Title: {job_title}")
            except Exception as e:
                logger.error(f"❌ Failed to extract company/title: {e}")
                logger.error(f"   Using fallback values")
                import traceback
                logger.error(traceback.format_exc())
                company_name = 'Company'
                job_title = 'Position'
        
        if not job_description:
            logger.error(f"❌ No job description provided")
            return jsonify({'success': False, 'error': 'No job description provided'}), 400
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📋 FINAL JOB DETAILS")
        logger.info(f"{'='*70}")
        logger.info(f"🏢 Company: {company_name}")
        logger.info(f"💼 Position: {job_title}")
        logger.info(f"📝 Description length: {len(job_description)} chars")
        logger.info(f"📝 Description preview (first 300 chars):")
        logger.info(f"   {job_description[:300]}...")
        logger.info(f"{'='*70}")
        
        # Generate resume from template (fills in all placeholders)
        logger.info(f"\n{'='*70}")
        logger.info(f"🤖 STARTING RESUME GENERATION FROM TEMPLATE")
        logger.info(f"{'='*70}")
        logger.info(f"📥 Input to generate_resume_from_template:")
        logger.info(f"   - job_description length: {len(job_description)} chars")
        logger.info(f"   - job_title: {job_title}")
        logger.info(f"   - company: {company_name}")
        logger.info(f"{'='*70}")
        
        resume_path = resume_service.generate_resume_from_template(
            job_description,
            job_title,
            company_name
        )
        
        logger.info(f"\n{'='*70}")
        logger.info(f"✅ RESUME GENERATION COMPLETE")
        logger.info(f"{'='*70}")
        logger.info(f"📁 Resume saved to: {resume_path}")
        logger.info(f"{'='*70}")
        
        # Save metadata
        logger.info(f"\n💾 Saving metadata...")
        safe_company = "".join(c for c in company_name if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
        safe_title = "".join(c for c in job_title if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
        folder_name = f"{safe_company}_{safe_title}"
        job_folder = Path("resumes/tailored") / folder_name
        
        metadata = {
            'company': company_name,
            'job_title': job_title,
            'job_url': job_url if job_url else 'N/A',
            'timestamp': datetime.now().isoformat(),
            'ai_model': ai_model,
            'resume_path': resume_path
        }
        
        metadata_path = job_folder / 'metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"   ✅ Metadata saved to: {metadata_path}")
        logger.info(f"\n{'='*70}")
        logger.info(f"🎉 RESUME BUILD COMPLETE!")
        logger.info(f"{'='*70}")
        logger.info(f"✅ Resume: {resume_path}")
        logger.info(f"✅ Metadata: {metadata_path}")
        logger.info(f"✅ Company: {company_name}")
        logger.info(f"✅ Title: {job_title}")
        logger.info(f"{'='*70}\n")
        
        return jsonify({
            'success': True,
            'resume_path': resume_path,
            'company': company_name,
            'job_title': job_title
        })
    
    except Exception as e:
        logger.error(f"\n{'='*70}")
        logger.error(f"❌ ERROR BUILDING RESUME")
        logger.error(f"{'='*70}")
        logger.error(f"Error type: {type(e).__name__}")
        logger.error(f"Error message: {str(e)}")
        logger.error(f"{'='*70}")
        import traceback
        logger.error(f"Full traceback:")
        logger.error(traceback.format_exc())
        logger.error(f"{'='*70}\n")
        return jsonify({'success': False, 'error': str(e)}), 500


def main():
    """Run the Flask application."""
    logger.info("\n" + "="*70)
    logger.info("🎯 AI RESUME BUILDER")
    logger.info("="*70)
    logger.info("🌐 Starting web server...")
    logger.info("📡 Open: http://localhost:5001")
    logger.info("="*70 + "\n")
    
    app.run(host='0.0.0.0', port=5001, debug=False)


if __name__ == '__main__':
    main()
