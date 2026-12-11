"""TripCraft AI — Streamlit Edition (Optimized for Streamlit Community Cloud)."""

import base64
import hashlib
import html
import json
import os
import re
import secrets
import urllib.parse
import urllib.request
from datetime import date, timedelta

import streamlit as st
import streamlit.components.v1 as components
from supabase import Client, create_client

st.set_page_config(
    page_title="TripCraft AI - Smart Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_pwa_support() -> None:
    """Make the app installable as a Progressive Web App on phones.

    Streamlit doesn't give us a way to add tags to the page's own <head>, so
    this runs a tiny script inside a hidden component and has it reach up to
    the parent page (same-origin, so this is allowed) to add them itself.
    Needs `enableStaticServing = true` in .streamlit/config.toml, with the
    manifest, icons and service worker placed in a `static/` folder next to
    this script, so they're reachable at `<app-url>/app/static/...`.
    """
    components.html(
        """
        <script>
        (function () {
            const doc = window.parent.document;

            if (!doc.querySelector('link[rel="manifest"]')) {
                const link = doc.createElement('link');
                link.rel = 'manifest';
                link.href = 'app/static/manifest.json';
                doc.head.appendChild(link);
            }
            if (!doc.querySelector('link[rel="apple-touch-icon"]')) {
                const icon = doc.createElement('link');
                icon.rel = 'apple-touch-icon';
                icon.href = 'app/static/icon-192.png';
                doc.head.appendChild(icon);
            }
            const metas = {
                'theme-color': '#0f172a',
                'apple-mobile-web-app-capable': 'yes',
                'apple-mobile-web-app-status-bar-style': 'black-translucent',
                'apple-mobile-web-app-title': 'TripCraft',
            };
            for (const [name, content] of Object.entries(metas)) {
                if (!doc.querySelector(`meta[name="${name}"]`)) {
                    const m = doc.createElement('meta');
                    m.name = name;
                    m.content = content;
                    doc.head.appendChild(m);
                }
            }
            if ('serviceWorker' in navigator) {
                navigator.serviceWorker.register('app/static/sw.js').catch(() => {});
            }
        })();
        </script>
        """,
        height=0,
        width=0,
    )


inject_pwa_support()

DEFAULT_APP_URL = "https://travel-planner-2ovr5tn5z5dycsmepncfjt.streamlit.app"

# ── Custom Styling ───────────────────────────────────────────────────────────

st.markdown(
    """
    <style>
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
            linear-gradient(rgba(9, 13, 22, 0.35), rgba(15, 23, 42, 0.72)),
            url("https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1600&q=80") !important;
        background-size: cover !important;
        background-position: center !important;
        background-repeat: no-repeat !important;
        background-attachment: scroll !important;
        color: #f8fafc !important;
    }
    .stApp {
        background: transparent !important;
    }
    section[data-testid="stMain"],
    .stMainBlockContainer,
    .block-container {
        background: transparent !important;
    }

    /* Frosted dark-glass inputs */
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

    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div {
        background-color: rgba(15, 23, 42, 0.85) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.12) !important;
    }
    header[data-testid="stHeader"] {
        background-color: rgba(15, 23, 42, 0.55) !important;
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

    /* FIX: activity cards are white, so their text must be dark.
       This must come AFTER the global light-text rules above. */
    .stApp .activity-card,
    .stApp .activity-card * {
        color: #0f172a !important;
        text-shadow: none !important;
        background-color: transparent !important;
    }
    .stApp .activity-card { background-color: #ffffff !important; }
    .stApp .activity-card .badge-morning { background-color: #fef3c7 !important; color: #92400e !important; }
    .stApp .activity-card .badge-afternoon { background-color: #e0f2fe !important; color: #075985 !important; }
    .stApp .activity-card .badge-evening { background-color: #f3e8ff !important; color: #6b21a8 !important; }
    .stApp .activity-card .badge-night { background-color: #e0e7ff !important; color: #3730a3 !important; }
    .stApp .activity-card .badge-cat { background-color: #f1f5f9 !important; color: #334155 !important; }
    .stApp .activity-card .note-box { background-color: #f8fafc !important; color: #475569 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Configuration & Clients ──────────────────────────────────────────────────


def get_secret(key: str, default: str = "") -> str:
    """Read a secret from st.secrets first, then fall back to environment vars."""
    try:
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    if not os.getenv(key):
        try:
            from dotenv import load_dotenv

            load_dotenv()
        except ImportError:
            pass
    return os.getenv(key, default).strip()


FALLBACK_IMAGES = {
    "desert": "https://images.unsplash.com/photo-1509316785289-025f5b846b35?auto=format&fit=crop&w=1200&q=80",
    "adventure": "https://images.unsplash.com/photo-1533130061792-64b345e4a833?auto=format&fit=crop&w=1200&q=80",
    "nature": "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1200&q=80",
    "attraction": "https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=1200&q=80",
    "culture": "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=1200&q=80",
    "entertainment": "https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=1200&q=80",
    "dining": "https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=1200&q=80",
    "accommodation": "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1200&q=80",
    "shopping": "https://images.unsplash.com/photo-1481437156560-3205f6a55735?auto=format&fit=crop&w=1200&q=80",
    "default": "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1200&q=80",
}

CATEGORY_QUERY_HINTS = {
    "desert": "sand dunes desert",
    "adventure": "outdoor adventure",
    "nature": "nature park lake mountain",
    "attraction": "landmark skyscraper architecture",
    "culture": "historic building architecture museum",
    "entertainment": "city night lights",
    "dining": "restaurant food plating",
    "accommodation": "hotel room interior",
    "shopping": "market shopping street",
}

STOP_WORDS = {
    "the", "and", "for", "with", "from", "into", "tour", "trip", "visit",
    "explore", "experience", "local", "guided", "travel", "scenery",
    "landscape", "attraction", "attractions", "famous", "vip", "access",
}


def clean_search_query(title: str, location: str = "", destination: str = "") -> str:
    """Build a focused landmark/subject query while keeping specific place names intact."""
    combined = f"{location} {title} {destination}"
    no_parens = re.sub(r"\([^)]*\)", " ", combined)
    cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", no_parens).lower()
    tokens: list[str] = []
    for word in cleaned.split():
        # FIX: only drop short filler words, not real place-name words, and
        # keep up to 8 tokens instead of 6 so specific names survive.
        if len(word) > 2 and word not in STOP_WORDS and word not in tokens:
            tokens.append(word)
    return " ".join(tokens[:8])


def _photo_text(item: dict) -> str:
    """All the searchable words Unsplash gives us for one photo."""
    parts = [
        item.get("alt_description") or "",
        item.get("description") or "",
        " ".join(t.get("title", "") for t in (item.get("tags") or []) if isinstance(t, dict)),
    ]
    return " ".join(parts).lower()


def _is_relevant(query: str, item: dict) -> bool:
    """Require at least one meaningful query word to actually appear on the photo.

    Unsplash ranks by relevance but still returns its closest match even when
    nothing truly fits, so without this check a multi-word query (place + city +
    category hint) can return a landscape photo of the wrong subject entirely.
    Short/common words are ignored so a match on "street" or "city" alone,
    for instance, doesn't count as relevant.
    """
    query_words = [w for w in query.split() if len(w) > 3]
    if not query_words:
        return True  # nothing specific enough to check against
    text = _photo_text(item)
    return any(w in text for w in query_words)


def _search_unsplash(query: str, unsplash_access_key: str) -> str | None:
    """Return a landscape photo URL from Unsplash, but only if it's actually relevant."""
    if not query or not unsplash_access_key:
        return None
    try:
        url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
            {
                "query": query,
                "orientation": "landscape",
                "per_page": 10,
                "client_id": unsplash_access_key,
            }
        )
        req = urllib.request.Request(url, headers={"User-Agent": "TripCraftAI/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        for item in data.get("results", []):
            if int(item.get("width") or 0) <= int(item.get("height") or 0):
                continue
            if not _is_relevant(query, item):
                continue
            urls = item.get("urls") or {}
            chosen = urls.get("regular") or urls.get("full")
            if chosen:
                return chosen
    except Exception:
        return None
    return None


def _search_wikimedia_landscape(query: str) -> str | None:
    """Fallback landscape image lookup via Wikipedia/Wikimedia thumbnail API."""
    if not query:
        return None
    headers = {"User-Agent": "TripCraftAI/1.0 (Streamlit Travel Planner)"}
    try:
        search_url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
            {
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrlimit": 3,
                "prop": "pageimages",
                "piprop": "thumbnail",
                "pithumbsize": 800,
                "format": "json",
            }
        )
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        pages = list((data.get("query") or {}).get("pages", {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        for page in pages:
            thumb_info = page.get("thumbnail") or {}
            thumb = thumb_info.get("source")
            w = int(thumb_info.get("width") or 0)
            h = int(thumb_info.get("height") or 0)
            if thumb and w >= h:
                return thumb
    except Exception:
        return None
    return None


@st.cache_data(ttl=86400, max_entries=400, show_spinner=False)
def _find_real_photo_url(
    place_name: str,
    destination: str,
    category: str,
    location_name: str,
) -> str | None:
    """Search Unsplash then Wikimedia; return None (uncached as a failure) if nothing is found.

    FIX: only a found photo is cached for 24h. A miss is cached separately with a
    short TTL (see get_accurate_photo_url) so a temporary rate limit or network
    hiccup doesn't lock in the generic fallback image for a full day.
    """
    cat_key = (category or "default").strip().lower()
    unsplash_key = get_secret("UNSPLASH_ACCESS_KEY")

    place_only_query = clean_search_query(title=location_name or place_name)
    place_city_query = clean_search_query(
        title=location_name or place_name, destination=destination
    )
    activity_query = clean_search_query(
        title=place_name, location=location_name, destination=destination
    )
    hint = CATEGORY_QUERY_HINTS.get(cat_key, "landmark architecture")
    category_city_query = clean_search_query(title=f"{hint} {destination}")

    candidate_queries: list[str] = []
    for q in [place_city_query, activity_query, place_only_query, category_city_query]:
        if q and q not in candidate_queries:
            candidate_queries.append(q)

    for q in candidate_queries:
        unsplash_url = _search_unsplash(q, unsplash_key)
        if unsplash_url:
            return unsplash_url

    for q in candidate_queries[:3]:
        wiki_url = _search_wikimedia_landscape(q)
        if wiki_url:
            return wiki_url

    return None


@st.cache_data(ttl=900, max_entries=400, show_spinner=False)
def _find_real_photo_url_recent_miss(
    place_name: str, destination: str, category: str, location_name: str
) -> str | None:
    """Same lookup, cached for only 15 minutes, used to retry misses sooner."""
    return _find_real_photo_url(place_name, destination, category, location_name)


def get_accurate_photo_url(
    place_name: str,
    destination: str = "",
    category: str = "default",
    location_name: str = "",
) -> str:
    """Fetch a subject-matched landscape photo using Unsplash first, then Wikimedia,
    falling back to a generic category stock photo only when both come up empty."""
    cat_key = (category or "default").strip().lower()
    fallback = FALLBACK_IMAGES.get(cat_key, FALLBACK_IMAGES["default"])

    url = _find_real_photo_url(place_name, destination, category, location_name)
    if not url:
        # Retried on its own short TTL rather than the 24h one, so a fixed
        # API key or a lifted rate limit takes effect within minutes.
        url = _find_real_photo_url_recent_miss(place_name, destination, category, location_name)

    return url or fallback


@st.cache_data(ttl=3600)
def _cached_config_value(key: str, default: str = "") -> str:
    return get_secret(key, default=default)


def get_config(key: str, default: str = "") -> str:
    if key == "GEMINI_API_KEY":
        return get_secret(key, default=default)
    return _cached_config_value(key, default=default)


def get_supabase() -> Client:
    """Return a per-browser-session Supabase client.

    FIX: the old version used @st.cache_resource, which shares ONE client across
    every visitor. Setting the auth token on it could leak one user's session
    to another. Each Streamlit session now gets its own client.
    """
    url = get_config("SUPABASE_URL")
    key = get_config("SUPABASE_KEY")
    if not url or not key:
        st.error(
            "Missing `SUPABASE_URL` or `SUPABASE_KEY`. "
            "Add them in Streamlit Cloud Secrets or `.streamlit/secrets.toml`."
        )
        st.stop()

    if "sb_client" not in st.session_state:
        st.session_state["sb_client"] = create_client(url, key)
    client: Client = st.session_state["sb_client"]

    session = st.session_state.get("session")
    if session and getattr(session, "access_token", None):
        client.postgrest.auth(session.access_token)
    return client


@st.cache_resource
def get_gemini_model(api_key: str, model_name: str = "gemini-3.5-flash-lite"):
    """Lazy-load and cache the Gemini model instance once."""
    import google.generativeai as genai

    genai.configure(api_key=api_key)
    return genai.GenerativeModel(
        model_name,
        generation_config={
            "response_mime_type": "application/json",
            # FIX: with no limit set, the SDK falls back to a default that can
            # cut the response short on longer trips, silently dropping the
            # later days/activities. Raised so a full multi-day plan fits.
            "max_output_tokens": 8192,
        },
    )


def _format_quota_error(exc: Exception) -> str | None:
    msg = str(exc)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
        return (
            "Gemini API quota or rate limit reached for this project/model. "
            "Wait for the cooldown window to pass, check your Google AI Studio project quota, "
            "or switch to a key in a project with available quota."
        )
    return None


def generate_itinerary_with_gemini(trip_data: dict, feedback: str = "") -> dict:
    """Generate a concise, structured day-by-day itinerary using Google Gemini."""
    api_key = get_config("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Add it in Streamlit Cloud Secrets or .streamlit/secrets.toml."
        )

    model_name = get_config("GEMINI_MODEL", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    model = get_gemini_model(api_key, model_name)

    destination = trip_data.get("destination", "Unknown")
    country = trip_data.get("country") or ""
    num_days = trip_data.get("num_days") or 3
    start_date = trip_data.get("start_date") or ""
    end_date = trip_data.get("end_date") or ""
    budget_level = trip_data.get("budget_level") or "mid-range"
    travel_style = trip_data.get("travel_style") or "cultural"
    num_travelers = trip_data.get("num_travelers") or 1
    special_requests = trip_data.get("special_requests") or ""

    prompt = f"""Create a concise {num_days}-day travel itinerary for {destination}{f', {country}' if country else ''}.

Trip details:
- Dates: {start_date} to {end_date}
- Budget: {budget_level} | Style: {travel_style} | Travelers: {num_travelers}
{f'- Special requests: {special_requests}' if special_requests else ''}
{f'- Feedback: {feedback}' if feedback else ''}

Return compact JSON matching this schema:
{{
  "days": [
    {{
      "day_number": 1,
      "date": "{start_date}",
      "title": "Short day title",
      "summary": "1 sentence overview.",
      "activities": [
        {{
          "time_slot": "morning",
          "start_time": "09:00",
          "end_time": "11:00",
          "title": "Activity name",
          "description": "1 concise sentence.",
          "category": "attraction",
          "location_name": "Place name",
          "location_address": "Neighborhood or area",
          "estimated_cost": 25.0,
          "currency": "USD",
          "notes": "Brief tip"
        }}
      ]
    }}
  ]
}}

Rules:
- time_slot: one of "morning", "afternoon", "evening", "night"
- category: one of "attraction", "dining", "accommodation", "transportation", "shopping", "entertainment", "nature", "culture"
- Give each day 5-7 activities that together cover morning, afternoon, evening and, where it fits the destination and travel style, night — not just 3-4. Vary what's included (sights, food, culture, downtime) rather than repeating the same type of activity.
- Keep each description to one concise sentence so the response stays compact despite the extra activities."""

    response = model.generate_content(prompt)
    cleaned = (response.text or "").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            return json.loads(match.group())
        raise RuntimeError("Could not parse Gemini response as JSON.")


# ── Database Helpers (Batched & Cached) ──────────────────────────────────────

# Must match the CHECK constraint on public.activities.category in Supabase.
ALLOWED_CATEGORIES = {
    "attraction", "dining", "accommodation", "transportation",
    "shopping", "entertainment", "nature", "culture",
}
# Common synonyms the AI might use -> valid DB value.
CATEGORY_MAP = {
    "tourist place": "attraction",
    "tourist places": "attraction",
    "sightseeing": "attraction",
    "activity": "attraction",
    "food": "dining",
    "restaurant": "dining",
    "cafe": "dining",
    "hotel": "accommodation",
    "stay": "accommodation",
    "lodging": "accommodation",
    "transport": "transportation",
    "travel": "transportation",
    "shop": "shopping",
    "market": "shopping",
    "museum": "culture",
    "history": "culture",
    "park": "nature",
    "outdoor": "nature",
    "nightlife": "entertainment",
}
VALID_SLOTS = {"morning", "afternoon", "evening", "night"}
TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")


def _clean_time(value) -> str | None:
    """Return 'HH:MM' if valid, else None (the DB column is TIME)."""
    value = str(value or "").strip()
    return value if TIME_RE.match(value) else None


def _clean_cost(value) -> float | None:
    """The DB column is DECIMAL; the AI sometimes returns '$25' or 'free'."""
    if value is None or value == "":
        return None
    try:
        return round(float(re.sub(r"[^0-9.]", "", str(value)) or "nan"), 2)
    except ValueError:
        return None


def save_generated_itinerary(
    supabase: Client, trip_id: str, ai_result: dict, start_date: str | None = None
) -> None:
    """Persist AI-generated days and activities using bulk inserts."""
    days_list = ai_result.get("days", [])
    if not days_list:
        raise RuntimeError("The AI returned an empty itinerary. Please try again.")

    # Only delete the old itinerary once we know we have a replacement.
    supabase.table("itinerary_days").delete().eq("trip_id", trip_id).execute()

    # Number days 1..N ourselves and compute dates from the trip's start date,
    # so a malformed AI date can never break the DATE column.
    base_date = None
    if start_date:
        try:
            base_date = date.fromisoformat(str(start_date)[:10])
        except ValueError:
            base_date = None
    for i, day in enumerate(days_list, start=1):
        day["day_number"] = i
        day["date"] = (base_date + timedelta(days=i - 1)).isoformat() if base_date else None

    days_payload = [
        {
            "trip_id": trip_id,
            "day_number": day["day_number"],
            "date": day["date"],
            "title": day.get("title"),
            "summary": day.get("summary"),
        }
        for day in days_list
    ]
    day_res = supabase.table("itinerary_days").insert(days_payload).execute()
    day_id_by_num = {row["day_number"]: row["id"] for row in day_res.data}

    activities_payload = []
    for day in days_list:
        day_id = day_id_by_num.get(day.get("day_number"))
        if not day_id:
            continue
        for idx, act in enumerate(day.get("activities", [])):
            raw_category = str(act.get("category", "")).strip().lower()
            clean_category = CATEGORY_MAP.get(raw_category, raw_category)
            if clean_category not in ALLOWED_CATEGORIES:
                clean_category = "attraction"

            slot = str(act.get("time_slot") or "").strip().lower()
            if slot not in VALID_SLOTS:
                slot = "morning"

            activities_payload.append(
                {
                    "day_id": day_id,
                    "time_slot": slot,
                    "start_time": _clean_time(act.get("start_time")),
                    "end_time": _clean_time(act.get("end_time")),
                    "title": act.get("title") or "Activity",
                    "description": act.get("description"),
                    "category": clean_category,
                    "location_name": act.get("location_name"),
                    "location_address": act.get("location_address"),
                    "estimated_cost": _clean_cost(act.get("estimated_cost")),
                    "currency": str(act.get("currency") or "USD")[:8],
                    "notes": act.get("notes"),
                    "sort_order": idx,
                }
            )

    if activities_payload:
        supabase.table("activities").insert(activities_payload).execute()

    supabase.table("trips").update({"status": "generated"}).eq("id", trip_id).execute()
    fetch_itinerary.clear()


@st.cache_data(ttl=300, max_entries=50, show_spinner=False)
def fetch_itinerary(trip_id: str, access_token: str) -> list[dict]:
    """Fetch all days and nested activities in a single Supabase join query.

    `access_token` is only part of the cache key so users never share cache entries.
    """
    supabase = get_supabase()
    days = (
        supabase.table("itinerary_days")
        .select("*, activities(*)")
        .eq("trip_id", trip_id)
        .order("day_number")
        .execute()
        .data
    )
    for day in days:
        day["activities"] = sorted(
            day.get("activities") or [], key=lambda a: a.get("sort_order", 0)
        )
    return days


# ── Auth: Email + Google OAuth (PKCE) ────────────────────────────────────────


@st.cache_resource
def _pkce_store() -> dict:
    """Server-side map of oauth-state-id -> PKCE code verifier.

    A Google login redirects the browser away and back, which creates a NEW
    Streamlit session, so the verifier can't live in st.session_state.
    """
    return {}


def _make_pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
    return verifier, challenge


def get_google_login_url() -> str:
    """Build (once per session) the Supabase Google OAuth URL using PKCE."""
    if "google_login_url" in st.session_state:
        return st.session_state["google_login_url"]

    app_url = get_config("APP_URL", DEFAULT_APP_URL).rstrip("/")
    supabase_url = get_config("SUPABASE_URL").rstrip("/")
    verifier, challenge = _make_pkce_pair()
    sid = secrets.token_urlsafe(16)

    store = _pkce_store()
    if len(store) > 500:  # keep the dict from growing forever
        store.clear()
    store[sid] = verifier

    url = f"{supabase_url}/auth/v1/authorize?" + urllib.parse.urlencode(
        {
            "provider": "google",
            "redirect_to": f"{app_url}?sid={sid}",
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        }
    )
    st.session_state["google_login_url"] = url
    return url


def handle_oauth_callback() -> None:
    """Finish Google login when Supabase redirects back with ?code=...&sid=..."""
    params = st.query_params
    code = params.get("code")
    sid = params.get("sid")
    if not code:
        return

    verifier = _pkce_store().pop(sid, None) if sid else None
    try:
        if not verifier:
            raise RuntimeError("Login link expired. Please click 'Continue with Google' again.")
        res = get_supabase().auth.exchange_code_for_session(
            {"auth_code": code, "code_verifier": verifier}
        )
        st.session_state["user"] = res.user
        st.session_state["session"] = res.session
        st.query_params.clear()
        st.rerun()
    except Exception as exc:
        st.query_params.clear()
        st.session_state.pop("google_login_url", None)
        st.error(f"Google sign-in failed: {exc}")


def render_auth_page() -> None:
    """Render Sign In and Sign Up tabs."""
    st.title("✈️ TripCraft AI")
    st.caption("Personalized AI-Powered Travel Itinerary Planner")

    col1, _ = st.columns([1.2, 1])
    with col1:
        tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button(
                    "Sign In", type="primary", use_container_width=True
                )

            if submitted:
                try:
                    supabase = get_supabase()
                    res = supabase.auth.sign_in_with_password(
                        {"email": email, "password": password}
                    )
                    st.session_state["user"] = res.user
                    st.session_state["session"] = res.session
                    st.rerun()
                except Exception as e:
                    st.error(f"Login failed: {e}")

            try:
                st.link_button(
                    "Continue with Google",
                    get_google_login_url(),
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"Google button error: {e}")

        with tab_signup:
            with st.form("signup_form"):
                full_name = st.text_input("Full Name", placeholder="Jane Doe")
                email = st.text_input(
                    "Email", placeholder="you@example.com", key="signup_email"
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    help="Minimum 6 characters",
                    key="signup_password",
                )
                confirm = st.text_input("Confirm Password", type="password")
                submitted = st.form_submit_button(
                    "Create Account", type="primary", use_container_width=True
                )

            if submitted:
                if len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                else:
                    try:
                        supabase = get_supabase()
                        res = supabase.auth.sign_up(
                            {
                                "email": email,
                                "password": password,
                                "options": {"data": {"full_name": full_name}},
                            }
                        )
                        if res.session:
                            st.session_state["user"] = res.user
                            st.session_state["session"] = res.session
                            st.rerun()
                        else:
                            st.info(
                                "Account created! Check your email to confirm, then sign in."
                            )
                    except Exception as exc:
                        st.error(f"Sign up failed: {exc}")


# ── App Pages ────────────────────────────────────────────────────────────────


def render_dashboard(supabase: Client, user_id: str) -> None:
    """Render the user's trip dashboard."""
    st.title("🗺️ My Travel Dashboard")

    trips = (
        supabase.table("trips")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
        .execute()
        .data
    )

    today_str = date.today().isoformat()
    upcoming = sum(1 for t in trips if t.get("start_date") and t["start_date"] >= today_str)
    countries = len({t["country"].strip() for t in trips if t.get("country")})
    total_days = sum(int(t.get("num_days") or 0) for t in trips)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Trips", len(trips))
    c2.metric("Upcoming", upcoming)
    c3.metric("Countries", countries)
    c4.metric("Days Planned", total_days)

    st.divider()

    if not trips:
        st.info("No trips yet! Use **Plan New Trip** in the sidebar to create your first adventure.")
        return

    status_filter = st.selectbox("Filter by status", ["all", "draft", "generated", "saved", "archived"])
    filtered = (
        trips if status_filter == "all" else [t for t in trips if t.get("status") == status_filter]
    )

    for trip in filtered:
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.subheader(
                    f"📍 {trip['destination']}"
                    + (f", {trip['country']}" if trip.get("country") else "")
                )
                st.caption(
                    f"📅 {trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} "
                    f"• {trip.get('num_days') or '?'} days • "
                    f"💰 {trip.get('budget_level', 'mid-range')} • "
                    f"🧭 {trip.get('travel_style', 'cultural')} • "
                    f"Status: **{(trip.get('status') or 'draft').upper()}**"
                )
            with right:
                if st.button("Open Trip", key=f"open_{trip['id']}", use_container_width=True):
                    st.session_state["selected_trip_id"] = trip["id"]
                    st.session_state["page"] = "Trip Detail"
                    st.rerun()


def render_trip_builder(supabase: Client, user_id: str) -> None:
    """Render the smart trip builder form."""
    st.title("✨ Plan a New Trip")

    with st.form("trip_builder_form"):
        col1, col2 = st.columns(2)
        destination = col1.text_input(
            "Destination City / Region *", placeholder="e.g., Tokyo, Paris, Bali"
        )
        country = col2.text_input("Country", placeholder="e.g., Japan, France, Indonesia")

        d1, d2 = st.columns(2)
        start_date = d1.date_input("Start Date", value=date.today() + timedelta(days=14))
        end_date = d2.date_input("End Date", value=date.today() + timedelta(days=18))

        p1, p2, p3 = st.columns(3)
        budget_level = p1.selectbox("Budget Level", ["budget", "mid-range", "luxury"], index=1)
        travel_style = p2.selectbox(
            "Travel Style",
            ["adventure", "relaxation", "cultural", "foodie", "family", "solo", "romantic"],
            index=2,
        )
        num_travelers = p3.number_input("Travelers", min_value=1, max_value=20, value=2)

        special_requests = st.text_area(
            "Special Requests (optional)",
            placeholder="e.g., Vegetarian dining, kid-friendly activities, day trip to Kyoto...",
        )

        submitted = st.form_submit_button("Create Trip", type="primary", use_container_width=True)

    if submitted:
        if not destination.strip():
            st.error("Destination is required.")
            return
        if end_date < start_date:
            st.error("End date must be on or after start date.")
            return

        num_days = (end_date - start_date).days + 1
        payload = {
            "user_id": user_id,
            "destination": destination.strip(),
            "country": country.strip() or None,
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "num_days": num_days,
            "budget_level": budget_level,
            "travel_style": travel_style,
            "num_travelers": int(num_travelers),
            "special_requests": special_requests.strip() or None,
            "status": "draft",
        }
        res = supabase.table("trips").insert(payload).execute()
        st.session_state["selected_trip_id"] = res.data[0]["id"]
        st.session_state["page"] = "Trip Detail"
        st.success("Trip created!")
        st.rerun()


def _esc(value) -> str:
    """HTML-escape any value (AI output must never be injected raw)."""
    return html.escape(str(value)) if value is not None else ""


def render_activity_card(act: dict, trip: dict) -> None:
    slot = str(act.get("time_slot") or "morning").lower()
    if slot not in VALID_SLOTS:
        slot = "morning"
    cat = str(act.get("category") or "attraction").lower()
    time_range = " – ".join(t for t in [act.get("start_time"), act.get("end_time")] if t)
    cost = (
        f"💵 {_esc(act['estimated_cost'])} {_esc(act.get('currency', 'USD'))}"
        if act.get("estimated_cost") is not None
        else ""
    )
    loc = act.get("location_name") or ""
    if act.get("location_address"):
        loc = f"{loc} ({act['location_address']})" if loc else act["location_address"]

    photo_url = None
    # FIX: every category now gets a photo attempt instead of only half of them;
    # CATEGORY_QUERY_HINTS/FALLBACK_IMAGES already cover categories outside this
    # set via their "default" entry, so dining/shopping/etc. still get something.
    if cat != "transportation":
        photo_url = get_accurate_photo_url(
            place_name=act.get("title") or act.get("location_name") or "",
            destination=trip.get("destination") or "",
            category=cat,
            location_name=act.get("location_name") or "",
        )

    photo_html = (
        f'<img src="{_esc(photo_url)}" alt="{_esc(act.get("title") or "Place")}" '
        f'style="width:100%;height:220px;object-fit:cover;background:#f8fafc;'
        f'border-radius:8px;margin-bottom:0.65rem;" />'
        if photo_url
        else ""
    )
    notes_html = (
        f'<div class="note-box" style="margin-top:0.5rem;padding:0.4rem 0.6rem;'
        f'background:#f8fafc;border-radius:6px;font-size:0.82rem;">💡 {_esc(act["notes"])}</div>'
        if act.get("notes")
        else ""
    )
    card_html = "".join(
        [
            '<div class="activity-card">',
            photo_html,
            "<div>",
            f'<span class="badge badge-{slot}">{slot.upper()}</span>',
            f'<span class="badge badge-cat">{_esc(cat.upper())}</span>',
            f'<span style="font-size:0.85rem;">{_esc(time_range)}</span>',
            "</div>",
            f'<h4 style="margin:0.5rem 0 0.25rem 0;">{_esc(act.get("title"))}</h4>',
            f'<p style="margin:0 0 0.5rem 0;font-size:0.92rem;">{_esc(act.get("description"))}</p>',
            '<div style="font-size:0.85rem;">',
            f"📍 {_esc(loc)} &nbsp;&nbsp;" if loc else "",
            cost,
            "</div>",
            notes_html,
            "</div>",
        ]
    )
    st.markdown(card_html, unsafe_allow_html=True)


def render_trip_detail(supabase: Client, user_id: str) -> None:
    """Render trip details, AI generation, regeneration, and day-by-day itinerary."""
    trip_id = st.session_state.get("selected_trip_id")
    if not trip_id:
        st.info("Select a trip from the Dashboard first.")
        return

    try:
        res = (
            supabase.table("trips")
            .select("*")
            .eq("id", trip_id)
            .eq("user_id", user_id)
            .single()
            .execute()
        )
        trip = res.data
    except Exception:
        st.warning("This trip could not be found (it may have been deleted).")
        st.session_state.pop("selected_trip_id", None)
        if st.button("← Back to Dashboard"):
            st.session_state["page"] = "Dashboard"
            st.rerun()
        return

    if st.button("← Back to Dashboard"):
        st.session_state["page"] = "Dashboard"
        st.rerun()

    st.title(
        f"📍 {trip['destination']}" + (f", {trip['country']}" if trip.get("country") else "")
    )
    st.caption(
        f"📅 {trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} "
        f"({trip.get('num_days') or '?'} days) • 💰 {trip.get('budget_level')} • "
        f"🧭 {trip.get('travel_style')} • 👥 {trip.get('num_travelers', 1)} traveler(s)"
    )

    if trip.get("special_requests"):
        st.info(f"**Special Requests:** {trip['special_requests']}")

    access_token = st.session_state["session"].access_token
    days = fetch_itinerary(trip_id, access_token)

    col_gen, col_del = st.columns([3, 1])
    with col_gen:
        if not days:
            if st.button("✨ Generate Itinerary with AI", type="primary", use_container_width=True):
                with st.spinner("Crafting your personalized itinerary..."):
                    try:
                        ai_result = generate_itinerary_with_gemini(trip)
                        save_generated_itinerary(supabase, trip_id, ai_result, trip.get("start_date"))
                        st.success("Itinerary generated!")
                        st.rerun()
                    except Exception as exc:
                        quota_msg = _format_quota_error(exc)
                        if quota_msg:
                            st.warning(quota_msg)
                        else:
                            st.error(f"Generation failed: {exc}")
        else:
            with st.expander("🔄 Regenerate Itinerary with Feedback"):
                feedback = st.text_area(
                    "What would you like to adjust?",
                    placeholder="e.g., More outdoor spots, fewer museums, cheaper dining...",
                )
                if st.button("Regenerate Now", type="primary"):
                    with st.spinner("Regenerating itinerary with your feedback..."):
                        try:
                            ai_result = generate_itinerary_with_gemini(trip, feedback=feedback)
                            save_generated_itinerary(supabase, trip_id, ai_result, trip.get("start_date"))
                            st.success("Itinerary updated!")
                            st.rerun()
                        except Exception as exc:
                            quota_msg = _format_quota_error(exc)
                            if quota_msg:
                                st.warning(quota_msg)
                            else:
                                st.error(f"Regeneration failed: {exc}")

    with col_del:
        if st.button("🗑️ Delete Trip", use_container_width=True):
            supabase.table("trips").delete().eq("id", trip_id).eq("user_id", user_id).execute()
            fetch_itinerary.clear()
            st.session_state.pop("selected_trip_id", None)
            st.session_state["page"] = "Dashboard"
            st.rerun()

    if days:
        st.divider()
        st.subheader("🗓️ Day-by-Day Itinerary")
        tabs = st.tabs([f"Day {d['day_number']}" for d in days])

        for tab, day in zip(tabs, days):
            with tab:
                st.markdown(f"### {day.get('title') or 'Day ' + str(day['day_number'])}")
                if day.get("summary"):
                    st.write(f"*{day['summary']}*")
                for act in day.get("activities", []):
                    render_activity_card(act, trip)


# ── Main Entry Point (was missing from the original) ─────────────────────────


def sign_out() -> None:
    try:
        get_supabase().auth.sign_out()
    except Exception:
        pass
    for key in ("user", "session", "sb_client", "selected_trip_id", "google_login_url"):
        st.session_state.pop(key, None)
    st.session_state["page"] = "Dashboard"
    st.cache_data.clear()
    st.rerun()


def main() -> None:
    # Finish a Google login if we were redirected back with ?code=...
    handle_oauth_callback()

    user = st.session_state.get("user")
    if not user or not st.session_state.get("session"):
        render_auth_page()
        return

    user_id = user.id
    supabase = get_supabase()
    st.session_state.setdefault("page", "Dashboard")

    with st.sidebar:
        st.markdown("## ✈️ TripCraft AI")
        st.caption(getattr(user, "email", "") or "")
        st.divider()
        if st.button("🗺️ Dashboard", use_container_width=True):
            st.session_state["page"] = "Dashboard"
            st.rerun()
        if st.button("✨ Plan New Trip", use_container_width=True):
            st.session_state["page"] = "Plan New Trip"
            st.rerun()
        st.divider()
        if st.button("Sign Out", use_container_width=True):
            sign_out()

    page = st.session_state["page"]
    try:
        if page == "Plan New Trip":
            render_trip_builder(supabase, user_id)
        elif page == "Trip Detail":
            render_trip_detail(supabase, user_id)
        else:
            render_dashboard(supabase, user_id)
    except Exception as exc:
        msg = str(exc)
        if "JWT" in msg or "expired" in msg.lower():
            st.warning("Your session expired. Please sign in again.")
            sign_out()
        else:
            st.error(f"Something went wrong: {exc}")


main()


