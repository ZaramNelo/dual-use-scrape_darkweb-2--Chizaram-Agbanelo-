import requests
import re
import json
import os
from datetime import datetime
from bs4 import BeautifulSoup
import time

# ============================================
# THE INPUT (exactly as given in the question)
# ============================================
config = {
    "target_sites": [
        "http://g7ejphhubv5idbbu3hb3wawrs5adw7tkx7yjabnf65xtzztgg4hcsqqd.onion",
        "http://archiveiya74codqgiixo33q62qlrqtkgmcitqx5u2oeqnmn5bpcbiyd.onion/"
    ],
    "data_types": ["emails", "usernames", "phone_numbers"],
    "filter": ["NV", "702"]
}

# ============================================
# EXTRACT FROM CONFIG
# ============================================
urls = config["target_sites"]
data_types = config["data_types"]
filter_keywords = config["filter"]

# ============================================
# TOR SETTINGS
# ============================================
TOR_PROXY = "socks5h://127.0.0.1:9150"

# ============================================
# THE SCRIPT
# ============================================

def check_tor():
    """Check if Tor is running"""
    try:
        test_session = requests.Session()
        test_session.proxies = {
            'http': TOR_PROXY,
            'https': TOR_PROXY
        }
        response = test_session.get('https://check.torproject.org/', timeout=10)
        if "Congratulations" in response.text:
            print("✓ Tor is running and working!")
            return True
        else:
            print("⚠ Tor is running but something seems off...")
            return True
    except Exception as e:
        print(f"✗ Tor doesn't seem to be running!")
        print(f"  Error: {e}")
        print("\n  TO FIX:")
        print("  1. Open Tor Browser and wait for it to connect")
        print("  2. Keep Tor Browser running while using this script")
        return False

def create_session():
    """Create a session that uses Tor"""
    session = requests.Session()
    session.proxies = {
        'http': TOR_PROXY,
        'https': TOR_PROXY
    }
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; rv:102.0) Gecko/20100101 Firefox/102.0'
    })
    return session

def extract_data_from_text(text):
    """Extract emails, usernames, and phone numbers from text"""
    extracted = {}
    
    if "emails" in data_types:
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        if emails:
            extracted["emails"] = list(set(emails))
    
    if "phone_numbers" in data_types:
        phones = re.findall(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text)
        if phones:
            extracted["phone_numbers"] = list(set(phones))
    
    if "usernames" in data_types:
        usernames = re.findall(r'@([A-Za-z0-9_]{3,30})', text)
        if usernames:
            extracted["usernames"] = list(set(usernames))
    
    return extracted

# ============================================
# MAIN
# ============================================

print("="*60)
print("DARK WEB SCRAPER")
print("="*60)
print(f"Targets: {len(urls)} sites")
print(f"Filter: {filter_keywords}")
print(f"Extracting: {data_types}")
print("="*60)

# Check Tor
if not check_tor():
    print("\nExiting - Tor is required!")
    exit(1)

# Create output folder
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
output_dir = f"scraped_data_{timestamp}"
os.makedirs(output_dir, exist_ok=True)

# Create Tor session
session = create_session()

results = []

# Process each site
for i, url in enumerate(urls, 1):
    print(f"\n{'─'*60}")
    print(f"[{i}/{len(urls)}] {url}")
    print(f"{'─'*60}")
    
    try:
        # Fetch page through Tor
        response = session.get(url, timeout=60)
        
        if response.status_code != 200:
            print(f"  ✗ Failed (Status: {response.status_code})")
            continue
        
        html = response.text
        print(f"  ✓ Downloaded ({len(html)} bytes)")
        
        # Parse HTML
        soup = BeautifulSoup(html, 'html.parser')
        for script in soup(["script", "style"]):
            script.decompose()
        text = soup.get_text(separator=' ', strip=True)
        
        # Apply filter - check if page contains desired strings
        text_lower = text.lower()
        matched_keywords = [kw for kw in filter_keywords if kw.lower() in text_lower]
        
        if not matched_keywords:
            print(f"  ✗ Filtered out - doesn't contain: {filter_keywords}")
            continue
        
        print(f"  ✓ Matched filters: {matched_keywords}")
        
        # Extract data types
        extracted = extract_data_from_text(text)
        
        if not extracted:
            print(f"  ✗ No {data_types} found on this page")
            continue
        
        # Print what we found
        for dtype, values in extracted.items():
            print(f"    {dtype}: {len(values)} found")
        
        # Save result
        title = soup.title.string if soup.title else "No title"
        results.append({
            "url": url,
            "title": title.strip() if title else "No title",
            "matched_filters": matched_keywords,
            "extracted_data": extracted,
            "scraped_at": datetime.now().isoformat()
        })
        print(f"  ✓ Data extracted and saved!")
        
        # Be respectful - wait between requests
        if i < len(urls):
            wait = 5
            print(f"  Waiting {wait} seconds...")
            time.sleep(wait)
    
    except requests.exceptions.Timeout:
        print(f"  ✗ Timeout - site took too long to respond")
    except requests.exceptions.ConnectionError:
        print(f"  ✗ Connection error - site may be offline")
    except Exception as e:
        print(f"  ✗ Error: {e}")

# ============================================
# SAVE RESULTS
# ============================================

print(f"\n{'='*60}")
print(f"SAVING RESULTS")
print(f"{'='*60}")

if results:
    # Save as JSON (scalable format)
    output_file = f"{output_dir}/results.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    # Summary
    total_emails = sum(len(r['extracted_data'].get('emails', [])) for r in results)
    total_phones = sum(len(r['extracted_data'].get('phone_numbers', [])) for r in results)
    total_usernames = sum(len(r['extracted_data'].get('usernames', [])) for r in results)
    
    print(f"✓ Results saved to: {output_file}")
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Sites scraped: {len(urls)}")
    print(f"Sites with matching data: {len(results)}")
    print(f"Emails extracted: {total_emails}")
    print(f"Phone numbers: {total_phones}")
    print(f"Usernames: {total_usernames}")
    print(f"\nOutput folder: {output_dir}/")
    
else:
    print("No data extracted from any sites.")
    print("Possible reasons:")
    print("  - Sites are offline")
    print("  - Pages don't contain filter keywords")
    print("  - Tor connection issues")

print("\nDone!")