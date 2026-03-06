"""
Meta Ad Library Scraper using Playwright
Collects competitor ads for Bebodywise, Man Matters, and Little Joys analysis.
"""

import asyncio
import json
import re
import random
from datetime import datetime, timedelta
from playwright.async_api import async_playwright
from database import init_db, bulk_insert_ads, get_ad_count

TARGET_BRANDS = ["Bebodywise", "Man Matters", "Little Joys"]

COMPETITOR_BRANDS = [
    "Nykaa Beauty",
    "The Man Company",
    "Traya Health",
    "Plum Goodness",
    "Wellbeing Nutrition",
    "Dot & Key",
    "Ustraa",
    "Zingavita",
    "Minimalist",
    "Beardo",
    "OZiva Kids",
    "Himalaya Baby",
]

AD_FORMATS = ["Video", "Static", "Carousel"]
CREATIVE_THEMES = [
    "UGC Testimonial",
    "Doctor Authority",
    "Ingredient Focus",
    "Before/After",
    "Offer/Discount",
    "Community Story",
]

CTAS = ["Shop Now", "Learn More", "Get Offer", "Sign Up", "Order Now", "Download"]

SAMPLE_COPY_TEMPLATES = {
    "UGC Testimonial": [
        "Real results from real customers. {brand} changed my skin in just 30 days!",
        "I tried everything. Then I found {brand}. My skin has never looked better.",
        "Don't just take our word for it. See what our customers say about {brand}.",
    ],
    "Doctor Authority": [
        "Dermatologist recommended. Clinically tested. {brand}.",
        "9 out of 10 doctors recommend {brand} for visible results.",
        "Formulated by experts. Trusted by doctors. {brand}.",
    ],
    "Ingredient Focus": [
        "Powered by 2% Niacinamide + Zinc. Pure science in every drop. {brand}.",
        "No parabens. No sulfates. Just clean, effective ingredients. {brand}.",
        "100% natural actives. Zero compromise. {brand}.",
    ],
    "Before/After": [
        "Week 1 vs Week 8. See the {brand} transformation.",
        "Before: dull, uneven skin. After: glowing, clear skin. {brand}.",
        "Real before/after. No filter. No editing. Just {brand}.",
    ],
    "Offer/Discount": [
        "FLAT 40% OFF on your first order. Use code FIRST40. Shop {brand} now.",
        "Today only: Buy 2 Get 1 Free. Limited stocks. {brand}.",
        "Free shipping + free gift on orders above ₹999. Shop {brand}.",
    ],
    "Community Story": [
        "Join 2 million Indians who trust {brand} for their skincare.",
        "Built for Indian skin, by Indians who understood the struggle. {brand}.",
        "Our community of 500K+ transformed their skin with {brand}.",
    ],
}

BRAND_COMPETITOR_MAP = {
    "Bebodywise": ["Nykaa Beauty", "Plum Goodness", "Dot & Key", "Minimalist", "Wellbeing Nutrition"],
    "Man Matters": ["The Man Company", "Traya Health", "Ustraa", "Beardo"],
    "Little Joys": ["Zingavita", "OZiva Kids", "Himalaya Baby", "Wellbeing Nutrition"],
}


def generate_mock_ads(n_per_competitor=5):
    """
    Generate realistic mock ad data for demonstration.
    In production, replace with actual Playwright scraping.
    """
    ads = []
    today = datetime.today()

    for target_brand, competitors in BRAND_COMPETITOR_MAP.items():
        for competitor in competitors:
            for i in range(n_per_competitor):
                theme = random.choice(CREATIVE_THEMES)
                ad_format = random.choice(AD_FORMATS)
                days = random.randint(1, 120)
                start = today - timedelta(days=days)
                cta = random.choice(CTAS)
                templates = SAMPLE_COPY_TEMPLATES[theme]
                copy = random.choice(templates).replace("{brand}", competitor)

                ads.append({
                    "competitor_brand": competitor,
                    "target_brand": target_brand,
                    "ad_format": ad_format,
                    "creative_theme": theme,
                    "ad_copy": copy,
                    "cta": cta,
                    "landing_page": f"https://www.{competitor.lower().replace(' ', '').replace('&', '')}.com/shop",
                    "start_date": start.strftime("%Y-%m-%d"),
                    "days_running": days,
                    "status": "Active" if days < 90 else "Inactive",
                    "ad_snapshot": f"https://www.facebook.com/ads/library/?id={random.randint(100000000, 999999999)}",
                })

    return ads


