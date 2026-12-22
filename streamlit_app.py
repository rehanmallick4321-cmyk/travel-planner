"""TripCraft AI — Streamlit Edition.

A full-stack AI-powered Personalized Travel Itinerary Planner built with
Streamlit, Supabase (Auth + PostgreSQL with RLS), Google Gemini, PWA support,
Google OAuth (PKCE), and verified place photography.
"""

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import hashlib
import html
import json
import os
import re
import secrets
import urllib.parse
import urllib.request

from dotenv import load_dotenv
import google.generativeai as genai
import streamlit as st
import streamlit.components.v1 as components
from supabase import Client, create_client

load_dotenv()

st.set_page_config(
    page_title="TripCraft AI - Smart Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DEFAULT_APP_URL = "https://travel-planner-2ovr5tn5z5dycsmepncfjt.streamlit.app"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
FALLBACK_GEMINI_MODEL = "gemini-3.8-flash"

VALID_TIME_SLOTS = {"morning", "afternoon", "evening", "night"}
VALID_CATEGORIES = {
    "attraction",
    "dining",
    "accommodation",
    "transportation",
    "shopping",
    "entertainment",
    "nature",
    "culture",
}
CATEGORY_MAP = {
    "sightseeing": "attraction",
    "landmark": "attraction",
    "tour": "attraction",
    "museum": "culture",
    "history": "culture",
    "historic": "culture",
    "art": "culture",
    "food": "dining",
    "restaurant": "dining",
    "cafe": "dining",
    "bar": "dining",
    "hotel": "accommodation",
    "stay": "accommodation",
    "lodging": "accommodation",
    "transit": "transportation",
    "transport": "transportation",
    "flight": "transportation",
    "train": "transportation",
    "shop": "shopping",
    "market": "shopping",
    "nightlife": "entertainment",
    "show": "entertainment",
    "music": "entertainment",
    "park": "nature",
    "beach": "nature",
    "hike": "nature",
    "outdoor": "nature",
    "adventure": "nature",
}
SKIP_IMAGE_CATEGORIES = {"transportation"}
BAD_IMAGE_WORDS = (
    "logo",
    "icon",
    "flag",
    "coat_of_arms",
    "coat-of-arms",
    "map",
    "locator",
    "seal_of",
    "wordmark",
    "symbol",
    "diagram",
    "chart",
    "stub",
)
GENERIC_PLACE_WORDS = {
    "the",
    "and",
    "for",
    "with",
    "near",
    "from",
    "into",
    "your",
    "local",
    "hotel",
    "check",
    "check-in",
    "checkout",
    "check-out",
    "transfer",
    "airport",
    "taxi",
    "uber",
    "subway",
    "metro",
    "train",
    "bus",
    "walk",
    "stroll",
    "lunch",
    "dinner",
    "breakfast",
    "brunch",
    "coffee",
    "cafe",
    "restaurant",
    "street",
    "food",
    "market",
    "visit",
    "explore",
    "tour",
    "area",
    "district",
    "neighborhood",
    "city",
    "center",
    "centre",
}
TIME_PATTERN = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WORD_PATTERN = re.compile(r"[a-z0-9]{3,}")

# ── PWA Support (restored from commit 6b33bbe) ───────────────────────────────


def inject_pwa_support() -> None:
    """Inject manifest, icons, theme meta tags, and service worker registration."""
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            if (!doc.head.querySelector('link[rel="manifest"]')) {
                const manifest = doc.createElement('link');
                manifest.rel = 'manifest';
                manifest.href = 'app/static/manifest.json';
                doc.head.appendChild(manifest);
            }
            if (!doc.head.querySelector('link[rel="apple-touch-icon"]')) {
                const icon = doc.createElement('link');
                icon.rel = 'apple-touch-icon';
                icon.href = 'app/static/icon-192.png';
                doc.head.appendChild(icon);
            }
            const metas = [
                ['theme-color', '#0f172a'],
                ['apple-mobile-web-app-capable', 'yes'],
                ['apple-mobile-web-app-status-bar-style', 'black-translucent'],
                ['apple-mobile-web-app-title', 'TripCraft']
            ];
            metas.forEach(([name, content]) => {
                if (!doc.head.querySelector(`meta[name="${name}"]`)) {
                    const meta = doc.createElement('meta');
                    meta.name = name;
                    meta.content = content;
                    doc.head.appendChild(meta);
                }
            });
            if ('serviceWorker' in window.parent.navigator) {
                window.parent.navigator.serviceWorker.register('app/static/sw.js').catch(() => {});
            }
        })();
        </script>
        """,
        height=0,
    )


inject_pwa_support()

# ── Custom Styling (exact background image & dark-glass theme from 6b33bbe) ──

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
    .activity-img {
        width: 100%;
        height: 220px;
        object-fit: cover;
        background: #f8fafc;
        border-radius: 8px;
        margin-bottom: 0.65rem;
        display: block;
    }
    .cover-img {
        width: 100%;
        max-height: 260px;
        object-fit: cover;
        border-radius: 14px;
        border: 1px solid rgba(255, 255, 255, 0.25);
        margin-bottom: 1rem;
        display: block;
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

    /* Keep activity cards crisp white with dark text */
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


def get_config(key: str, default: str = "") -> str:
    """Read a config/secret value from st.secrets first, then environment vars."""
    try:
        if key in st.secrets:
            return str(st.secrets[key])
    except Exception:
        pass
    return os.getenv(key, default)


def get_supabase() -> Client:
    """Return a per-session Supabase client authenticated with the user's token."""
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


