"""
AI Insight Engine for Competitor Ad War Room
Analyzes competitor ad data and generates strategic intelligence.
"""

import json
import os
import pandas as pd
from database import get_all_ads, get_long_running_ads, get_new_ads


def build_dataset_summary(df: pd.DataFrame) -> dict:
    """Build a structured summary of the ad dataset for AI analysis."""
    if df.empty:
        return {}

    summary = {
        "total_ads": len(df),
        "target_brands": df["target_brand"].unique().tolist(),
        "competitor_brands": df["competitor_brand"].unique().tolist(),
        "format_distribution": df["ad_format"].value_counts().to_dict(),
        "theme_distribution": df["creative_theme"].value_counts().to_dict(),
        "status_distribution": df["status"].value_counts().to_dict(),
        "avg_days_running": round(df["days_running"].mean(), 1),
        "new_ads_count": len(df[df["days_running"] <= 14]),
        "long_running_count": len(df[df["days_running"] > 60]),
        "very_long_running_count": len(df[df["days_running"] > 90]),
    }

    # Per-brand breakdown
    brand_breakdown = {}
    for brand in df["competitor_brand"].unique():
        brand_df = df[df["competitor_brand"] == brand]
        brand_breakdown[brand] = {
            "total_ads": len(brand_df),
            "formats": brand_df["ad_format"].value_counts().to_dict(),
            "themes": brand_df["creative_theme"].value_counts().to_dict(),
            "avg_days": round(brand_df["days_running"].mean(), 1),
            "long_running": len(brand_df[brand_df["days_running"] > 60]),
        }
    summary["brand_breakdown"] = brand_breakdown

    # Top performing (long running) ads
    top_ads = df[df["days_running"] > 60].nlargest(5, "days_running")[
        ["competitor_brand", "creative_theme", "ad_format", "days_running", "ad_copy"]
    ].to_dict("records")
    summary["top_performing_ads"] = top_ads

    # Recent launches
    new_ads = df[df["days_running"] <= 14].nsmallest(5, "days_running")[
        ["competitor_brand", "creative_theme", "ad_format", "days_running", "ad_copy"]
    ].to_dict("records")
    summary["recent_launches"] = new_ads

    # Per target brand analysis
    target_analysis = {}
    for target in df["target_brand"].unique():
        target_df = df[df["target_brand"] == target]
        target_analysis[target] = {
            "competitors_count": target_df["competitor_brand"].nunique(),
            "top_theme": target_df["creative_theme"].mode()[0] if not target_df.empty else "N/A",
            "top_format": target_df["ad_format"].mode()[0] if not target_df.empty else "N/A",
            "avg_days": round(target_df["days_running"].mean(), 1),
        }
    summary["target_brand_analysis"] = target_analysis

    return summary


