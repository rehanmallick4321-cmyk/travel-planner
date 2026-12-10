"""TripCraft AI — Streamlit Edition (Optimized for Streamlit Community Cloud)."""

from datetime import date, timedelta
import json
import os
import re
import urllib.parse
import urllib.request
import streamlit as st
from supabase import Client, create_client

st.set_page_config(
    page_title="TripCraft AI - Smart Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom Styling ───────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
    .trip-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    .activity-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #2563eb;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.85rem;
    }
    .badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.4rem;
    }
    .badge-morning { background: #fef3c7; color: #92400e; }
    .badge-afternoon { background: #e0f2fe; color: #075985; }
    .badge-evening { background: #f3e8ff; color: #6b21a8; }
    .badge-night { background: #e0e7ff; color: #3730a3; }
    .badge-cat { background: #f1f5f9; color: #334155; }
  html, body, [data-testid="stAppViewContainer"] {
    background-color: #0f172a !important;
    background-image:
        linear-gradient(rgba(9, 13, 22, 0.42), rgba(15, 23, 42, 0.88)),
        url("https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1600&q=80") !important;
    background-size: cover !important;
    background-position: center !important;
    background-repeat: no-repeat !important;
    background-attachment: scroll !important;
    color: #f8fafc !important;
}

.stApp,
section[data-testid="stMain"],
.stMainBlockContainer,
.block-container {
    background: transparent !important;
    background-color: transparent !important;
}
.stApp, .stApp p, .stApp label, .stApp span, .stMarkdown, h1, h2, h3 {
    color: #f8fafc;
}

.activity-card, .activity-card p, .activity-card span, .activity-card div, .activity-card h4 {
    color: #0f172a;
}

/* Frosted dark-glass "Filter by status" box & inputs */
.stApp div[data-baseweb="select"] > div,
.stApp div[data-baseweb="input"] > div,
.stApp input,
.stApp textarea {
    background-color: rgba(15, 23, 42, 0.72) !important;
    backdrop-filter: blur(8px) !important;
    color: #f8fafc !important;
    border: 1px solid rgba(255, 255, 255, 0.25) !important;
    border-radius: 8px !important;
}

.stApp div[data-baseweb="select"] span,
.stApp div[data-baseweb="select"] div,
.stApp div[data-baseweb="select"] svg {
    background-color: transparent !important;
    color: #f8fafc !important;
    fill: #f8fafc !important;
}

/* Matching frosted dark dropdown popup ("all", "draft", "generated", "saved") */
div[data-baseweb="popover"],
div[data-baseweb="popover"] ul,
ul[role="listbox"],
li[role="option"] {
    background-color: rgba(15, 23, 42, 0.92) !important;
    color: #f8fafc !important;
    border-color: rgba(255, 255, 255, 0.15) !important;
}

li[role="option"]:hover,
li[role="option"][aria-selected="true"] {
    background-color: rgba(22, 163, 74, 0.35) !important;
    color: #ffffff !important;
}

/* Matching dark-glass sidebar & transparent top header */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {
    background-color: rgba(15, 23, 42, 0.85) !important;
    border-right: 1px solid rgba(255, 255, 255, 0.12) !important;
}

header[data-testid="stHeader"] {
    background-color: rgba(15, 23, 42, 0.55) !important;
}
.stApp {
    background-color: transparent !important;
    background-image:
        linear-gradient(rgba(9, 13, 22, 0.35), rgba(15, 23, 42, 0.72)),
        url("https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1600&q=80") !important;
    background-size: cover !important;
    background-position: center !important;
    background-repeat: no-repeat !important;
    background-attachment: scroll !important;
}
.stApp [data-testid="stMarkdownContainer"],
.stApp [data-testid="stMarkdownContainer"] *,
.stApp [data-testid="stText"],
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] *,
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricLabel"],
.stApp p, .stApp span, .stApp label, .stApp li {
    background-color: transparent !important;
    color: #f8fafc !important;
    text-shadow: 0 1px 4px rgba(0, 0, 0, 0.9), 0 0 8px rgba(0, 0, 0, 0.7) !important;
}

.stApp [data-testid="stVerticalBlockBorderWrapper"] {
    background-color: rgba(15, 23, 42, 0.65) !important;
}
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Configuration & Clients ──────────────────────────────────────────────────


def get_secret(key: str, default: str = "", cache: bool = True) -> str:
    """Read a secret from st.secrets first, then fall back to environment vars."""
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    if not os.getenv(key):
        from dotenv import load_dotenv

        load_dotenv()
    return os.getenv(key, default).strip()


FALLBACK_IMAGES = {
    "desert": "https://images.unsplash.com/photo-1509316785289-025f5b846b35?auto=format&fit=crop&w=1200&q=80",
    "adventure": "https://images.unsplash.com/photo-1533130061792-64b345e4a833?auto=format&fit=crop&w=1200&q=80",
    "nature": "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1200&q=80",
    "attraction": "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=1200&q=80",
    "culture": "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=1200&q=80",
    "entertainment": "https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=1200&q=80",
    "default": "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1200&q=80",
}

CATEGORY_QUERY_HINTS = {
    "desert": "sand dunes desert",
    "adventure": "outdoor adventure",
    "nature": "nature park lake mountain",
    "attraction": "landmark skyscraper architecture",
    "culture": "historic building architecture museum",
    "entertainment": "city night lights",
}

STOP_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "into",
    "tour",
    "trip",
    "visit",
    "explore",
    "experience",
    "local",
    "guided",
    "travel",
    "scenery",
    "landscape",
    "attraction",
    "attractions",
    "famous",
    "vip",
    "access",
}


def clean_search_query(title: str, location: str = "", destination: str = "") -> str:
    """Build a focused landmark/subject query while keeping specific place names intact."""
    combined = f"{location} {title} {destination}"
    no_parens = re.sub(r"\([^)]*\)", " ", combined)
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", no_parens).lower()
    tokens = []
    for word in cleaned.split():
        if len(word) > 2 and word not in STOP_WORDS and word not in tokens:
            tokens.append(word)
    return " ".join(tokens[:6])


def _search_unsplash(query: str, unsplash_access_key: str) -> str | None:
    """Return a landscape photo URL from Unsplash if available."""
    if not query or not unsplash_access_key:
        return None
    try:
        url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
            {
                "query": query,
                "orientation": "landscape",
                "per
