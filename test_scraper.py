"""
Test script for the improved business scraper.
This script runs a quick test with minimal pages to verify functionality.
"""

import sys
import os
from app import scrape_businesses, load_config, save_config

def test_scraper():
    """Run a quick test of the scraper with minimal settings."""
    print("🧪 Testing Business Scraper...")
    
    # Test configuration
    test_config = {
        "query": "عقارات",
        "pages": 2,  # Only 2 pages for testing
        "extract_emails": False,  # Disable email extraction for faster testing
        "headless": False,
        # "min_delay": 1.0,
        # "max_delay": 2.0,
        # "max_retries": 2
    }
    
    try:
        # Save test config
        save_config(test_config)
        print("✅ Configuration saved")
        
        # Run scraper
        print("🚀 Starting test scrape...")
        results = scrape_businesses(**test_config)
        
        # Check results
        if results:
            print(f"✅ Test successful! Scraped {len(results)} businesses")
            print(f"📊 Sample data:")
            for i, business in enumerate(results[:3]):  # Show first 3 businesses
                print(f"   {i+1}. {business['اسم الشركة']} - {business['العنوان']}")
            
            # Check output files
            files_to_check = ['search_info.csv', 'search_info.xlsx', 'search_info.json']
            for file in files_to_check:
                if os.path.exists(file):
                    print(f"✅ {file} created successfully")
                else:
                    print(f"❌ {file} not found")
                    
        else:
            print("❌ No businesses were scraped")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    
    print("🎉 Test completed successfully!")
    return True

if __name__ == "__main__":
    success = test_scraper()
    sys.exit(0 if success else 1)