def detect_creative_gaps(df: pd.DataFrame) -> list:
    """Identify creative gaps and market opportunities."""
    gaps = []

    if df.empty:
        return gaps

    # Format gaps
    format_counts = df["ad_format"].value_counts()
    total = len(df)

    if format_counts.get("Carousel", 0) / total < 0.15:
        gaps.append({
            "type": "Format Gap",
            "signal": "Carousel ads are heavily underutilized",
            "detail": f"Only {format_counts.get('Carousel', 0)} out of {total} ads use Carousel format ({round(format_counts.get('Carousel', 0)/total*100)}%). Educational ingredient storytelling via carousels is a white space.",
            "opportunity": "Launch carousel ads with step-by-step ingredient education or routine-building content."
        })

    if format_counts.get("Video", 0) / total < 0.25:
        gaps.append({
            "type": "Format Gap",
            "signal": "Video ads are underrepresented",
            "detail": f"Only {round(format_counts.get('Video', 0)/total*100)}% of ads are video. Competitors may be missing emotional storytelling opportunities.",
            "opportunity": "Invest in short-form video ads (15–30s) featuring real customer stories."
        })

    # Theme gaps
    theme_counts = df["creative_theme"].value_counts()

    if theme_counts.get("Community Story", 0) / total < 0.1:
        gaps.append({
            "type": "Messaging Gap",
            "signal": "Community-driven storytelling is rare",
            "detail": f"Community Story theme appears in only {theme_counts.get('Community Story', 0)} ads. Brands aren't leveraging social proof at scale.",
            "opportunity": "Build a community-proof campaign showing collective transformation. Feature real user numbers."
        })

    if theme_counts.get("Doctor Authority", 0) / total < 0.12:
        gaps.append({
            "type": "Credibility Gap",
            "signal": "Doctor authority messaging is concentrated among few brands",
            "detail": f"Only {theme_counts.get('Doctor Authority', 0)} ads use doctor/expert credibility signals. Most brands rely on emotional appeals.",
            "opportunity": "Incorporate dermatologist endorsements or clinical study citations to differentiate on trust."
        })

    # Brand concentration
    for brand_col in ["competitor_brand"]:
        brand_theme = df.groupby([brand_col, "creative_theme"]).size().reset_index(name="count")
        for brand in df[brand_col].unique():
            brand_data = brand_theme[brand_theme[brand_col] == brand]
            if not brand_data.empty:
                dominant_theme_count = brand_data["count"].max()
                total_brand_ads = brand_data["count"].sum()
                if dominant_theme_count / total_brand_ads > 0.6:
                    dominant_theme = brand_data.loc[brand_data["count"].idxmax(), "creative_theme"]
                    gaps.append({
                        "type": "Competitor Vulnerability",
                        "signal": f"{brand} is over-indexed on {dominant_theme}",
                        "detail": f"{round(dominant_theme_count/total_brand_ads*100)}% of {brand}'s ads use {dominant_theme}. This creates predictability.",
                        "opportunity": f"Counter {brand}'s {dominant_theme} ads with a contrasting approach — e.g., if they rely on discounts, lead with ingredient science."
                    })

    # Video storytelling gap
    video_ugc = df[(df["ad_format"] == "Video") & (df["creative_theme"] == "UGC Testimonial")]
    if len(video_ugc) / max(total, 1) < 0.08:
        gaps.append({
            "type": "Creative Combination Gap",
            "signal": "Video + UGC combination is underexplored",
            "detail": f"Only {len(video_ugc)} ads combine Video format with UGC Testimonial. This high-trust combination is widely underused.",
            "opportunity": "Create authentic video testimonials — raw, unfiltered customer stories perform better than polished ads."
        })

    return gaps[:6]  # Return top 6 gaps


def generate_competitor_insights(df: pd.DataFrame = None) -> dict:
    """
    Main AI insight generation function.
    Analyzes ad data and returns structured intelligence report.
    """
    if df is None:
        df = get_all_ads()

    if df.empty:
        return {"error": "No ad data available. Please run the scraper first."}

    summary = build_dataset_summary(df)
    gaps = detect_creative_gaps(df)

    # Build the prompt
    prompt = f"""You are a D2C marketing intelligence analyst. Analyze this competitor ad dataset and generate strategic insights.

DATASET SUMMARY:
{json.dumps(summary, indent=2)}

OBSERVED CREATIVE GAPS:
{json.dumps(gaps, indent=2)}

Generate a Strategic Intelligence Report in the following EXACT JSON format:

{{
  "headline_insight": "One powerful sentence summarizing the most important finding",
  "creative_trend": "What creative format trend is dominating and why",
  "messaging_trend": "What messaging theme is winning and what it signals",
  "longevity_signal": "What the longest-running ads reveal about competitor strategy",
  "strategy_shifts": "Any signals of new campaigns, repositioning, or format changes",
  "competitor_positioning": "How different competitors are positioning themselves",
  "evidence": [
    "Specific evidence point 1 from the data",
    "Specific evidence point 2 from the data",
    "Specific evidence point 3 from the data"
  ],
  "strategic_implication": "What this means for Bebodywise / Man Matters / Little Joys",
  "recommended_action": "The single most important marketing action to take now",
  "monday_morning_actions": [
    "Action 1: Specific, testable, derived from competitor data",
    "Action 2: Specific, testable, derived from competitor data",
    "Action 3: Specific, testable, derived from competitor data",
    "Action 4: Specific, testable, derived from competitor data",
    "Action 5: Specific, testable, derived from competitor data"
  ]
}}

Rules:
- Every insight must be grounded in the actual data provided
- No generic marketing advice
- Reference specific brands, formats, and themes from the dataset
- Monday Morning Actions must be immediately testable
- Be precise and data-driven"""

    # Try Anthropic API
    try:
        import anthropic
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=2000,
            messages=[{"role": "user", "content": prompt}]
        )
        raw = response.content[0].text.strip()

        # Extract JSON
        if "```json" in raw:
            raw = raw.split("```json")[1].split("```")[0].strip()
        elif "```" in raw:
            raw = raw.split("```")[1].split("```")[0].strip()

        result = json.loads(raw)
        result["gaps"] = gaps
        result["summary"] = summary
        return result

    except ImportError:
        pass
    except Exception as e:
        print(f"API error: {e}")

    # Fallback: Generate rule-based insights
    return generate_fallback_insights(summary, gaps)


