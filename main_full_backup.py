"""
Main entry point for the job application system with web UI.
"""

import os
import sys
import json
import time
import requests
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
from flask import Flask, render_template_string, request, jsonify
import threading

from src.config.settings import Settings
from src.services.job_application_service import JobApplicationService
from src.services.ai_service import AIService
from src.services.resume_service import ResumeService
from src.services.form_scraper_service import FormScraperService
from src.utils.logger import setup_logging, get_logger

# Add legacy scripts to path
sys.path.insert(0, str(Path(__file__).parent / "legacy_scripts"))
from tailor_docx_resume import extract_resume_content, update_resume_sections

# Import for resume tailoring
from docx import Document

# Load environment variables
load_dotenv()

# Initialize logging
setup_logging(level="INFO")
logger = get_logger(__name__)

# Get API credentials for job search
API_KEY = os.getenv('GOOGLE_API_KEY')
CX = os.getenv('GOOGLE_CX')

# Flask app
app = Flask(__name__)

# HTML Template
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>🤖 AI Job Search & Auto-Apply</title>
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
        .container { max-width: 1400px; margin: 0 auto; }
        .header {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            margin-bottom: 20px;
            border: 1px solid #2a2a2a;
        }
        h1 { color: #ffffff; font-size: 28px; margin-bottom: 5px; }
        .subtitle { color: #888; font-size: 14px; }
        .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
        .card {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            border: 1px solid #2a2a2a;
        }
        .card h2 { color: #ffffff; font-size: 20px; margin-bottom: 20px; }
        .form-group { margin-bottom: 15px; }
        label { display: block; font-weight: 600; margin-bottom: 8px; color: #e0e0e0; font-size: 14px; }
        input[type="text"], input[type="number"] {
            width: 100%;
            padding: 12px;
            border: 1px solid #2a2a2a;
            border-radius: 8px;
            font-size: 14px;
            background: #0a0a0a;
            color: #e0e0e0;
        }
        input:focus { outline: none; border-color: #666; background: #1a1a1a; }
        button {
            background: #2a2a2a;
            color: #e0e0e0;
            border: 1px solid #3a3a3a;
            padding: 12px 25px;
            font-size: 15px;
            font-weight: 600;
            border-radius: 8px;
            cursor: pointer;
            width: 100%;
            margin-top: 10px;
            transition: all 0.2s;
        }
        button:hover { transform: translateY(-2px); background: #3a3a3a; border-color: #4a4a4a; }
        button:disabled { opacity: 0.4; cursor: not-allowed; }
        .results {
            background: #1a1a1a;
            border-radius: 12px;
            padding: 25px;
            margin-top: 20px;
            border: 1px solid #2a2a2a;
            max-height: 600px;
            overflow-y: auto;
        }
        .job-card {
            border: 1px solid #2a2a2a;
            border-radius: 10px;
            padding: 15px;
            margin-bottom: 12px;
            background: #0a0a0a;
        }
        .job-card:hover { border-color: #ffffff; }
        .job-title { font-size: 16px; font-weight: 600; color: #ffffff; margin-bottom: 5px; }
        .job-company { color: #888; font-size: 14px; margin-bottom: 8px; }
        .job-meta { font-size: 13px; color: #666; }
        .status { padding: 15px; border-radius: 8px; margin-bottom: 15px; font-size: 14px; }
        .status.loading { background: #1a1a1a; color: #ffffff; border: 1px solid #2a2a2a; }
        .status.success { background: #1a1a1a; color: #ffffff; border: 1px solid #ffffff; }
        .status.error { background: #1a1a1a; color: #888; border: 1px solid #2a2a2a; }
        .spinner { border: 3px solid #2a2a2a; border-top: 3px solid #ffffff; border-radius: 50%; width: 30px; height: 30px; animation: spin 1s linear infinite; display: inline-block; margin-right: 10px; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🤖 AI Job Search & Auto-Apply System</h1>
            <p class="subtitle">Search for remote jobs and apply automatically</p>
        </div>
        
        <div class="grid">
            <div class="card">
                <h2>🔍 Search & Enrich Jobs</h2>
                <form id="searchForm">
                    <div class="form-group">
                        <label>Search Keyword</label>
                        <input type="text" id="keyword" value="senior software engineer" required>
                    </div>
                    <div class="form-group">
                        <label>Location</label>
                        <input type="text" id="location" value="United States" required>
                    </div>
                    <div class="form-group">
                        <label>Job Site</label>
                        <input type="text" id="site" value="jobs.ashbyhq.com" required>
                    </div>
                    <div class="form-group">
                        <label>Max Results</label>
                        <input type="number" id="maxResults" value="100" min="5" max="100" required>
                    </div>
                    <button type="submit">🔍 Search Jobs</button>
                </form>
            </div>
            
            <div class="card">
                <h2>📋 Job Actions</h2>
                <form id="jobForm">
                    <div class="form-group">
                        <label>AI Model</label>
                        <select id="aiModel" style="width: 100%; padding: 12px; border: 2px solid #e0e0e0; border-radius: 8px; font-size: 14px;">
                            <option value="llama3.1">llama3.1 - Best overall (Recommended)</option>
                            <option value="deepseek-r1">deepseek-r1 - Slower but more thoughtful</option>
                            <option value="codellama">codellama - Good for technical content</option>
                            <option value="mistral">mistral - Fast and concise</option>
                        </select>
                    </div>
                    <div class="form-group">
                        <label>Job URL</label>
                        <input type="text" id="jobUrl" value="" placeholder="https://jobs.ashbyhq.com/..." required>
                    </div>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 10px;">
                        <button type="button" id="buildResumeBtn">📝 Build Resume</button>
                        <button type="button" id="applyBtn">📤 Apply</button>
                    </div>
                    <div style="margin-top: 15px;">
                        <button type="button" id="buildAllResumesBtn" style="background: #3a3a3a; border-color: #4a4a4a;">📝 Build Resumes for All Jobs</button>
                    </div>
                    <div style="margin-top: 10px;">
                        <button type="button" id="applyAllBtn" style="background: #4a4a4a; border-color: #5a5a5a;">📤 Apply to All Jobs (with tailored resumes)</button>
                    </div>
                </form>
            </div>
        </div>
        
        <div id="status"></div>
        <div id="results"></div>
    </div>
    
    <script>
        document.getElementById('searchForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            const keyword = document.getElementById('keyword').value;
            const location = document.getElementById('location').value;
            const site = document.getElementById('site').value;
            const maxResults = document.getElementById('maxResults').value;
            
            document.getElementById('status').innerHTML = 
                '<div class="status loading"><div class="spinner"></div>Searching for job URLs... This may take a minute.</div>';
            document.getElementById('results').innerHTML = '';
            
            try {
                const response = await fetch('/search', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ keyword, location, site, max_results: parseInt(maxResults) })
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    document.getElementById('status').innerHTML = 
                        `<div class="status success">✅ Found ${data.count} jobs! Saved to: ${data.filename}</div>`;
                    displayJobs(data.jobs);
                } else {
                    document.getElementById('status').innerHTML = 
                        `<div class="status error">❌ Error: ${data.error}</div>`;
                }
            } catch (error) {
                document.getElementById('status').innerHTML = 
                    `<div class="status error">❌ Error: ${error.message}</div>`;
            }
        });
        
        document.getElementById('buildAllResumesBtn').addEventListener('click', async () => {
            const aiModel = document.getElementById('aiModel').value;
            
            document.getElementById('status').innerHTML = 
                `<div class="status loading"><div class="spinner"></div>Building resumes for all jobs with ${aiModel}... This may take several minutes.</div>`;
            
            try {
                const response = await fetch('/build_all_resumes', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ai_model: aiModel })
                });
                
                const data = await response.json();
                
                if (response.ok && data.success) {
                    let summaryHtml = `✅ Built ${data.count} resumes successfully!`;
                    if (data.skipped > 0) {
                        summaryHtml += `<br>⚠️ Skipped ${data.skipped} jobs (listing pages or insufficient data)`;
                    }
                    if (data.failed > 0) {
                        summaryHtml += `<br>❌ Failed ${data.failed} jobs`;
                    }
                    summaryHtml += `<br>📄 Total time: ${data.total_time}s (${(data.total_time/60).toFixed(2)} minutes)`;
                    
                    document.getElementById('status').innerHTML = 
                        `<div class="status success">${summaryHtml}</div>`;
                } else {
                    document.getElementById('status').innerHTML = 
                        `<div class="status error">❌ ${data.error || 'Resume building failed'}</div>`;
                }
            } catch (error) {
                document.getElementById('status').innerHTML = 
                    `<div class="status error">❌ Error: ${error.message}</div>`;
            }
        });
        
        document.getElementById('buildResumeBtn').addEventListener('click', async () => {
            const jobUrl = document.getElementById('jobUrl').value;
            const aiModel = document.getElementById('aiModel').value;
            if (!jobUrl) {
                alert('Please enter a job URL');
                return;
            }
            
            document.getElementById('status').innerHTML = 
                `<div class="status loading"><div class="spinner"></div>Building tailored resume with ${aiModel}... This may take a minute.</div>`;
            
            try {
                const response = await fetch('/build_resume', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ job_url: jobUrl, ai_model: aiModel })
                });
                
                const data = await response.json();
                
                if (response.ok && data.success) {
                    let timingHtml = '';
                    if (data.timing) {
                        timingHtml = `<br><br>⏱️ <strong>Timing Breakdown:</strong>
                            <br>• Summary: ${data.timing.summary}s
                            <br>• Skills: ${data.timing.skills}s
                            <br>• Experience: ${data.timing.experience}s
                            <br>• Document update: ${data.timing.document_update}s
                            <br>• Total: ${data.total_time}s (${(data.total_time/60).toFixed(2)} minutes)`;
                    }
                    document.getElementById('status').innerHTML = 
                        `<div class="status success">✅ Resume built successfully in ${data.total_time}s using ${aiModel}!<br>📄 Saved to: ${data.resume_path}${timingHtml}</div>`;
                } else {
                    document.getElementById('status').innerHTML = 
                        `<div class="status error">❌ ${data.error || 'Resume building failed'}</div>`;
                }
            } catch (error) {
                document.getElementById('status').innerHTML = 
                    `<div class="status error">❌ Error: ${error.message}</div>`;
            }
        });
        
        document.getElementById('applyBtn').addEventListener('click', async () => {
            const jobUrl = document.getElementById('jobUrl').value;
            const aiModel = document.getElementById('aiModel').value;
            if (!jobUrl) {
                alert('Please enter a job URL');
                return;
            }
            
            document.getElementById('status').innerHTML = 
                `<div class="status loading"><div class="spinner"></div>Applying to job with ${aiModel}... This may take a few minutes.</div>`;
            
            try {
                const response = await fetch('/apply', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ job_url: jobUrl, ai_model: aiModel })
                });
                
                const data = await response.json();
                
                if (response.ok && data.success) {
                    document.getElementById('status').innerHTML = 
                        '<div class="status success">✅ Application submitted successfully!</div>';
                } else {
                    document.getElementById('status').innerHTML = 
                        `<div class="status error">❌ ${data.message || 'Application failed'}</div>`;
                }
            } catch (error) {
                document.getElementById('status').innerHTML = 
                    `<div class="status error">❌ Error: ${error.message}</div>`;
            }
        });
        
        document.getElementById('applyAllBtn').addEventListener('click', async () => {
            const aiModel = document.getElementById('aiModel').value;
            
            if (!confirm('This will apply to all jobs that have tailored resumes. Continue?')) {
                return;
            }
            
            document.getElementById('status').innerHTML = 
                `<div class="status loading"><div class="spinner"></div>Applying to all jobs with tailored resumes... This may take a while.</div>`;
            
            try {
                const response = await fetch('/apply_all', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ ai_model: aiModel })
                });
                
                const data = await response.json();
                
                if (response.ok && data.success) {
                    let summaryHtml = `✅ Applied to ${data.count} jobs successfully!`;
                    if (data.skipped > 0) {
                        summaryHtml += `<br>⚠️ Skipped ${data.skipped} jobs (no tailored resume found)`;
                    }
                    if (data.failed > 0) {
                        summaryHtml += `<br>❌ Failed ${data.failed} jobs`;
                    }
                    summaryHtml += `<br>📄 Total time: ${data.total_time}s (${(data.total_time/60).toFixed(2)} minutes)`;
                    
                    document.getElementById('status').innerHTML = 
                        `<div class="status success">${summaryHtml}</div>`;
                } else {
                    document.getElementById('status').innerHTML = 
                        `<div class="status error">❌ ${data.error || 'Application failed'}</div>`;
                }
            } catch (error) {
                document.getElementById('status').innerHTML = 
                    `<div class="status error">❌ Error: ${error.message}</div>`;
            }
        });
        
        function displayJobs(jobs) {
            let html = '<div class="results"><h2>📊 Search Results</h2>';
            jobs.forEach((job, i) => {
                html += `
                    <div class="job-card">
                        <div class="job-title">Job #${i + 1}</div>
                        <div class="job-meta">
                            � ${job.url}
                        </div>
                        <div style="margin-top: 8px; display: flex; gap: 10px; align-items: center;">
                            <a href="${job.url}" target="_blank" style="color: #667eea; text-decoration: none;">🔗 View Job</a>
                            <button onclick="buildResumeForJob('${job.url}')" style="width: auto; padding: 6px 15px; font-size: 13px;">
                                📄 Build Resume
                            </button>
                            <button onclick="applyToJob('${job.url}')" style="width: auto; padding: 6px 15px; font-size: 13px;">
                                📤 Apply
                            </button>
                        </div>
                    </div>
                `;
            });
            html += '</div>';
            document.getElementById('results').innerHTML = html;
        }
        
        function buildResumeForJob(url) {
            document.getElementById('jobUrl').value = url;
            document.getElementById('buildResumeBtn').click();
        }
        
        function applyToJob(url) {
            document.getElementById('jobUrl').value = url;
            document.getElementById('applyBtn').click();
        }
    </script>
