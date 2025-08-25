from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException, NoSuchElementException
import pandas as pd
import requests
from time import sleep
from random import uniform
import re
import logging
from contextlib import contextmanager
from urllib.parse import urlparse
import os
import json
from datetime import datetime
import sys
from typing import List, Dict, Optional, Tuple

# =======================
# Configuration
# =======================
BASE_URL = "https://yellowpages.com.eg/ar/category"
OUTPUT_CSV = "search_info.csv"
OUTPUT_EXCEL = "search_info.xlsx"
OUTPUT_JSON = "search_info.json"
LOG_FILE = "scraper.log"

# Constants
IMPLICIT_WAIT = 5
PAGE_LOAD_TIMEOUT = 15
MIN_DELAY = 1.5
MAX_DELAY = 3.5
MAX_RETRIES = 3
REQUEST_TIMEOUT = (5, 10)
EMAIL_EXTRACTION_ENABLED = True  # Can be disabled for faster scraping

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# =======================
# Utility Functions
# =======================
def is_valid_url(url: str) -> bool:
    """Validate URL format."""
    if not url:
        return False
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False

def is_valid_email(email: str) -> bool:
    """Basic email validation."""
    if not email:
        return False
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def clean_phone_number(phone: str) -> Optional[str]:
    """Clean and validate phone number."""
    if not phone:
        return None
    # Remove non-digit characters except + and -
    cleaned = re.sub(r'[^\d+\-]', '', phone)
    return cleaned if len(cleaned) >= 5 else None

def validate_website_url(url: str) -> Optional[str]:
    """Validate and normalize website URL."""
    if not url:
        return None
    
    # Add protocol if missing
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    return url if is_valid_url(url) else None

# def create_backup_filename(filename: str) -> str:
#     """Create backup filename with timestamp."""
#     name, ext = os.path.splitext(filename)
#     timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#     return f"{name}_backup_{timestamp}{ext}"

# =======================
# WebDriver Management
# =======================
@contextmanager
def get_driver(headless: bool = False):
    """Context manager for WebDriver to ensure proper cleanup."""
    driver = None
    try:
        options = Options()
        if headless:
            options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        driver = webdriver.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        driver.implicitly_wait(IMPLICIT_WAIT)
        yield driver
    except Exception as e:
        logger.error(f"Failed to initialize WebDriver: {e}")
        raise
    finally:
        if driver:
            try:
                driver.quit()
                logger.info("WebDriver closed successfully")
            except Exception as e:
                logger.error(f"Error closing WebDriver: {e}")

# ======================
# Fetch Page with Selenium
# ======================
def get_page_html(driver, category: str, page: int = 1, retries: int = MAX_RETRIES) -> Optional[str]:
    """Fetch search results page HTML with retry mechanism."""
    url = f"{BASE_URL}/{category}/p{page}"
    
    for attempt in range(retries):
        try:
            logger.info(f"Fetching page {page} (attempt {attempt + 1}/{retries})")
            driver.get(url)
            
            # Wait for page to load
            WebDriverWait(driver, PAGE_LOAD_TIMEOUT).until(
                EC.presence_of_all_elements_located((By.CLASS_NAME, "item-details"))
            )
            
            # Additional wait for dynamic content
            sleep(uniform(1, 2))
            
            return driver.page_source
            
        except TimeoutException:
            logger.warning(f"Timeout loading page {page} (attempt {attempt + 1})")
            if attempt == retries - 1:
                return None
            sleep(uniform(2, 5))  # Longer delay for retries
            
        except WebDriverException as e:
            logger.error(f"WebDriver error on page {page}: {e}")
            if attempt == retries - 1:
                return None
            sleep(uniform(3, 7))
    
    return None

