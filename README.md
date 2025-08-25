# Business Scraper - Yellow Pages Egypt

A robust web scraper for extracting business information from Yellow Pages Egypt (yellowpages.com.eg).

## 🚀 Features

- **Multi-format Export**: CSV, Excel, and JSON output
- **Robust Error Handling**: Retry mechanisms and graceful failure recovery
- **Progress Tracking**: Real-time progress with ETA estimation
- **Data Validation**: URL, email, and phone number validation
- **Configurable**: Easy customization via JSON config file
- **Logging**: Comprehensive logging with file output
- **Resource Management**: Proper WebDriver cleanup
- **Anti-Detection**: Stealth mode to avoid being blocked
- **Backup System**: Automatic backup of existing files

## 📋 Requirements

- Python 3.7+
- Chrome browser
- ChromeDriver (automatically managed by Selenium)

## 🛠️ Installation

1. **Clone or download the project**
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Chrome browser** (if not already installed)

## ⚙️ Configuration

Edit `scraper_config.json` to customize settings:

```json
{
  "query": "عقارات",
  "pages": 100,
  "extract_emails": true,
  "headless": false,
  "min_delay": 1.5,
  "max_delay": 3.5,
  "max_retries": 3
}
```

### Configuration Options

| Option | Description | Default |
|--------|-------------|---------|
| `query` | Search category (Arabic) | "عقارات" |
| `pages` | Number of pages to scrape | 100 |
| `extract_emails` | Extract emails from websites | true |
| `headless` | Run browser in background | false |
| `min_delay` | Minimum delay between pages (seconds) | 1.5 |
| `max_delay` | Maximum delay between pages (seconds) | 3.5 |
| `max_retries` | Maximum retry attempts per page | 3 |

## 🚀 Usage

### Basic Usage
```bash
python app.py
```

### Programmatic Usage
```python
from app import scrape_businesses

# Scrape 50 pages of real estate businesses
results = scrape_businesses(
    query="عقارات",
    pages=50,
    extract_emails=True,
    headless=False
)
```

### Custom Configuration
```python
from app import scrape_businesses, load_config, save_config

# Load custom config
config = load_config()
config["pages"] = 25
config["extract_emails"] = False
save_config(config)

# Run with custom settings
results = scrape_businesses(**config)
```

## 📊 Output Files

The scraper generates three output files:

1. **`search_info.csv`** - Main data in CSV format
2. **`search_info.xlsx`** - Excel format for easy viewing
3. **`search_info.json`** - JSON format for programmatic use

### Data Fields

| Field (Arabic) | Field (English) | Description |
|----------------|-----------------|-------------|
| اسم الشركة | Company Name | Business name |
| العنوان | Address | Business address |
| ارقام الهاتف | Phone Numbers | Contact phone numbers |
| الواتساب | WhatsApp | WhatsApp contact link |
| موقع الشركه | Website | Company website |
| البريد الالكتروني | Email | Contact email |
| التصنيفات | Categories | Business categories |
| تاريخ الاستخراج | Extraction Date | When data was scraped |

## 🔧 Advanced Features

### Progress Tracking
The scraper provides real-time progress updates:
```
Progress: 45.0% (45/100) | Businesses: 1,350 | Elapsed: 0:15:30 | ETA: 0:18:45
```

### Error Recovery
- Automatic retry on page load failures
- Graceful handling of missing elements
- Continues scraping even if some pages fail

### Data Quality
- URL validation and normalization
- Email format validation
- Phone number cleaning and validation
- Duplicate removal based on company name and address

### Backup System
- Automatic backup of existing files before overwriting
- Timestamped backup files (e.g., `search_info_backup_20231201_143022.csv`)

## 📝 Logging

Logs are saved to `scraper.log` with detailed information:
- Page loading status
- Error messages and stack traces
- Progress updates
- Data extraction statistics

## ⚠️ Important Notes

### Rate Limiting
- The scraper includes polite delays between requests
- Adjust `min_delay` and `max_delay` if needed
- Be respectful of the website's resources

### Legal Considerations
- Ensure compliance with the website's terms of service
- Use responsibly and ethically
- Consider implementing rate limiting for large-scale scraping

### Performance Tips
- Disable email extraction (`extract_emails: false`) for faster scraping
- Adjust page count based on your needs

## 🐛 Troubleshooting

### Common Issues

1. **ChromeDriver not found**
   - Install Chrome browser
   - Selenium will automatically download ChromeDriver

2. **Page loading timeouts**
   - Increase `page_load_timeout` in config
   - Check internet connection
   - Verify the website is accessible

3. **Memory issues with large datasets**
   - Reduce number of pages
   - Process data in batches
   - Monitor system resources

4. **Anti-bot detection**
   - Increase delays between requests
   - Check if IP is blocked

### Debug Mode
Enable debug logging by modifying the logging level in the code:
```python
logging.basicConfig(level=logging.DEBUG)
```

## 🤝 Contributing

Feel free to submit issues and enhancement requests!

## 📄 License

This project is for educational purposes. Please respect the target website's terms of service.