def handle_db_error(exc: Exception, action: str = "Database request") -> None:
    """Show a friendly error message and handle expired JWT sessions."""
    msg = str(exc)
    if "jwt expired" in msg.lower() or "pgrst301" in msg.lower():
        st.session_state.clear()
        st.warning("Your session expired. Please sign in again.")
        st.rerun()
    st.error(f"{action} failed: {msg}")


# ── Google OAuth (PKCE) Sign-In (restored from 6b33bbe) ──────────────────────


@st.cache_resource
def _pkce_store() -> dict[str, str]:
    """Server-side store mapping OAuth state id -> PKCE code verifier."""
    return {}


def _make_pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def get_google_login_url() -> str:
    """Build a Supabase Google OAuth PKCE authorization URL."""
    supabase_url = get_config("SUPABASE_URL").rstrip("/")
    app_url = get_config("APP_URL", DEFAULT_APP_URL).rstrip("/")
    if not supabase_url:
        return ""

    verifier, challenge = _make_pkce_pair()
    sid = secrets.token_urlsafe(16)
    _pkce_store()[sid] = verifier

    redirect_to = f"{app_url}?sid={urllib.parse.quote(sid)}"
    params = urllib.parse.urlencode(
        {
            "provider": "google",
            "redirect_to": redirect_to,
            "code_challenge": challenge,
            "code_challenge_method": "s256",
        }
    )
    return f"{supabase_url}/auth/v1/authorize?{params}"


def handle_oauth_callback() -> None:
    """Exchange ?code=...&sid=... query params for a Supabase session."""
    params = st.query_params
    code = params.get("code")
    sid = params.get("sid")
    if not code:
        return

    verifier = _pkce_store().pop(sid, None) if sid else None
    if not verifier:
        st.query_params.clear()
        return

    try:
        supabase = get_supabase()
        res = supabase.auth.exchange_code_for_session(
            {"auth_code": code, "code_verifier": verifier}
        )
        if res and res.user and res.session:
            st.session_state["user"] = res.user
            st.session_state["session"] = res.session
    except Exception as exc:
        st.error(f"Google sign-in failed: {exc}")
    finally:
        st.query_params.clear()
        st.rerun()


# ── Verified Place Images (Unsplash optional + Wikipedia/Wikimedia strict) ───


def _core_tokens(text: str) -> set[str]:
    return {t for t in WORD_PATTERN.findall((text or "").lower()) if t not in GENERIC_PLACE_WORDS}


def _is_usable_photo_url(url: str) -> bool:
    if not url:
        return False
    lower = url.lower()
    if lower.endswith(".svg") or ".svg/" in lower:
        return False
    return not any(bad in lower for bad in BAD_IMAGE_WORDS)


