# 🎯 AI Resume Builder# AI Job Bidder - Automated Job Application System



An intelligent resume tailoring system that uses AI to customize your resume for any job description.An intelligent job application automation system that uses AI to tailor resumes and fill out application forms automatically.



## ✨ Features## 🏗️ Architecture



- **🤖 AI-Powered Resume Tailoring**: Automatically customizes resumes using Ollama LLM (Llama 3.1, DeepSeek R1, etc.)### Project Structure

- **📎 Job URL Support**: Paste job URL and automatically extract company, title, and description

- **📝 Manual Input**: Or manually enter company name, job title, and description```

- **💾 Smart Organization**: Saves tailored resumes in organized folders per companyalphajob/

- **🎨 Modern Web UI**: Clean, dark-themed interface on `localhost:5001`├── src/                          # Source code

- **🔧 Multi-Format Support**: Handles DOCX resume files with formatting preservation│   ├── config/                   # Configuration management

│   ├── models/                   # Data models

## 📋 Prerequisites│   ├── services/                 # Business logic services

│   ├── handlers/                 # Form and field handlers

- Python 3.9+│   ├── utils/                    # Utility functions

- Ollama installed and running locally├── data/                         # Runtime data (gitignored)

- Your original resume in DOCX format├── scripts/                      # Utility scripts

├── tests/                        # Test suite

## 🚀 Quick Start```



### 1. Install Ollama## 🚀 Features



```bash- **AI-Powered Resume Tailoring**: Automatically customizes resumes for each job using Ollama LLM

# Download from https://ollama.ai- **Intelligent Form Filling**: Smart form field detection and filling with context-aware responses

# Then pull the model:- **Browser Automation**: Automated application submission using Playwright

ollama pull llama3.1- **Multi-Format Support**: Handles DOCX and TXT resume formats

```- **Configuration Management**: Centralized configuration with environment variable support

- **Modular Architecture**: Clean separation of concerns for easy maintenance and testing

### 2. Setup Project

## 📋 Prerequisites

```bash

# Install dependencies- Python 3.9+

pip install -r requirements.txt- Ollama installed and running locally

- Playwright browsers installed

# Configure your settings

cp config.json.example config.json## 🔧 Installation

# Edit config.json with your information

1. **Clone the repository**

# Add your original resume   ```bash

cp your_resume.docx resumes/original/resume.docx   git clone https://github.com/cloudhighfive/alphajob.git

```   cd alphajob

   ```

### 3. Run the App

2. **Create virtual environment**

```bash   ```bash

python main.py   python -m venv venv

```   source venv/bin/activate  # On macOS/Linux

   # OR

Then open http://localhost:5001 in your browser.   venv\\Scripts\\activate    # On Windows

   ```

## 🎯 How to Use

3. **Install dependencies**

1. **Choose AI Model**: Select from Llama 3.1, DeepSeek R1, or other models   ```bash

2. **Select Input Method**:   pip install -r requirements.txt

   - **Job URL**: Paste the job posting URL (works with most job sites)   ```

   - **Manual Entry**: Enter company, title, and paste job description

3. **Click "Build Tailored Resume"**4. **Install Playwright browsers**

4. **Get Your Resume**: Find it in `resumes/tailored/CompanyName_JobTitle/`   ```bash

   playwright install

## 📂 Project Structure   ```



```5. **Setup configuration**

alphajob/   ```bash

├── src/   cp config.json.example config.json

│   ├── config/              # Configuration management   cp .env.example .env

│   ├── services/   ```

│   │   ├── ai_service.py        # AI/LLM integration (Ollama)   

│   │   ├── resume_service.py    # Resume tailoring logic   Edit `config.json` with your information:

│   │   └── form_scraper_service.py  # Job URL parsing   - Personal details

│   └── utils/               # Logging and utilities   - Work experience

├── resumes/   - Skills

│   ├── original/            # Your base resume   - Preferences

│   └── tailored/            # Generated tailored resumes

│       └── Company_JobTitle/## 🎯 Usage

│           ├── resume.docx

│           └── metadata.json### Basic Usage

├── config.json              # Your personal info and settings

├── main.py                  # Web application```bash

└── requirements.txtpython main.py

``````



## ⚙️ Configuration### Using the Refactored Architecture



Edit `config.json`:```python

from src.config import get_settings

```jsonfrom src.services import AIService, BrowserService, ResumeService

{

  "user_info": {# Load configuration

    "personal_info": {settings = get_settings()

      "name": "Your Name",

      "email": "you@email.com",# Initialize services

      ...ai_service = AIService(settings)

    },browser_service = BrowserService(settings)

    "files": {resume_service = ResumeService(settings)

      "original_resume_path": "resumes/original/resume.docx"

    },# Use services

    ...tailored_resume = resume_service.tailor_for_job(job_description, job_title, company)

  },```

  "ai_settings": {

    "model": "llama3.1",## 📝 Configuration

    "temperature": 0.7

  }### config.json

}

```The main configuration file contains:



## 🤖 AI Models Supported```json

{

- **Llama 3.1** (Recommended) - Balanced performance  "user_info": {

- **DeepSeek R1** - Advanced reasoning    "personal_info": {...},

- **Code Llama** - Technical roles    "links": {...},

- **Mistral** - Fast and efficient    "work_authorization": {...},

    "demographics": {...},

## 📝 Output Format    "background": {...},

    "preferences": {...},

Tailored resumes are saved in:    "files": {...}

```  },

resumes/tailored/CompanyName_JobTitle/  "ai_settings": {

├── YourName_Resume.docx  # Tailored resume    "model": "llama3.1",

└── metadata.json         # Job details, timestamp, AI model used    "temperature": 0.7,

```    "tone": "professional and enthusiastic"

  },

## 🎨 Features in Detail  "prompts": {...}

}

### Resume Tailoring```



The AI:### Environment Variables (.env)

- ✅ Rewrites summary to match job requirements

- ✅ Optimizes skills section with job keywords```env

- ✅ Tailors work experience bullets with relevant achievementsDEBUG=false

- ✅ Maintains original formatting and structureLOG_LEVEL=INFO

- ✅ Uses ATS-friendly keywordsMAX_RETRIES=3

- ✅ Quantifies achievements where possibleTIMEOUT=30

```

### Job URL Extraction

## 🏛️ Architecture Principles

Supports:

- Ashby (jobs.ashbyhq.com)### Separation of Concerns

- Greenhouse

- Lever- **Config Layer**: Centralized configuration management

- Most modern job posting sites- **Model Layer**: Data structures and validation

- **Service Layer**: Business logic and external integrations

## 🔧 Troubleshooting- **Handler Layer**: Request/response handling

- **Utility Layer**: Shared helper functions

**"Failed to extract job details from URL"**

- Try Manual Entry mode instead### Design Patterns

- Some sites block automated scraping

- **Dependency Injection**: Services receive dependencies via constructor

**"Ollama API error"**- **Factory Pattern**: Configuration factory for creating settings

```bash- **Repository Pattern**: Data access abstraction

# Make sure Ollama is running:- **Strategy Pattern**: Multiple strategies for form field handling

ollama serve

### Best Practices

# Check if model is installed:

ollama list1. **Type Hints**: All functions have type annotations

```2. **Pydantic Models**: Strong validation for configuration and data

3. **Logging**: Centralized logging with proper levels

**"Config file not found"**4. **Error Handling**: Comprehensive error handling with meaningful messages

```bash5. **Documentation**: Docstrings for all public functions and classes

cp config.json.example config.json6. **Testing**: Unit tests for critical components

# Then edit with your information

```## 🧪 Testing



## 📄 License```bash

# Run all tests

MIT License - feel free to use and modify!pytest tests/



---# Run with coverage

pytest --cov=src tests/

**Built with**: Python, Flask, Ollama, python-docx, BeautifulSoup

# Run specific test file
pytest tests/test_ai_service.py
```

## 🔄 Migration from Legacy Code

The project has been refactored from a monolithic 2359-line script to a modular architecture. Key changes:

1. **Configuration**: Moved from manual dict loading to Pydantic models with validation
2. **AI Integration**: Extracted into `AIService` with clean interface
3. **Browser Automation**: Isolated in `BrowserService` with proper encapsulation
4. **Resume Handling**: Centralized in `ResumeService`
5. **Form Handling**: Modularized into handler classes

### Backwards Compatibility

The legacy `ai_job_bidder.py` is still available but deprecated. New code should use the modular `src/` structure.

## 📦 Dependencies

Key dependencies:
- `pydantic` - Data validation and settings management
- `pydantic-settings` - Settings from environment variables
- `ollama` - AI/LLM integration
- `playwright` - Browser automation
- `python-docx` - DOCX file handling
- `beautifulsoup4` - HTML parsing
- `python-dotenv` - Environment variable management

## 🤝 Contributing

1. Follow the established architecture patterns
2. Add tests for new features
3. Update documentation
4. Use type hints
5. Follow PEP 8 style guide

---

> **Note:** This README was generated by AI to provide a quick overview of the project.