</body>
</html>
'''


def search_jobs(query, max_results=20):
    """Search Google for job URLs."""
    all_urls = []
    results_per_page = 10
    num_requests = min((max_results + results_per_page - 1) // results_per_page, 10)
    
    for page in range(num_requests):
        start_index = page * results_per_page + 1
        url = 'https://www.googleapis.com/customsearch/v1'
        params = {
            'key': API_KEY,
            'cx': CX,
            'q': query,
            'num': results_per_page,
            'start': start_index
        }
        
        try:
            response = requests.get(url, params=params)
            if response.status_code != 200:
                break
            
            data = response.json()
            items = data.get('items', [])
            if not items:
                break
            
            for item in items:
                all_urls.append({
                    'url': item['link'],
                    'title': item.get('title', 'N/A'),
                    'snippet': item.get('snippet', 'N/A')
                })
        except Exception as e:
            logger.error(f"Search error: {e}")
            break
    
    return all_urls


def enrich_jobs(job_urls):
    """Just return URLs without extracting job details."""
    # Simply extract URLs from the search results
    return [{'url': job['url']} for job in job_urls]


@app.route('/')
def index():
    """Render the main page."""
    return render_template_string(HTML_TEMPLATE)


@app.route('/search', methods=['POST'])
def search():
    """Handle job search request."""
    try:
        data = request.json
        keyword = data.get('keyword', '').strip()
        location = data.get('location', 'United States').strip()
        site = data.get('site', '').strip()
        max_results = int(data.get('max_results', 20))
        
        if not keyword or not site:
            return jsonify({'error': 'Missing keyword or site'}), 400
        
        if not API_KEY or not CX:
            return jsonify({'error': 'API credentials not configured'}), 500
        
        # Search with location
        query = f'site:{site} "{keyword}" "{location}" "remote"'
        logger.info(f"Searching: {query}")
        job_urls = search_jobs(query, max_results)
        
        if not job_urls:
            return jsonify({'error': 'No jobs found', 'jobs': []}), 404
        
        logger.info(f"Found {len(job_urls)} URLs, saving without extracting details...")
        
        # Just keep URLs, no enrichment
        jobs_with_urls = enrich_jobs(job_urls)
        
        # Save
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"enriched_jobs_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(jobs_with_urls, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved to: {filename}")
        
        return jsonify({
            'success': True,
            'count': len(jobs_with_urls),
            'jobs': jobs_with_urls,
            'filename': filename
        })
    
    except Exception as e:
        logger.error(f"Search error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/apply', methods=['POST'])
def apply_job():
    """Handle job application request."""
    try:
        data = request.json
        job_url = data.get('job_url', '').strip()
        ai_model = data.get('ai_model', 'llama3.1')  # Get model from request, default to llama3.1
        
        if not job_url:
            return jsonify({'error': 'Job URL required'}), 400
        
        logger.info(f"Applying to: {job_url}")
        logger.info(f"Using AI model: {ai_model}")
        
        # Extract job details to find matching tailored resume
        form_scraper = FormScraperService()
        form_data = form_scraper.extract_application_form(job_url)
        tailored_resume_path = None
        
        if form_data:
            company = form_data.get('company', 'Unknown')
            job_title = form_data.get('job_title', 'Unknown')
            
            # Look for matching tailored resume
            safe_company = "".join(c for c in company if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
            safe_title = "".join(c for c in job_title if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
            
            resume_dir = Path(f"resumes/tailored/{safe_company}_{safe_title}")
            if resume_dir.exists():
                # Look for any .docx file (will use original filename)
                resume_files = list(resume_dir.glob("*.docx"))
                if resume_files:
                    tailored_resume_path = str(resume_files[0])
                    logger.info(f"✅ Found tailored resume: {tailored_resume_path}")
                else:
                    logger.warning(f"⚠️  No tailored resume found in {resume_dir}, will use original")
            else:
                logger.warning(f"⚠️  No tailored resume directory found for {safe_company}_{safe_title}")
                logger.info(f"💡 TIP: Click 'Build Resume' first to generate a tailored resume for this job")

        
        # Load settings and apply
        settings = Settings.from_json("config.json")
        
        # If tailored resume exists, temporarily update settings to use it
        if tailored_resume_path:
            # Copy settings and update resume path
            settings_dict = settings.to_dict()
            settings_dict['user_info']['files']['original_resume_path'] = str(tailored_resume_path)

            # Recursively convert all PosixPath objects to str
            def convert_paths(obj):
                if isinstance(obj, dict):
                    return {k: convert_paths(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_paths(i) for i in obj]
                elif isinstance(obj, Path):
                    return str(obj)
                else:
                    return obj
            settings_dict = convert_paths(settings_dict)

            # Save temp config
            with open('.temp_config.json', 'w') as f:
                json.dump(settings_dict, f, indent=2)

            settings = Settings.from_json('.temp_config.json')
            logger.info(f"📄 Using tailored resume for application")
        
        # Override AI model in settings
        settings.ai_settings.model = ai_model
        
        job_service = JobApplicationService(settings, headless=True)
        
        # Run in background thread to avoid blocking
        def apply_in_background():
            result = job_service.apply_to_job(job_url)
            logger.info(f"Application result: {result}")
            # Clean up temp config
            if tailored_resume_path and Path('.temp_config.json').exists():
                Path('.temp_config.json').unlink()
        
        thread = threading.Thread(target=apply_in_background, daemon=True)
        thread.start()
        
        message = 'Application started! Check browser window.'
        if tailored_resume_path:
            message += f' Using tailored resume: {Path(tailored_resume_path).name}'
        
        return jsonify({
            'success': True,
            'message': message
        })
    
    except Exception as e:
        logger.error(f"Apply error: {e}")
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/build_resume', methods=['POST'])
def build_resume():
    """Handle resume building request using template-based generation."""
    import time
    start_time = time.time()
    
    try:
        data = request.json
        job_url = data.get('job_url', '').strip()
        ai_model = data.get('ai_model', 'llama3.1')
        
        if not job_url:
            return jsonify({'error': 'Job URL required'}), 400
        
        logger.info("\n" + "="*70)
        logger.info("⏱️  RESUME GENERATION STARTED (TEMPLATE-BASED)")
        logger.info("="*70)
        logger.info(f"🔗 Job URL: {job_url}")
        logger.info(f"🤖 AI Model: {ai_model}")
        logger.info(f"🕐 Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("="*70)
        
        # Extract job details
        step_start = time.time()
        logger.info("\n📡 Extracting job details...")
        form_scraper = FormScraperService()
        form_data = form_scraper.extract_application_form(job_url)
        if not form_data:
            return jsonify({'error': 'Failed to extract job details'}), 500
        
        description = form_data.get('job_description', '')
        
        # Skip if no job description found
        if not description or len(description.strip()) < 50:
            logger.warning("⚠️ No job description found, skipping this job")
            return jsonify({'error': 'No job description found. Skipping this job.'}), 400
        
        job_title = form_data.get('job_title', 'Unknown')
        
        logger.info(f"✅ Job details extracted in {time.time() - step_start:.2f}s")
        logger.info(f"   Title: {job_title}")
        
        # Extract detailed info from job description using AI
        step_start = time.time()
        logger.info("\n🤖 Initializing AI service...")
        settings = Settings.from_json("config.json")
        settings.ai_settings.model = ai_model
        ai_service = AIService(settings)
        logger.info(f"✅ AI service ready in {time.time() - step_start:.2f}s")
        
        # Get company name
        company = form_data.get('company', 'Unknown')
        if not company:
            logger.warning("⚠️ Company not found in job details, using AI to extract from URL...")
            
            # Use AI to intelligently extract company name from URL
            company_prompt = f"""Extract the company name from this job posting URL. Return ONLY the company name, nothing else.

URL: {job_url}

Examples:
- https://jobs.ashbyhq.com/vantage/... -> Vantage
- https://job-boards.greenhouse.io/aquia/jobs/... -> Aquia
- https://jobs.lever.co/immuta/... -> Immuta
- https://abnormal.ai/careers/... -> Abnormal
- https://lmstudio.ai/careers/... -> LM Studio

Company name:"""
            
            try:
                company = ai_service.generate_completion(company_prompt).strip()
                # Clean up the response - remove quotes, extra whitespace, etc.
                company = company.strip('"\'').strip()
                logger.info(f"✅ AI extracted company from URL: {company}")
            except Exception as e:
                logger.error(f"❌ AI extraction failed: {e}")
                company = 'Company'
                logger.warning("⚠️ Using default: 'Company'")
        
        logger.info(f"   Company: {company}")

        # Prompt AI for detailed extraction
        detail_prompt = f"""
Analyze the following job description and extract the following details:
- Required skills (list)
- Programming languages (list)
- Tools (list)
- Frameworks (list)
- Main responsibilities (list)
- What kind of role is this (e.g. backend, frontend, full stack, ML, DevOps, etc)
- Any other important requirements or signals

Job Description:
{description}

Output in clear sections, each starting with a label (e.g. 'Required Skills:', 'Programming Languages:', etc). No commentary, no formatting, just the extracted info.
"""
        logger.info("\n🤖 Sending job description to AI for detailed extraction...")
        ai_response = ai_service.generate_completion(detail_prompt)
        logger.info("\n🧠 AI Response (Detailed Extraction):\n" + ai_response.strip())

        # Generate professional title block and skills using ResumeService (no printing)
        from src.services.resume_service import ResumeService
        personal_info = settings.user_info.resume_personal_info.model_dump() if settings.user_info.resume_personal_info else {}
        resume_service = ResumeService(settings, ai_service)
        header = resume_service._generate_header(personal_info, ai_response, job_title, company)
        title_block = f"{header['title']} | {header['years']} | {header['core_stack']} | {header['value_statement']}".upper()

        # Build the real resume from the template
        resume_path = resume_service.generate_resume_from_template(
            job_description=ai_response.strip(),
            job_title=job_title,
            company=company
        )

        return jsonify({
            'success': True,
            'details': ai_response.strip(),
            'company': company,
            'job_title': job_title,
            'professional_title_block': title_block,
            'resume_path': resume_path
        })
    
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Resume generation error after {total_time:.2f}s: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/build_all_resumes', methods=['POST'])
def build_all_resumes():
    """Handle building resumes for all jobs in the latest enriched_jobs file."""
    import time
    import glob
    start_time = time.time()
    
    try:
        data = request.json
        ai_model = data.get('ai_model', 'llama3.1')
        
        # Find the latest enriched_jobs file
        enriched_files = glob.glob('enriched_jobs_*.json')
        if not enriched_files:
            return jsonify({'error': 'No enriched jobs file found. Please search for jobs first.'}), 404
        
        latest_file = max(enriched_files, key=lambda f: f)
        logger.info(f"\n{'='*70}")
        logger.info(f"📝 BUILDING RESUMES FOR ALL JOBS")
        logger.info(f"{'='*70}")
        logger.info(f"📂 Using file: {latest_file}")
        logger.info(f"🤖 AI Model: {ai_model}")
        logger.info(f"{'='*70}")
        
        # Load jobs from file
        with open(latest_file, 'r', encoding='utf-8') as f:
            jobs = json.load(f)
        
        logger.info(f"📊 Found {len(jobs)} jobs to process")
        
        # Build resume for each job
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        for i, job in enumerate(jobs, 1):
            job_url = job.get('url')
            if not job_url:
                logger.warning(f"⚠️  [{i}/{len(jobs)}] Skipping job - no URL")
                skipped_count += 1
                continue
            
            # Skip URLs that are likely job listing pages (not specific jobs)
            # Valid job URLs typically have a UUID or job ID in the path
            from urllib.parse import urlparse
            parsed = urlparse(job_url)
            path_parts = [p for p in parsed.path.split('/') if p and p != 'application']
            
            # If only 1 path part (company name), it's a listing page
            if len(path_parts) <= 1:
                logger.warning(f"⚠️  [{i}/{len(jobs)}] Skipping - appears to be a job listing page, not a specific job: {job_url}")
                skipped_count += 1
                continue
            
            logger.info(f"\n{'='*70}")
            logger.info(f"📝 [{i}/{len(jobs)}] Building resume for: {job_url}")
            logger.info(f"{'='*70}")
            
            try:
                # Extract job details
                form_scraper = FormScraperService()
                job_data = form_scraper.extract_job_details(job_url)
                
                if not job_data:
                    logger.error(f"❌ [{i}/{len(jobs)}] Failed to extract job details")
                    failed_count += 1
                    continue
                
                job_title = job_data.get('job_title', 'Unknown')
                description = job_data.get('job_description', '')
                company = job_data.get('company', 'Unknown')
                
                if not description or len(description.strip()) < 50:
                    logger.warning(f"⚠️  [{i}/{len(jobs)}] Skipping - insufficient job description")
                    skipped_count += 1
                    continue
                
                # Initialize AI service
                settings = Settings.from_json("config.json")
                settings.ai_settings.model = ai_model
                ai_service = AIService(settings)
                
                # Generate resume
                from src.services.resume_service import ResumeService
                resume_service = ResumeService(settings, ai_service)
                
                # Prompt AI for detailed extraction
                detail_prompt = f"""
Analyze the following job description and extract the following details:
- Required skills (list)
- Programming languages (list)
- Tools (list)
- Frameworks (list)
- Main responsibilities (list)
- What kind of role is this (e.g. backend, frontend, full stack, ML, DevOps, etc)
- Any other important requirements or signals

Job Description:
{description}

Output in clear sections, each starting with a label (e.g. 'Required Skills:', 'Programming Languages:', etc). No commentary, no formatting, just the extracted info.
"""
                ai_response = ai_service.generate_completion(detail_prompt)
                
                # Build the resume
                resume_path = resume_service.generate_resume_from_template(
                    job_description=ai_response.strip(),
                    job_title=job_title,
                    company=company
                )
                
                logger.info(f"✅ [{i}/{len(jobs)}] Resume saved: {resume_path}")
                success_count += 1
                
            except Exception as e:
                logger.error(f"❌ [{i}/{len(jobs)}] Error building resume: {e}")
                failed_count += 1
                continue
        
        total_time = time.time() - start_time
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📊 SUMMARY")
        logger.info(f"{'='*70}")
        logger.info(f"✅ Success: {success_count}/{len(jobs)}")
        logger.info(f"⚠️  Skipped: {skipped_count}/{len(jobs)} (listing pages or insufficient data)")
        logger.info(f"❌ Failed: {failed_count}/{len(jobs)}")
        logger.info(f"⏱️  Total time: {total_time:.2f}s ({total_time/60:.2f} minutes)")
        logger.info(f"{'='*70}")
        
        return jsonify({
            'success': True,
            'count': success_count,
            'skipped': skipped_count,
            'failed': failed_count,
            'total': len(jobs),
            'total_time': round(total_time, 2)
        })
    
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Build all resumes error after {total_time:.2f}s: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'success': False}), 500


@app.route('/apply_all', methods=['POST'])
def apply_all_jobs():
    """Handle applying to all jobs that have tailored resumes."""
    import time
    import glob
    from pathlib import Path
    start_time = time.time()
    
    try:
        data = request.json
        ai_model = data.get('ai_model', 'llama3.1')
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📤 APPLYING TO ALL JOBS WITH TAILORED RESUMES")
        logger.info(f"{'='*70}")
        logger.info(f"🤖 AI Model: {ai_model}")
        logger.info(f"{'='*70}")
        
        # Find all tailored resume directories
        resume_base = Path("resumes/tailored")
        if not resume_base.exists():
            return jsonify({'error': 'No tailored resumes found. Please build resumes first.'}), 404
        
        # Get all resume directories (each contains company_jobtitle format)
        resume_dirs = [d for d in resume_base.iterdir() if d.is_dir()]
        
        if not resume_dirs:
            return jsonify({'error': 'No tailored resumes found. Please build resumes first.'}), 404
        
        logger.info(f"📊 Found {len(resume_dirs)} tailored resumes")
        
        # Apply to jobs
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        for i, resume_dir in enumerate(resume_dirs, 1):
            folder_name = resume_dir.name
            
            # Find the resume file in this directory
            resume_files = list(resume_dir.glob("*.docx"))
            if not resume_files:
                logger.warning(f"⚠️  [{i}/{len(resume_dirs)}] No resume file found in: {folder_name}")
                skipped_count += 1
                continue
            
            # Find the metadata JSON file to get the job URL
            metadata_files = list(resume_dir.glob("*.json"))
            job_url = None
            
            if metadata_files:
                try:
                    with open(metadata_files[0], 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                        job_url = metadata.get('job_url')
                except Exception as e:
                    logger.error(f"❌ [{i}/{len(resume_dirs)}] Error reading metadata: {e}")
            
            if not job_url:
                logger.warning(f"⚠️  [{i}/{len(resume_dirs)}] No job URL found in metadata for: {folder_name}")
                skipped_count += 1
                continue
            
            tailored_resume_path = str(resume_files[0])
            
            logger.info(f"\n{'='*70}")
            logger.info(f"📤 [{i}/{len(resume_dirs)}] Applying to: {job_url}")
            logger.info(f"   Using resume: {tailored_resume_path}")
            logger.info(f"{'='*70}")
            
            try:
                # Load settings and apply
                settings = Settings.from_json("config.json")
                
                # Update settings to use tailored resume
                settings_dict = settings.to_dict()
                settings_dict['user_info']['files']['original_resume_path'] = tailored_resume_path
                
                # Recursively convert all PosixPath objects to str
                def convert_paths(obj):
                    if isinstance(obj, dict):
                        return {k: convert_paths(v) for k, v in obj.items()}
                    elif isinstance(obj, list):
                        return [convert_paths(item) for item in obj]
                    elif isinstance(obj, Path):
                        return str(obj)
                    else:
                        return obj
                
                settings_dict = convert_paths(settings_dict)
                
                # Save temp config
                with open('.temp_config.json', 'w') as f:
                    json.dump(settings_dict, f, indent=2)
                
                settings = Settings.from_json('.temp_config.json')
                settings.ai_settings.model = ai_model
                
                # Apply to job (headless mode)
                job_service = JobApplicationService(settings, headless=True)
                result = job_service.apply_to_job(job_url)
                
                # Clean up temp config
                if Path('.temp_config.json').exists():
                    Path('.temp_config.json').unlink()
                
                if result:
                    logger.info(f"✅ [{i}/{len(resume_dirs)}] Application submitted successfully")
                    success_count += 1
                else:
                    logger.warning(f"⚠️  [{i}/{len(resume_dirs)}] Application may have failed")
                    failed_count += 1
                
            except Exception as e:
                logger.error(f"❌ [{i}/{len(resume_dirs)}] Error applying: {e}")
                failed_count += 1
                # Clean up temp config on error
                if Path('.temp_config.json').exists():
                    Path('.temp_config.json').unlink()
                continue
        
        total_time = time.time() - start_time
        
        logger.info(f"\n{'='*70}")
        logger.info(f"📊 SUMMARY")
        logger.info(f"{'='*70}")
        logger.info(f"✅ Success: {success_count}/{len(resume_dirs)}")
        logger.info(f"⚠️  Skipped: {skipped_count}/{len(resume_dirs)} (no matching URL or resume)")
        logger.info(f"❌ Failed: {failed_count}/{len(resume_dirs)}")
        logger.info(f"⏱️  Total time: {total_time:.2f}s ({total_time/60:.2f} minutes)")
        logger.info(f"{'='*70}")
        
        return jsonify({
            'success': True,
            'count': success_count,
            'skipped': skipped_count,
            'failed': failed_count,
            'total': len(resume_dirs),
            'total_time': round(total_time, 2)
        })
    
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"Apply all jobs error after {total_time:.2f}s: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e), 'success': False}), 500


def main():
    """
    Main application entry point with web UI.
    """
    print("\n" + "="*70)
    print("🤖 AI JOB SEARCH & AUTO-APPLY - WEB UI")
    print("="*70)
    print(f"🌐 Opening web UI at http://localhost:5001")
    print(f"   Press Ctrl+C to stop\n")
    app.run(debug=True, host='0.0.0.0', port=5001, use_reloader=False)


if __name__ == "__main__":
    main()