def _search_unsplash(place: str, context: str, strict: bool) -> str:
    """Search Unsplash only when UNSPLASH_ACCESS_KEY is configured and strictly relevant."""
    access_key = get_config("UNSPLASH_ACCESS_KEY")
    if not access_key:
        return ""

    place_tokens = _core_tokens(place)
    context_tokens = _core_tokens(context)
    query = f"{place} {context}".strip() if context else place
    params = urllib.parse.urlencode(
        {"query": query, "per_page": 5, "orientation": "landscape"}
    )
    req = urllib.request.Request(
        f"https://api.unsplash.com/search/photos?{params}",
        headers={
            "Authorization": f"Client-ID {access_key}",
            "Accept-Version": "v1",
            "User-Agent": "TripCraftAI/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return ""

    for item in data.get("results") or []:
        text = " ".join(
            [
                str(item.get("alt_description") or ""),
                str(item.get("description") or ""),
                " ".join(str(t.get("title") or "") for t in (item.get("tags") or [])),
            ]
        ).lower()
        tokens = set(WORD_PATTERN.findall(text))
        if place_tokens and not (place_tokens & tokens):
            continue
        if strict and context_tokens and not (context_tokens & tokens):
            continue
        img_url = (item.get("urls") or {}).get("regular", "")
        if _is_usable_photo_url(img_url):
            return img_url
    return ""


def _search_wikipedia_photo(place: str, context: str, strict: bool) -> str:
    """Search Wikipedia/Wikimedia for a verified, relevant landmark/destination photo."""
    place_tokens = _core_tokens(place)
    context_tokens = _core_tokens(context)
    if strict and not place_tokens:
        return ""

    query = f"{place} {context}".strip() if context else place
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": query,
            "gsrlimit": 4,
            "prop": "pageimages|extracts",
            "piprop": "thumbnail",
            "pithumbsize": 800,
            "exintro": 1,
            "explaintext": 1,
            "exsentences": 2,
            "format": "json",
        }
    )
    req = urllib.request.Request(
        f"https://en.wikipedia.org/w/api.php?{params}",
        headers={
            "User-Agent": "TripCraftAI/1.0 (https://github.com/rehanmallick4321-cmyk/travel-planner)"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return ""

    pages = list((data.get("query") or {}).get("pages", {}).values())
    pages.sort(key=lambda p: p.get("index", 999))

    for page in pages:
        thumb = (page.get("thumbnail") or {}).get("source", "")
        if not _is_usable_photo_url(thumb):
            continue

        page_title = (page.get("title") or "").lower()
        extract = (page.get("extract") or "").lower()
        title_tokens = set(WORD_PATTERN.findall(page_title))
        haystack_tokens = title_tokens | set(WORD_PATTERN.findall(extract))

        if place_tokens and not (place_tokens & title_tokens):
            continue
        if strict and context_tokens and not (context_tokens & haystack_tokens):
            continue
        return thumb
    return ""


@st.cache_data(ttl=86400, show_spinner=False)
def _find_verified_photo_cached(place: str, context: str, strict: bool) -> str:
    """Strictly match a real photo via Wikipedia first, then optional Unsplash.

    Returns "" if no verified match is found so the app never displays a wrong
    or misleading generic picture.
    """
    place = (place or "").strip()
    context = (context or "").strip()
    if not place:
        return ""

    # Wikipedia is highest accuracy for exact landmarks/places (no API key needed).
    url = _search_wikipedia_photo(place, context, strict=strict)
    if url:
        return url

    # Optional Unsplash fallback if UNSPLASH_ACCESS_KEY is set (still strictly filtered).
    return _search_unsplash(place, context, strict=strict)


def get_accurate_photo_url(place: str, context: str = "", strict: bool = True) -> str:
    return _find_verified_photo_cached(place, context, strict)


def prefetch_activity_images(days: list[dict], context: str) -> dict[str, str]:
    """Fetch verified photos for unique visual activities concurrently."""
    candidates: list[str] = []
    seen: set[str] = set()
    for day in days:
        for act in day.get("activities") or []:
            cat = str(act.get("category") or "").lower()
            loc = (act.get("location_name") or "").strip()
            if not loc or cat in SKIP_IMAGE_CATEGORIES or loc in seen:
                continue
            seen.add(loc)
            candidates.append(loc)

    if not candidates:
        return {}

    results: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = {
            loc: pool.submit(get_accurate_photo_url, loc, context, True)
            for loc in candidates
        }
        for loc, fut in futures.items():
            try:
                results[loc] = fut.result()
            except Exception:
                results[loc] = ""
    return results


# ── AI Generation & Normalization ────────────────────────────────────────────


@st.cache_resource
def _get_gemini_model(api_key: str, model_name: str):
    genai.configure(api_key=api_key)
    return genai.GenerativeModel(
        model_name,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": 0.7,
            "max_output_tokens": 8192,
        },
    )


def _format_quota_error(exc: Exception) -> str:
    msg = str(exc)
    if "429" in msg or "quota" in msg.lower() or "rate" in msg.lower():
        return (
            "Gemini API rate limit / quota reached. Please wait a minute and try again, "
            "or switch `GEMINI_MODEL` in Streamlit Secrets (e.g., to another supported Flash model)."
        )
    return msg


def _clean_time(value) -> str | None:
    if not value:
        return None
    s = str(value).strip()
    return s if TIME_PATTERN.match(s) else None


def _clean_date(value) -> str | None:
    if not value:
        return None
    s = str(value).strip()
    return s if DATE_PATTERN.match(s) else None


def _clean_cost(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return round(float(str(value).replace("$", "").replace(",", "").strip()), 2)
    except ValueError:
        return None


def _normalize_itinerary(ai_result: dict, start_date_str: str = "") -> list[dict]:
    """Validate and normalize AI output to satisfy Supabase schema constraints."""
    raw_days = ai_result.get("days")
    if not isinstance(raw_days, list) or not raw_days:
        raise RuntimeError("AI returned an empty itinerary. Please try again.")

    base_date = None
    if start_date_str and DATE_PATTERN.match(start_date_str):
        try:
            base_date = date.fromisoformat(start_date_str)
        except ValueError:
            base_date = None

    normalized_days = []
    for day_idx, day in enumerate(raw_days, start=1):
        if not isinstance(day, dict):
            continue
        try:
            day_number = int(day.get("day_number") or day_idx)
        except (TypeError, ValueError):
            day_number = day_idx

        day_date = _clean_date(day.get("date"))
        if not day_date and base_date:
            day_date = (base_date + timedelta(days=day_number - 1)).isoformat()

        activities = []
        for act_idx, act in enumerate(day.get("activities") or []):
            if not isinstance(act, dict):
                continue
            slot = str(act.get("time_slot") or "morning").strip().lower()
            if slot not in VALID_TIME_SLOTS:
                slot = "morning"

            raw_cat = str(act.get("category") or "attraction").strip().lower()
            cat = raw_cat if raw_cat in VALID_CATEGORIES else CATEGORY_MAP.get(raw_cat, "attraction")

            activities.append(
                {
                    "time_slot": slot,
                    "start_time": _clean_time(act.get("start_time")),
                    "end_time": _clean_time(act.get("end_time")),
                    "title": str(act.get("title") or "Activity").strip(),
                    "description": act.get("description"),
                    "category": cat,
                    "location_name": act.get("location_name"),
                    "location_address": act.get("location_address"),
                    "estimated_cost": _clean_cost(act.get("estimated_cost")),
                    "currency": str(act.get("currency") or "USD").strip()[:10],
                    "notes": act.get("notes"),
                    "sort_order": act_idx,
                }
            )

        normalized_days.append(
            {
                "day_number": day_number,
                "date": day_date,
                "title": day.get("title") or f"Day {day_number}",
                "summary": day.get("summary"),
                "activities": activities,
            }
        )

    if not normalized_days:
        raise RuntimeError("AI returned no valid itinerary days. Please try again.")
    return normalized_days


def generate_itinerary_with_gemini(trip_data: dict, feedback: str = "") -> dict:
    """Generate a structured day-by-day itinerary using Google Gemini."""
    api_key = get_config("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Missing GEMINI_API_KEY. Add it in Streamlit Cloud Secrets or .streamlit/secrets.toml."
        )

    primary_model = get_config("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    model_candidates = [primary_model]
    if FALLBACK_GEMINI_MODEL and FALLBACK_GEMINI_MODEL != primary_model:
        model_candidates.append(FALLBACK_GEMINI_MODEL)

    destination = trip_data.get("destination", "Unknown")
    country = trip_data.get("country") or ""
    num_days = int(trip_data.get("num_days") or 3)
    start_date = trip_data.get("start_date") or ""
    end_date = trip_data.get("end_date") or ""
    budget_level = trip_data.get("budget_level") or "mid-range"
    travel_style = trip_data.get("travel_style") or "cultural"
    num_travelers = trip_data.get("num_travelers") or 1
    special_requests = trip_data.get("special_requests") or ""

    prompt = f"""Create a well-paced {num_days}-day travel itinerary for {destination}{f', {country}' if country else ''}.

TRIP DETAILS:
- Duration: {num_days} days ({start_date} to {end_date})
- Budget: {budget_level}
- Style: {travel_style}
- Travelers: {num_travelers}
{f'- Special Requests: {special_requests}' if special_requests else ''}
{f'- Feedback to incorporate: {feedback}' if feedback else ''}

Return ONLY valid JSON matching this schema:
{{
  "days": [
    {{
      "day_number": 1,
      "date": "{start_date}",
      "title": "Short catchy day title",
      "summary": "1 sentence overview.",
      "activities": [
        {{
          "time_slot": "morning",
          "start_time": "09:00",
          "end_time": "11:00",
          "title": "Activity name",
          "description": "1 concise sentence.",
          "category": "attraction",
          "location_name": "Exact official landmark or venue name",
          "location_address": "Neighborhood",
          "estimated_cost": 25.0,
          "currency": "USD",
          "notes": "Short tip"
        }}
      ]
    }}
  ]
}}

Rules:
- time_slot: "morning", "afternoon", "evening", or "night"
- category: "attraction", "dining", "accommodation", "transportation", "shopping", "entertainment", "nature", or "culture"
- Include 5 to 6 activities per day (morning, midday, afternoon, evening, and optionally night)
- Always use real, exact, official place names in location_name so photos and maps match accurately
- Keep every description and note to 1 short sentence for fast generation
- Valid JSON only."""

    raw_text = ""
    last_exc = None
    for idx, candidate in enumerate(model_candidates):
        timeout_s = 45 if idx == 0 and len(model_candidates) > 1 else 90
        try:
            model = _get_gemini_model(api_key, candidate)
            response = model.generate_content(prompt, request_options={"timeout": timeout_s})
            raw_text = response.text
            break
        except Exception as exc:
            last_exc = exc
            err_msg = str(exc).lower()
            # Only fall back on missing/unavailable/overloaded model errors, never bad API key.
            retryable = any(
                token in err_msg for token in ("404", "not found", "503", "unavailable", "overloaded", "deadline", "timeout")
            )
            if idx < len(model_candidates) - 1 and retryable:
                continue
            raise RuntimeError(_format_quota_error(exc))

    if not raw_text:
        raise RuntimeError(_format_quota_error(last_exc or RuntimeError("Empty Gemini response")))

    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", cleaned)
    cleaned = re.sub(r"\n?```\s*$", "", cleaned).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            return json.loads(match.group())
        raise RuntimeError("Could not parse Gemini response as JSON.")


# ── Database Helpers ─────────────────────────────────────────────────────────


def save_generated_itinerary(
    supabase: Client, trip_id: str, ai_result: dict, start_date: str = ""
) -> None:
    """Validate and bulk-persist AI-generated days and activities to Supabase."""
    normalized_days = _normalize_itinerary(ai_result, start_date_str=start_date)

    # Delete existing days ONLY after validating the new payload.
    supabase.table("itinerary_days").delete().eq("trip_id", trip_id).execute()

    # Single bulk insert for ALL days (instead of 1 HTTP call per day).
    day_rows = [
        {
            "trip_id": trip_id,
            "day_number": day["day_number"],
            "date": day["date"],
            "title": day["title"],
            "summary": day["summary"],
        }
        for day in normalized_days
    ]
    day_res = supabase.table("itinerary_days").insert(day_rows).execute()
    day_id_by_idx = [row["id"] for row in day_res.data]

    # Single bulk insert for ALL activities across all days.
    all_act_rows = []
    for day, day_id in zip(normalized_days, day_id_by_idx):
        for act in day["activities"]:
            all_act_rows.append({**act, "day_id": day_id})
    if all_act_rows:
        supabase.table("activities").insert(all_act_rows).execute()

    supabase.table("trips").update({"status": "generated"}).eq("id", trip_id).execute()
    fetch_itinerary.clear()


@st.cache_data(ttl=300, show_spinner=False)
def fetch_itinerary(trip_id: str, access_token: str) -> list[dict]:
    """Fetch all days and ordered activities in one query using PostgREST join."""
    url = get_config("SUPABASE_URL")
    key = get_config("SUPABASE_KEY")
    client = create_client(url, key)
    if access_token:
        client.postgrest.auth(access_token)

    days = (
        client.table("itinerary_days")
        .select("*, activities(*)")
        .eq("trip_id", trip_id)
        .order("day_number")
        .execute()
        .data
    )
    for day in days:
        acts = day.get("activities") or []
        acts.sort(key=lambda a: a.get("sort_order", 0))
        day["activities"] = acts
    return days


# ── Auth Views ───────────────────────────────────────────────────────────────


def render_auth_page() -> None:
    """Render Sign In (with Google OAuth PKCE) and Create Account tabs."""
    st.title("✈️ TripCraft AI")
    st.caption("Personalized AI-Powered Travel Itinerary Planner")

    col1, _ = st.columns([1.2, 1])
    with col1:
        tab_login, tab_signup = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            google_url = get_google_login_url()
            if google_url:
                st.link_button(
                    "🔐 Continue with Google",
                    google_url,
                    use_container_width=True,
                )
                st.divider()

            with st.form("login_form"):
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

            if submitted:
                try:
                    supabase = get_supabase()
                    res = supabase.auth.sign_in_with_password(
                        {"email": email, "password": password}
                    )
                    st.session_state["user"] = res.user
                    st.session_state["session"] = res.session
                    st.success("Welcome back!")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Sign in failed: {exc}")

        with tab_signup:
            with st.form("signup_form"):
                full_name = st.text_input("Full Name", placeholder="Jane Doe")
                email = st.text_input("Email", placeholder="you@example.com")
                password = st.text_input("Password", type="password", help="Minimum 6 characters")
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
                            st.success("Account created!")
                            st.rerun()
                        else:
                            st.info(
                                "Account created! Check your email to confirm, then sign in."
                            )
                    except Exception as exc:
                        st.error(f"Sign up failed: {exc}")


# ── App Pages ────────────────────────────────────────────────────────────────


def render_activity_card(act: dict, img_url: str = "") -> None:
    """Render a white activity card with dark text and optional verified top photo."""
    raw_slot = str(act.get("time_slot") or "morning").lower()
    slot = raw_slot if raw_slot in VALID_TIME_SLOTS else "morning"
    cat = html.escape(str(act.get("category") or "attraction").upper())
    time_range = html.escape(
        " – ".join([t for t in [act.get("start_time"), act.get("end_time")] if t])
    )
    title = html.escape(str(act.get("title") or "Activity"))
    desc = html.escape(str(act.get("description") or ""))
    cost = (
        html.escape(f"💵 {act['estimated_cost']} {act.get('currency', 'USD')}")
        if act.get("estimated_cost") is not None
        else ""
    )
    raw_loc_name = (act.get("location_name") or "").strip()
    loc = raw_loc_name
    if act.get("location_address"):
        loc = f"{loc} ({act['location_address']})" if loc else act["location_address"]
    loc_html = f"📍 {html.escape(loc)} &nbsp;&nbsp;" if loc else ""
    img_html = (
        f'<img class="activity-img" src="{html.escape(img_url)}" alt="{title}" />'
        if img_url
        else ""
    )
    notes_html = (
        f'<div class="note-box" style="margin-top:0.5rem;padding:0.4rem 0.6rem;'
        f'border-radius:6px;font-size:0.82rem;">'
        f'💡 {html.escape(str(act["notes"]))}</div>'
        if act.get("notes")
        else ""
    )

    st.markdown(
        f"""
        <div class="activity-card">
            {img_html}
            <div>
                <span class="badge badge-{slot}">{slot.upper()}</span>
                <span class="badge badge-cat">{cat}</span>
                <span style="font-size:0.85rem;">{time_range}</span>
            </div>
            <h4 style="margin:0.5rem 0 0.25rem 0;">{title}</h4>
            <p style="margin:0 0 0.5rem 0;font-size:0.92rem;">{desc}</p>
            <div style="font-size:0.85rem;">{loc_html}{cost}</div>
            {notes_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_dashboard(supabase: Client, user_id: str) -> None:
    """Render the user's trip dashboard."""
    st.title("🗺️ My Travel Dashboard")

    try:
        trips = (
            supabase.table("trips")
            .select("*")
            .eq("user_id", user_id)
            .order("updated_at", desc=True)
            .execute()
            .data
        )
    except Exception as exc:
        handle_db_error(exc, "Loading trips")
        return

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

    status_filter = st.selectbox(
        "Filter by status", ["all", "draft", "generated", "saved", "archived"]
    )
    filtered = trips if status_filter == "all" else [t for t in trips if t.get("status") == status_filter]

    for trip in filtered:
        with st.container(border=True):
            left, right = st.columns([3, 1])
            with left:
                st.subheader(
                    f"📍 {trip['destination']}" + (f", {trip['country']}" if trip.get("country") else "")
                )
                st.caption(
                    f"📅 {trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} "
                    f"• {trip.get('num_days') or '?'} days • "
                    f"💰 {trip.get('budget_level', 'mid-range')} • "
                    f"🧭 {trip.get('travel_style', 'cultural')} • "
                    f"Status: **{trip.get('status', 'draft').upper()}**"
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
        destination = col1.text_input("Destination City / Region *", placeholder="e.g., Tokyo, Paris, Bali")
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
        if num_days > 14:
            st.warning("Trips longer than 14 days may take longer for AI to generate.")

        cover_url = get_accurate_photo_url(destination.strip(), country.strip(), strict=False) or None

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
            "cover_image_url": cover_url,
            "status": "draft",
        }
        try:
            res = supabase.table("trips").insert(payload).execute()
            st.session_state["selected_trip_id"] = res.data[0]["id"]
            st.session_state["page"] = "Trip Detail"
            st.success("Trip created!")
            st.rerun()
        except Exception as exc:
            handle_db_error(exc, "Creating trip")


def render_trip_detail(supabase: Client, user_id: str) -> None:
    """Render trip details, AI generation, regeneration, and day-by-day itinerary."""
    trip_id = st.session_state.get("selected_trip_id")
    if not trip_id:
        st.info("Select a trip from the Dashboard first.")
        return

    try:
        trip = (
            supabase.table("trips")
            .select("*")
            .eq("id", trip_id)
            .eq("user_id", user_id)
            .single()
            .execute()
            .data
        )
    except Exception as exc:
        handle_db_error(exc, "Loading trip")
        return

    if st.button("← Back to Dashboard"):
        st.session_state["page"] = "Dashboard"
        st.rerun()

    cover_url = trip.get("cover_image_url") or get_accurate_photo_url(
        trip.get("destination", ""), trip.get("country") or "", strict=False
    )
    if cover_url:
        st.markdown(
            f'<img class="cover-img" src="{html.escape(cover_url)}" alt="{html.escape(trip["destination"])}" />',
            unsafe_allow_html=True,
        )

    st.title(f"📍 {trip['destination']}" + (f", {trip['country']}" if trip.get("country") else ""))
    st.caption(
        f"📅 {trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} "
        f"({trip.get('num_days') or '?'} days) • 💰 {trip.get('budget_level')} • "
        f"🧭 {trip.get('travel_style')} • 👥 {trip.get('num_travelers', 1)} traveler(s)"
    )

    if trip.get("special_requests"):
        st.info(f"**Special Requests:** {trip['special_requests']}")

    session = st.session_state.get("session")
    access_token = getattr(session, "access_token", "") if session else ""
    try:
        days = fetch_itinerary(trip_id, access_token)
    except Exception as exc:
        handle_db_error(exc, "Loading itinerary")
        return

    col_gen, col_del = st.columns([3, 1])
    with col_gen:
        if not days:
            if st.button("✨ Generate Itinerary with AI", type="primary", use_container_width=True):
                with st.status("Crafting your personalized itinerary...", expanded=True) as status:
                    try:
                        st.write("Generating 5–6 activities per day with Gemini Flash...")
                        ai_result = generate_itinerary_with_gemini(trip)
                        st.write("Saving itinerary to Supabase...")
                        save_generated_itinerary(
                            supabase, trip_id, ai_result, start_date=trip.get("start_date") or ""
                        )
                        status.update(label="Itinerary generated!", state="complete")
                        st.rerun()
                    except Exception as exc:
                        status.update(label="Generation failed", state="error")
                        st.error(f"Generation failed: {exc}")
        else:
            with st.expander("🔄 Regenerate Itinerary with Feedback"):
                feedback = st.text_area(
                    "What would you like to adjust?",
                    placeholder="e.g., More outdoor spots, fewer museums, cheaper dining...",
                )
                if st.button("Regenerate Now", type="primary"):
                    with st.status("Regenerating itinerary with your feedback...", expanded=True) as status:
                        try:
                            st.write("Generating updated plan with Gemini Flash...")
                            ai_result = generate_itinerary_with_gemini(trip, feedback=feedback)
                            st.write("Saving updated itinerary...")
                            save_generated_itinerary(
                                supabase, trip_id, ai_result, start_date=trip.get("start_date") or ""
                            )
                            status.update(label="Itinerary updated!", state="complete")
                            st.rerun()
                        except Exception as exc:
                            status.update(label="Regeneration failed", state="error")
                            st.error(f"Regeneration failed: {exc}")

    with col_del:
        if st.button("🗑️ Delete Trip", use_container_width=True):
            try:
                supabase.table("trips").delete().eq("id", trip_id).eq("user_id", user_id).execute()
                fetch_itinerary.clear()
                st.session_state.pop("selected_trip_id", None)
                st.session_state["page"] = "Dashboard"
                st.success("Trip deleted.")
                st.rerun()
            except Exception as exc:
                handle_db_error(exc, "Deleting trip")

    if days:
        st.divider()
        hdr_col, toggle_col = st.columns([3, 1])
        hdr_col.subheader("🗓️ Day-by-Day Itinerary")
        show_photos = toggle_col.toggle("Show verified photos", value=True)

        image_context = " ".join(p for p in [trip.get("destination"), trip.get("country")] if p)
        image_map = prefetch_activity_images(days, image_context) if show_photos else {}

        tabs = st.tabs([f"Day {d['day_number']}" for d in days])

        for tab, day in zip(tabs, days):
            with tab:
                day_title = day.get("title") or f"Day {day['day_number']}"
                st.markdown(f"### {day_title}")
                if day.get("summary"):
                    st.write(f"*{day['summary']}*")

                for act in day.get("activities", []):
                    raw_loc_name = (act.get("location_name") or "").strip()
                    img_url = image_map.get(raw_loc_name, "") if show_photos else ""
                    render_activity_card(act, img_url=img_url)


def sign_out(supabase: Client) -> None:
    """Sign out cleanly and clear cached data."""
    try:
        supabase.auth.sign_out()
    except Exception:
        pass
    st.cache_data.clear()
    st.session_state.clear()
    st.rerun()


# ── Main Router ──────────────────────────────────────────────────────────────


def main() -> None:
    handle_oauth_callback()

    user = st.session_state.get("user")
    if not user:
        render_auth_page()
        return

    supabase = get_supabase()
    user_id = str(user.id)

    with st.sidebar:
        st.title("✈️ TripCraft AI")
        display_name = (user.user_metadata or {}).get("full_name") or user.email
        st.caption(f"Signed in as **{display_name}**")
        st.divider()

        if st.button("🗺️ Dashboard", use_container_width=True):
            st.session_state["page"] = "Dashboard"
            st.rerun()
        if st.button("✨ Plan New Trip", use_container_width=True):
            st.session_state["page"] = "Plan New Trip"
            st.rerun()
        if st.session_state.get("selected_trip_id"):
            if st.button("📄 Trip Detail", use_container_width=True):
                st.session_state["page"] = "Trip Detail"
                st.rerun()

        st.divider()
        if st.button("Sign Out", use_container_width=True):
            sign_out(supabase)

    page = st.session_state.get("page", "Dashboard")
    try:
        if page == "Dashboard":
            render_dashboard(supabase, user_id)
        elif page == "Plan New Trip":
            render_trip_builder(supabase, user_id)
        elif page == "Trip Detail":
            render_trip_detail(supabase, user_id)
    except Exception as exc:
        handle_db_error(exc, "Loading page")


if __name__ == "__main__":
    main()