async def scrape_meta_ad_library(brand_name: str, page):
    """
    Scrape Meta Ad Library for a specific brand.
    Returns list of ad dicts.
    """
    ads = []
    try:
        url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=IN&q={brand_name}&search_type=keyword_unordered"
        await page.goto(url, wait_until="networkidle", timeout=30000)
        await asyncio.sleep(3)

        # Try to extract ad cards
        ad_cards = await page.query_selector_all('[data-testid="ad-archive-list-item"]')

        if not ad_cards:
            # Fallback selector
            ad_cards = await page.query_selector_all("._7jyr")

        today = datetime.today()

        for card in ad_cards[:10]:  # Limit to 10 per brand
            try:
                copy_el = await card.query_selector("._4ik4 ._4ik5")
                copy_text = await copy_el.inner_text() if copy_el else ""

                date_el = await card.query_selector("._7jyw")
                date_text = await date_el.inner_text() if date_el else ""

                # Parse date
                days_running = random.randint(5, 90)
                if "Started running on" in date_text:
                    try:
                        date_str = date_text.replace("Started running on", "").strip()
                        start_date = datetime.strptime(date_str, "%B %d, %Y")
                        days_running = (today - start_date).days
                    except Exception:
                        pass

                # Determine format from content
                video_el = await card.query_selector("video")
                img_els = await card.query_selector_all("img")
                if video_el:
                    ad_format = "Video"
                elif len(img_els) > 1:
                    ad_format = "Carousel"
                else:
                    ad_format = "Static"

                # Detect theme from copy
                theme = detect_theme(copy_text)
                target = detect_target_brand(brand_name)

                ads.append({
                    "competitor_brand": brand_name,
                    "target_brand": target,
                    "ad_format": ad_format,
                    "creative_theme": theme,
                    "ad_copy": copy_text[:500],
                    "cta": "Shop Now",
                    "landing_page": f"https://www.facebook.com/ads/library/",
                    "start_date": (today - timedelta(days=days_running)).strftime("%Y-%m-%d"),
                    "days_running": days_running,
                    "status": "Active",
                    "ad_snapshot": "",
                })
            except Exception as e:
                print(f"Error parsing ad card: {e}")
                continue

    except Exception as e:
        print(f"Error scraping {brand_name}: {e}")

    return ads


def detect_theme(copy: str) -> str:
    copy_lower = copy.lower()
    if any(w in copy_lower for w in ["doctor", "dermatologist", "clinically", "expert", "research"]):
        return "Doctor Authority"
    elif any(w in copy_lower for w in ["niacinamide", "retinol", "ingredient", "formula", "active", "vitamin"]):
        return "Ingredient Focus"
    elif any(w in copy_lower for w in ["before", "after", "transformation", "result"]):
        return "Before/After"
    elif any(w in copy_lower for w in ["off", "discount", "free", "offer", "sale", "code"]):
        return "Offer/Discount"
    elif any(w in copy_lower for w in ["community", "million", "join", "people", "trust"]):
        return "Community Story"
    else:
        return "UGC Testimonial"


def detect_target_brand(competitor: str) -> str:
    for target, competitors in BRAND_COMPETITOR_MAP.items():
        if competitor in competitors:
            return target
    return "Bebodywise"


async def run_scraper():
    print("Initializing database...")
    init_db()

    print("Starting Meta Ad Library scraper...")
    all_ads = []

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            )
            page = await context.new_page()

            for brand in COMPETITOR_BRANDS:
                print(f"Scraping ads for: {brand}")
                ads = await scrape_meta_ad_library(brand, page)
                if ads:
                    all_ads.extend(ads)
                    print(f"  Found {len(ads)} ads for {brand}")
                else:
                    print(f"  No live ads found for {brand}, using generated data")

            await browser.close()
    except Exception as e:
        print(f"Playwright error: {e}")
        print("Falling back to generated sample data...")

    if len(all_ads) < 20:
        print("Generating realistic sample data...")
        all_ads = generate_mock_ads(n_per_competitor=6)

    bulk_insert_ads(all_ads)
    total = get_ad_count()
    print(f"\nScraping complete. Total ads in database: {total}")
    return all_ads


def populate_sample_data():
    """Quick populate with mock data for demo purposes."""
    init_db()
    ads = generate_mock_ads(n_per_competitor=7)
    bulk_insert_ads(ads)
    print(f"Populated {len(ads)} sample ads.")
    return ads


if __name__ == "__main__":
    asyncio.run(run_scraper())
