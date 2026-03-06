import sqlite3
import pandas as pd
from datetime import datetime, date
import json
import os

DB_PATH = "ads_database.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS competitor_ads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            competitor_brand TEXT NOT NULL,
            target_brand TEXT NOT NULL,
            ad_format TEXT,
            creative_theme TEXT,
            ad_copy TEXT,
            cta TEXT,
            landing_page TEXT,
            start_date TEXT,
            days_running INTEGER,
            status TEXT,
            ad_snapshot TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def insert_ad(ad: dict):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO competitor_ads
            (competitor_brand, target_brand, ad_format, creative_theme, ad_copy,
             cta, landing_page, start_date, days_running, status, ad_snapshot)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        ad.get("competitor_brand"),
        ad.get("target_brand"),
        ad.get("ad_format"),
        ad.get("creative_theme"),
        ad.get("ad_copy"),
        ad.get("cta"),
        ad.get("landing_page"),
        ad.get("start_date"),
        ad.get("days_running"),
        ad.get("status"),
        ad.get("ad_snapshot"),
    ))
    conn.commit()
    conn.close()


def bulk_insert_ads(ads: list):
    conn = get_connection()
    cursor = conn.cursor()
    for ad in ads:
        cursor.execute("""
            INSERT INTO competitor_ads
                (competitor_brand, target_brand, ad_format, creative_theme, ad_copy,
                 cta, landing_page, start_date, days_running, status, ad_snapshot)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ad.get("competitor_brand"),
            ad.get("target_brand"),
            ad.get("ad_format"),
            ad.get("creative_theme"),
            ad.get("ad_copy"),
            ad.get("cta"),
            ad.get("landing_page"),
            ad.get("start_date"),
            ad.get("days_running"),
            ad.get("status"),
            ad.get("ad_snapshot"),
        ))
    conn.commit()
    conn.close()


def get_all_ads() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM competitor_ads ORDER BY days_running DESC", conn)
    conn.close()
    return df


def get_new_ads(days=14) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        f"SELECT * FROM competitor_ads WHERE days_running <= {days} ORDER BY days_running ASC",
        conn
    )
    conn.close()
    return df


def get_long_running_ads(days=60) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        f"SELECT * FROM competitor_ads WHERE days_running > {days} ORDER BY days_running DESC",
        conn
    )
    conn.close()
    return df


def get_very_long_ads(days=90) -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        f"SELECT * FROM competitor_ads WHERE days_running > {days} ORDER BY days_running DESC",
        conn
    )
    conn.close()
    return df


def get_filtered_ads(target_brand=None, competitor_brand=None,
                     ad_format=None, creative_theme=None, max_days=None) -> pd.DataFrame:
    conn = get_connection()
    query = "SELECT * FROM competitor_ads WHERE 1=1"
    params = []

    if target_brand and target_brand != "All":
        query += " AND target_brand = ?"
        params.append(target_brand)
    if competitor_brand and competitor_brand != "All":
        query += " AND competitor_brand = ?"
        params.append(competitor_brand)
    if ad_format and ad_format != "All":
        query += " AND ad_format = ?"
        params.append(ad_format)
    if creative_theme and creative_theme != "All":
        query += " AND creative_theme = ?"
        params.append(creative_theme)
    if max_days:
        query += " AND days_running <= ?"
        params.append(max_days)

    query += " ORDER BY days_running DESC"
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def get_ad_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM competitor_ads")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def clear_all_ads():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM competitor_ads")
    conn.commit()
    conn.close()