# ======================
# Extract Email (Improved)
# ======================
def extract_email(website_url: str) -> Optional[str]:
    """Extract email with better error handling and validation."""
    if not EMAIL_EXTRACTION_ENABLED:
        return None
        
    if not website_url or not is_valid_url(website_url):
        return None
        
    email = None
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        resp = requests.get(website_url, headers=headers, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        
        if resp.status_code == 200:
            site_html = resp.text
            soup = BeautifulSoup(site_html, "html.parser")

            # 1️⃣ First try to find <a href="mailto:...">
            mailto = soup.find("a", href=re.compile(r"^mailto:", re.I))
            if mailto:
                email = mailto.get("href").replace("mailto:", "").strip()

            # 2️⃣ Fallback: regex search in whole HTML
            if not email:
                emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", site_html)
                if emails:
                    # Filter out common false positives
                    valid_emails = [e for e in emails if not any(x in e.lower() for x in ['example', 'test', 'noreply'])]
                    email = valid_emails[0] if valid_emails else emails[0]
                    
            # Validate email
            if email and not is_valid_email(email):
                email = None
                
    except requests.exceptions.Timeout:
        logger.debug(f"Timeout fetching website: {website_url}")
    except requests.exceptions.RequestException as e:
        logger.debug(f"Request error for {website_url}: {e}")
    except Exception as e:
        logger.debug(f"Unexpected error extracting email from {website_url}: {e}")

    return email

# ======================
# Parse businesses (Improved)
# ======================
def parse_businesses(driver, html: str) -> List[Dict]:
    """Parse businesses with better error handling and data validation."""
    soup = BeautifulSoup(html, "html.parser")
    businesses = soup.find_all("div", class_="item-details")
    parsed = []

    logger.info(f"Found {len(businesses)} businesses on page")

    for idx, business in enumerate(businesses, start=1):
        try:
            # Company name
            name_ele = business.find("a", class_="item-title")
            name = name_ele.get_text(strip=True) if name_ele else None

            # Address
            address_ele = business.find("a", class_="address-text")
            address = address_ele.get_text(strip=True) if address_ele else None

            # Phone numbers (with validation)
            phones = []
            try:
                selenium_business = driver.find_elements(By.CLASS_NAME, "item-details")[idx - 1]  
                phone_btn = selenium_business.find_element(By.CLASS_NAME, "call-us-click")
                driver.execute_script("arguments[0].click();", phone_btn)
                
                WebDriverWait(driver, 5).until(
                    lambda d: phone_btn.get_attribute("data-content") and "tel:" in phone_btn.get_attribute("data-content")
                )
                
                data_content = phone_btn.get_attribute("data-content")
                if data_content:
                    inner_html = BeautifulSoup(data_content, "html.parser")
                    numbers = [a.text.strip() for a in inner_html.find_all("a")]
                    # Clean and validate phone numbers
                    cleaned_numbers = [clean_phone_number(num) for num in numbers if clean_phone_number(num)]
                    phones.extend(cleaned_numbers)
                    
            except (NoSuchElementException, IndexError) as e:
                logger.debug(f"Phone button not found for business {idx}: {e}")
            except Exception as e:
                logger.debug(f"Phone fetch error for business {idx}: {e}")

            # Website (with validation)
            website_ele = business.find("a", class_="website")
            website = website_ele.get("href") if website_ele else None
            website = validate_website_url(website)

            # WhatsApp
            whatsapp_link = business.find("a", class_="whatsAppLink")
            whatsapp_link = whatsapp_link.get("href") if whatsapp_link else None

            # Email (only if website is valid)
            email = None
            if website:
                email = extract_email(website)

            # Categories
            categories = []
            cat_div = business.find("div", class_="cat-key-div")
            if cat_div:
                cat_links = cat_div.select(".onlyOne .category a")
                for c in cat_links:
                    cat_text = c.get_text(strip=True)
                    if cat_text:
                        categories.append(cat_text)

                others_span = cat_div.select_one(".onlyOne .others")
                if others_span and others_span.get("data-content"):
                    extra_cats = others_span["data-content"].replace("<br>", ",").split(",")
                    categories.extend([x.strip() for x in extra_cats if x.strip()])

            # Only add if we have at least a name
            if name:
                business_data = {
                    "اسم الشركة": name,
                    "العنوان": address,
                    "ارقام الهاتف": ", ".join(phones) if phones else None,
                    "الواتساب": whatsapp_link,
                    "موقع الشركه": website,
                    "البريد الالكتروني": email,
                    "التصنيفات": ", ".join(categories) if categories else None,
                    "تاريخ الاستخراج": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                parsed.append(business_data)

        except Exception as e:
            logger.error(f"Error parsing business {idx}: {e}")
            continue

    logger.info(f"Successfully parsed {len(parsed)} businesses")
    return parsed

# ======================
# Save results (Improved)
# ======================
def save_csv_only(data: List[Dict], csv_file: str) -> None:
    """Save data to CSV only."""
    if not data:
        logger.warning("No data to save")
        return
        
    df = pd.DataFrame(data)
    
    # # Create backup if file exists
    # if os.path.exists(csv_file):
    #     backup_file = create_backup_filename(csv_file)
    #     try:
    #         os.rename(csv_file, backup_file)
    #         logger.info(f"Created backup: {backup_file}")
    #     except Exception as e:
    #         logger.error(f"Failed to create backup: {e}")
    
    # Append to existing CSV if it exists
    if os.path.exists(csv_file):
        try:
            old_df = pd.read_csv(csv_file, encoding="utf-8-sig")
            df = pd.concat([old_df, df], ignore_index=True)
            # Remove duplicates based on company name and address
            df = df.drop_duplicates(subset=['اسم الشركة', 'العنوان'], keep='last')
        except Exception as e:
            logger.error(f"Error reading existing CSV: {e}")
    
    # Save CSV
    try:
        df.to_csv(csv_file, index=False, encoding="utf-8-sig")
        logger.info(f"Saved {len(df)} records to {csv_file}")
    except Exception as e:
        logger.error(f"Error saving CSV: {e}")

def save_excel(data: List[Dict], excel_file: str) -> None:
    """Save data to Excel file."""
    if not data:
        logger.warning("No data to save")
        return
        
    try:
        df = pd.DataFrame(data)
        df.to_excel(excel_file, index=False, engine="openpyxl")
        logger.info(f"Saved {len(df)} records to {excel_file}")
    except Exception as e:
        logger.error(f"Error saving Excel: {e}")

def save_json(data: List[Dict], json_file: str) -> None:
    """Save data to JSON file."""
    if not data:
        logger.warning("No data to save")
        return
        
    try:
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"Saved {len(data)} records to {json_file}")
    except Exception as e:
        logger.error(f"Error saving JSON: {e}")

# ======================
# Progress Tracking
# ======================
class ProgressTracker:
    def __init__(self, total_pages: int):
        self.total_pages = total_pages
        self.current_page = 0
        self.start_time = datetime.now()
        
    def update(self, page: int, businesses_count: int):
        self.current_page = page
        elapsed = datetime.now() - self.start_time
        progress = (page / self.total_pages) * 100
        
        if page > 0:
            avg_time_per_page = elapsed / page
            remaining_pages = self.total_pages - page
            estimated_remaining = avg_time_per_page * remaining_pages
            
            logger.info(f"Progress: {progress:.1f}% ({page}/{self.total_pages}) | "
                       f"Businesses: {businesses_count} | "
                       f"Elapsed: {elapsed} | "
                       f"ETA: {estimated_remaining}")

# ======================
# Main Scraper (Improved)
# ======================
def scrape_businesses(query: str = "عقارات", pages: int = 1, 
                     extract_emails: bool = True, headless: bool = False) -> List[Dict]:
    """Main scraping function with improved error handling and performance."""
    global EMAIL_EXTRACTION_ENABLED
    EMAIL_EXTRACTION_ENABLED = extract_emails
    
    all_businesses = []
    progress = ProgressTracker(pages)
    
    logger.info(f"Starting scraping for '{query}' - {pages} pages")
    
    with get_driver(headless=headless) as driver:
        for page in range(1, pages + 1):
            try:
                logger.info(f"📄 Scraping page {page}/{pages}...")
                
                html = get_page_html(driver, query, page)
                if not html:
                    logger.warning(f"Skipping page {page} due to loading failure")
                    continue
                    
                businesses = parse_businesses(driver, html)
                all_businesses.extend(businesses)
                
                # Update progress
                progress.update(page, len(all_businesses))
                
                # Save CSV after each page for progress tracking
                save_csv_only(all_businesses, OUTPUT_CSV)
                
                # Polite delay between pages
                if page < pages:  # Don't delay after the last page
                    delay = uniform(MIN_DELAY, MAX_DELAY)
                    logger.info(f"Waiting {delay:.1f} seconds...")
                    sleep(delay)
                    
            except KeyboardInterrupt:
                logger.info("Scraping interrupted by user")
                break
            except Exception as e:
                logger.error(f"Error on page {page}: {e}")
                continue
    
    # Save all formats
    if all_businesses:
        save_excel(all_businesses, OUTPUT_EXCEL)
        save_json(all_businesses, OUTPUT_JSON)
        
        total_time = datetime.now() - progress.start_time
        logger.info(f"✅ Scraping complete! {len(all_businesses)} businesses saved in {total_time}")
    else:
        logger.warning("No businesses were scraped")
    
    return all_businesses

# ======================
# Configuration Management
# ======================
def load_config() -> Dict:
    """Load configuration from file."""
    config_file = "scraper_config.json"
    default_config = {
        "query": "صيدليات",
        "pages": 100,
        "extract_emails": True,
        "headless": True,
        "min_delay": 1.5,
        "max_delay": 3.5,
        "max_retries": 3
    }
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return {**default_config, **config}
        except Exception as e:
            logger.error(f"Error loading config: {e}")
    
    return default_config

def save_config(config: Dict) -> None:
    """Save configuration to file."""
    config_file = "scraper_config.json"
    try:
        with open(config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        logger.info(f"Configuration saved to {config_file}")
    except Exception as e:
        logger.error(f"Error saving config: {e}")

# ======================
# Run Script
# ======================
if __name__ == "__main__":
    try:
        # Load configuration
        config = load_config()
        
        # Run scraper
        results = scrape_businesses(
            query=config["query"],
            pages=config["pages"],
            extract_emails=config["extract_emails"],
            headless=config["headless"]
        )
        
        # Print summary
        if results:
            print(f"\n📊 Summary:")
            print(f"   Total businesses: {len(results)}")
            print(f"   With emails: {sum(1 for r in results if r['البريد الالكتروني'])}")
            print(f"   With phones: {sum(1 for r in results if r['ارقام الهاتف'])}")
            print(f"   With websites: {sum(1 for r in results if r['موقع الشركه'])}")
            print(f"   Files created: {OUTPUT_CSV}, {OUTPUT_EXCEL}, {OUTPUT_JSON}")
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise