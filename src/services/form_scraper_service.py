"""
Job application form scraping service.
"""

from typing import Dict, Optional
import requests
from bs4 import BeautifulSoup
import json

from src.utils.logger import get_logger

logger = get_logger(__name__)


class FormScraperService:
    """Scrape job application forms from job posting URLs."""
    
    def __init__(self):
        """Initialize form scraper service."""
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        logger.info("Form scraper service initialized")
    
    def extract_application_form(self, job_url: str) -> Optional[Dict]:
        """
        Extract application form structure from job posting URL.
        
        Args:
            job_url: URL of the job posting
            
        Returns:
            Dictionary containing form fields and job details
        """
        try:
            logger.info("="*70)
            logger.info(f"Extracting application form from: {job_url}")
            logger.info("="*70)
            
            response = requests.get(job_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract from window.__appData
            script = soup.find('script', string=lambda t: t and 'window.__appData' in t)
            if not script:
                logger.error("❌ Could not find application form data")
                return None
            
            # Parse the JSON (handle extra data at the end)
            content = script.string
            json_start = content.find('{')
            # Find the end of the JSON object by matching braces
            brace_count = 0
            json_end = json_start
            for i in range(json_start, len(content)):
                if content[i] == '{':
                    brace_count += 1
                elif content[i] == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        json_end = i + 1
                        break
            
            data = json.loads(content[json_start:json_end])
            
            # Extract job posting details
            posting = data.get('posting')
            if not posting:
                logger.error("❌ No posting data found - this might be a job listing page, not a specific job")
                return None
            
            form_data = posting.get('applicationForm', {})
            
            form_fields = []
            for entry in form_data.get('fieldEntries', []):
                field = entry.get('field', {})
                
                # Extract description
                desc_html = entry.get('descriptionHtml', '')
                description = ""
                if desc_html:
                    desc_soup = BeautifulSoup(desc_html, 'html.parser')
                    description = desc_soup.get_text(strip=True)
                
                # Extract options for select fields
                options = []
                if field.get('type') in ['ValueSelect', 'MultiValueSelect']:
                    select_options = field.get('selectableValues', [])
                    for opt in select_options:
                        if isinstance(opt, dict):
                            options.append(opt.get('label', opt.get('value', '')))
                        else:
                            options.append(str(opt))
                
                form_fields.append({
                    'title': field.get('title'),
                    'path': field.get('path'),
                    'type': field.get('type'),
                    'required': entry.get('isRequired', False),
                    'description': description,
                    'options': options if options else None
                })
            
            result = {
                'job_url': job_url,
                'company': data.get('organization', {}).get('name'),
                'job_title': posting.get('title'),
                'job_description': posting.get('descriptionPlainText', ''),
                'location': posting.get('locationName'),
                'form_fields': form_fields,
                'organization_id': posting.get('organizationId'),
                'posting_id': posting.get('id')
            }
            
            logger.info(f"✅ Found {len(form_fields)} form fields")
            logger.info(f"   Company: {result['company']}")
            logger.info(f"   Position: {result['job_title']}")
            logger.info(f"   Location: {result['location']}")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error extracting form: {e}")
            return None
    
    def extract_job_details(self, job_url: str) -> Optional[Dict]:
        """
        Extract job details from any job posting URL (generic method).
        This method works for both AshbyHQ sites and other job sites.
        
        Args:
            job_url: URL of the job posting
            
        Returns:
            Dictionary containing job title, company, and description
        """
        try:
            logger.info(f"Extracting job details from: {job_url}")
            
            # Try AshbyHQ extraction first
            ashby_data = self.extract_application_form(job_url)
            if ashby_data:
                return {
                    'job_title': ashby_data.get('job_title'),
                    'company': ashby_data.get('company'),
                    'job_description': ashby_data.get('job_description'),
                    'location': ashby_data.get('location')
                }
            
            # Fallback: Generic HTML scraping
            response = requests.get(job_url, headers=self.headers, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Try to extract from meta tags and common patterns
            job_title = None
            company = None
            description = None
            
            # Try JSON-LD structured data
            json_ld = soup.find('script', type='application/ld+json')
            if json_ld:
                try:
                    data = json.loads(json_ld.string)
                    if isinstance(data, dict):
                        if data.get('@type') == 'JobPosting':
                            job_title = data.get('title')
                            company = data.get('hiringOrganization', {}).get('name')
                            description = data.get('description')
                except:
                    pass
            
            # Try Open Graph tags
            if not job_title:
                og_title = soup.find('meta', property='og:title')
                if og_title:
                    job_title = og_title.get('content')
            
            # Try meta description
            if not description:
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc:
                    description = meta_desc.get('content')
            
            # Fallback: Extract from page text
            if not description:
                # Try to find main content
                main_content = soup.find('main') or soup.find('article') or soup.find('body')
                if main_content:
                    description = main_content.get_text(strip=True, separator='\n')[:5000]
            
            # Try to extract company from URL if not found
            if not company:
                # Extract from URL patterns like jobs.ashbyhq.com/company-name/...
                from urllib.parse import urlparse
                parsed = urlparse(job_url)
                path_parts = [p for p in parsed.path.split('/') if p]
                if path_parts:
                    company = path_parts[0].replace('-', ' ').title()
            
            result = {
                'job_title': job_title or 'Unknown',
                'company': company or 'Unknown',
                'job_description': description or '',
                'location': 'Remote'
            }
            
            logger.info(f"✅ Extracted: {result['company']} - {result['job_title']}")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error extracting job details: {e}")
            return None
