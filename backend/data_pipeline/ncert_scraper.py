"""
NCERT Textbook Scraper
======================
Downloads NCERT textbook PDFs from ncert.nic.in for Grades 6-12.
Organizes them by Grade → Subject → Chapter.

Usage:
    python ncert_scraper.py --grades 6 7 8 9 10 11 12
    python ncert_scraper.py --grades 10 --subjects Science Maths
"""

import os
import re
import time
import argparse
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

BASE_URL = "https://ncert.nic.in/textbook.php"
PDF_BASE = "https://ncert.nic.in"
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "ncert_raw")

# NCERT book codes mapped to grades and subjects
# These are the codes used in NCERT's URL scheme
BOOK_CODES = {
    "6": {
        "Science": "fesc1",
        "Maths": "feml1",
        "Social Science": "fess1",
    },
    "7": {
        "Science": "gesc1",
        "Maths": "geml1",
        "Social Science": "gess1",
    },
    "8": {
        "Science": "hesc1",
        "Maths": "heml1",
        "Social Science": "hess1",
    },
    "9": {
        "Science": "iesc1",
        "Maths": "ieml1",
        "Social Science": "iess1",
    },
    "10": {
        "Science": "jesc1",
        "Maths": "jeml1",
        "Social Science": "jess1",
    },
    "11": {
        "Physics Part 1": "keph1",
        "Physics Part 2": "keph2",
        "Chemistry Part 1": "kech1",
        "Chemistry Part 2": "kech2",
        "Biology": "kebo1",
        "Maths": "keml1",
        "Accountancy Part 1": "keac1",
        "Economics": "keec1",
        "Business Studies": "kebs1",
        "History": "kehi1",
        "Political Science": "keps1",
    },
    "12": {
        "Physics Part 1": "leph1",
        "Physics Part 2": "leph2",
        "Chemistry Part 1": "lech1",
        "Chemistry Part 2": "lech2",
        "Biology": "lebo1",
        "Maths Part 1": "leml1",
        "Maths Part 2": "leml2",
        "Accountancy Part 1": "leac1",
        "Accountancy Part 2": "leac2",
        "Economics": "leec1",
        "Business Studies": "lebs1",
        "History Part 1": "lehi1",
        "History Part 2": "lehi2",
        "Political Science Part 1": "leps1",
        "Political Science Part 2": "leps2",
    },
}


def get_chapter_links(book_code):
    """Construct chapter PDF URLs using NCERT's known URL pattern.
    
    NCERT renders chapter links via client-side JavaScript, so static
    scraping doesn't work. Instead, we construct URLs directly using
    the verified pattern: textbook/pdf/{book_code}{chapter_2digit}.pdf
    """
    links = []
    # Prelims page (00) + up to 20 chapters
    for i in range(0, 21):
        ch_num = str(i).zfill(2)
        pdf_url = f"{PDF_BASE}/textbook/pdf/{book_code}{ch_num}.pdf"
        label = "Prelims" if i == 0 else f"Chapter {i}"
        links.append({"name": label, "url": pdf_url})
    return links



def download_pdf(url, save_path):
    """Download a single PDF file."""
    if os.path.exists(save_path):
        return True  # Already downloaded

    try:
        resp = requests.get(url, timeout=60, stream=True)
        if resp.status_code == 200 and "pdf" in resp.headers.get("Content-Type", "").lower():
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            with open(save_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        else:
            return False
    except requests.RequestException:
        return False


def scrape_grade(grade, subjects=None):
    """Scrape all books for a given grade."""
    available = BOOK_CODES.get(str(grade), {})
    if not available:
        print(f"[!] No books configured for Grade {grade}")
        return

    if subjects:
        available = {k: v for k, v in available.items() if k in subjects}

    print(f"\n{'='*60}")
    print(f"  Grade {grade}: {len(available)} subject(s)")
    print(f"{'='*60}")

    for subject, book_code in available.items():
        print(f"\n  📘 {subject} (code: {book_code})")
        chapters = get_chapter_links(book_code)
        print(f"     Found {len(chapters)} chapter(s)")

        save_dir = os.path.join(OUTPUT_DIR, f"grade_{grade}", subject.replace(" ", "_"))
        os.makedirs(save_dir, exist_ok=True)

        downloaded = 0
        for ch in tqdm(chapters, desc=f"     Downloading", leave=False):
            # Clean filename
            safe_name = re.sub(r'[^\w\s-]', '', ch['name'])[:80] + ".pdf"
            save_path = os.path.join(save_dir, safe_name)

            if download_pdf(ch["url"], save_path):
                downloaded += 1

            time.sleep(0.5)  # Be polite to NCERT servers

        print(f"     ✅ Downloaded {downloaded}/{len(chapters)} chapters")


def main():
    global OUTPUT_DIR

    parser = argparse.ArgumentParser(description="NCERT Textbook Scraper")
    parser.add_argument("--grades", nargs="+", default=["6", "7", "8", "9", "10", "11", "12"],
                        help="Grades to scrape (default: all 6-12)")
    parser.add_argument("--subjects", nargs="*", default=None,
                        help="Specific subjects to scrape (default: all)")
    parser.add_argument("--output", default=OUTPUT_DIR,
                        help="Output directory for downloaded PDFs")
    args = parser.parse_args()

    OUTPUT_DIR = args.output

    print("NCERT Textbook Scraper")
    print(f"   Target grades: {', '.join(args.grades)}")
    print(f"   Output: {OUTPUT_DIR}")

    for grade in args.grades:
        scrape_grade(grade, args.subjects)

    print(f"\nAll done! PDFs saved to: {OUTPUT_DIR}")



if __name__ == "__main__":
    main()