def generate_fallback_insights(summary: dict, gaps: list) -> dict:
    """Generate insights without API access using rule-based analysis."""
    df = get_all_ads()

    top_format = max(summary.get("format_distribution", {"Video": 0}),
                     key=summary.get("format_distribution", {}).get)
    top_theme = max(summary.get("theme_distribution", {"UGC Testimonial": 0}),
                    key=summary.get("theme_distribution", {}).get)
    avg_days = summary.get("avg_days_running", 30)
    long_running = summary.get("long_running_count", 0)
    total = summary.get("total_ads", 0)

    headline = f"{top_format} ads with {top_theme} messaging dominate competitor spend — {long_running} ads running 60+ days signal validated creatives your team hasn't tested yet."

    monday_actions = [
        f"Launch a {top_format} ad using {top_theme} messaging — competitors are scaling this combination",
        f"Audit your top 3 competitors' {top_format} ads running 60+ days and reverse-engineer their hooks",
        "Test a before/after Carousel ad showing product results in 30 days — this format is underused",
        "Create a doctor-authority Static ad with a clinical claim — credibility gaps exist in the market",
        "Run a UGC Video testimonial ad with raw customer footage — authenticity outperforms polished content"
    ]

    # Customize based on actual data
    if gaps:
        first_gap = gaps[0]
        monday_actions[0] = f"PRIORITY: {first_gap.get('opportunity', monday_actions[0])}"

    return {
        "headline_insight": headline,
        "creative_trend": f"{top_format} format leads with {summary['format_distribution'].get(top_format, 0)} ads. Competitors are doubling down on this format.",
        "messaging_trend": f"{top_theme} is the dominant messaging theme ({summary['theme_distribution'].get(top_theme, 0)} ads). This signals that social proof and authenticity are winning.",
        "longevity_signal": f"{long_running} ads have been running 60+ days. These creatives have been validated by competitor spend data.",
        "strategy_shifts": f"{summary.get('new_ads_count', 0)} new ads launched in the last 14 days suggest active testing cycles across competitors.",
        "competitor_positioning": "Competitors are split between authority-building (Doctor/Ingredient ads) and conversion-focused (Offer/UGC ads).",
        "evidence": [
            f"{top_format} format accounts for {summary['format_distribution'].get(top_format, 0)} out of {total} total ads",
            f"Average ad runs for {avg_days} days before being pulled — suggesting longer testing windows",
            f"{summary.get('very_long_running_count', 0)} ads running 90+ days represent high-confidence evergreen creatives"
        ],
        "strategic_implication": "The market is converging on a few winning creative formulas. Early movers who test contrarian formats (e.g., educational Carousels) have first-mover advantage.",
        "recommended_action": f"Launch 3 test creatives this week: one {top_format} with {top_theme}, one Carousel with ingredient science, and one Video UGC testimonial.",
        "monday_morning_actions": monday_actions,
        "gaps": gaps,
        "summary": summary
    }
