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
    "attraction": "https://images.unsplash.com/photo-1488646953014-85cb44e25828?auto=format&fit=crop&w=1200&q=80",
    "culture": "https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=1200&q=80",
    "entertainment": "https://images.unsplash.com/photo-1507676184212-d03ab07a01bf?auto=format&fit=crop&w=1200&q=80",
    "default": "https://images.unsplash.com/photo-1469474968028-56623f02e42e?auto=format&fit=crop&w=1200&q=80",
}

CATEGORY_QUERY_HINTS = {
    "desert": "sand dunes desert",
    "adventure": "outdoor adventure",
    "nature": "nature park lake mountain",
    "attraction": "landmark monument",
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
    return " ".join(tokens[:7])


def _search_pexels(query: str, pexels_api_key: str) -> str | None:
    """Return a landscape photo URL from Pexels if available."""
    if not query or not pexels_api_key:
        return None
    try:
        url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
            {"query": query, "orientation": "landscape", "per_page": 6}
        )
        req = urllib.request.Request(url, headers={"Authorization": pexels_api_key})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        for photo in data.get("photos", []):
            if int(photo.get("width") or 0) > int(photo.get("height") or 0):
                src = photo.get("src") or {}
                chosen = src.get("landscape") or src.get("large2x") or src.get("large")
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
        search_url = (
            "https://en.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode(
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
        )
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        pages = list((data.get("query") or {}).get("pages", {}).values())
        pages.sort(key=lambda p: p.get("index", 999))
        for page in pages:
            thumb = (page.get("thumbnail") or {}).get("source")
            w = int((page.get("thumbnail") or {}).get("width") or 0)
            h = int((page.get("thumbnail") or {}).get("height") or 0)
            if thumb and w >= h:
                return thumb
    except Exception:
        return None
    return None


@st.cache_data(ttl=86400, max_entries=300)
def get_accurate_photo_url(
    place_name: str,
    destination: str = "",
    category: str = "default",
    location_name: str = "",
) -> str:
    """Fetch a subject-matched landscape photo using specific place queries first."""
    cat_key = (category or "default").strip().lower()
    fallback = FALLBACK_IMAGES.get(cat_key, FALLBACK_IMAGES["default"])
    pexels_key = get_secret("PEXELS_API_KEY", default="", cache=False)

    place_only_query = clean_search_query(
        title=location_name or place_name,
        location="",
        destination="",
    )
    place_city_query = clean_search_query(
        title=location_name or place_name,
        location="",
        destination=destination,
    )
    activity_query = clean_search_query(
        title=place_name,
        location=location_name,
        destination=destination,
    )
    hint = CATEGORY_QUERY_HINTS.get(cat_key, "landmark architecture")
    category_city_query = clean_search_query(
        title=f"{hint} {destination}",
        location="",
        destination="",
    )

    candidate_queries = []
    for q in [place_city_query, activity_query, place_only_query, category_city_query]:
        if q and q not in candidate_queries:
            candidate_queries.append(q)

    for q in candidate_queries:
        pexels_url = _search_pexels(q, pexels_key)
        if pexels_url:
            return pexels_url

    for q in candidate_queries[:3]:
        wiki_url = _search_wikimedia_landscape(q)
        if wiki_url:
            return wiki_url

    return fallback


@st.cache_data(ttl=3600)
def _cached_config_value(key: str, default: str = "") -> str:
    return get_secret(key, default=default, cache=False)


def get_config(key: str, default: str = "") -> str:
    if key == "GEMINI_API_KEY":
        return get_secret(key, default=default, cache=False)
    return _cached_config_value(key, default=default)


@st.cache_resource
def _base_supabase_client(url: str, key: str) -> Client:
    """Cache base Supabase client initialization."""
    return create_client(url, key)


def get_supabase() -> Client:
    """Return a Supabase client authenticated with the user's current session."""
    url = get_config("SUPABASE_URL")
    key = get_config("SUPABASE_KEY")
    if not url or not key:
        st.error(
            "Missing `SUPABASE_URL` or `SUPABASE_KEY`. "
            "Add them in Streamlit Cloud Secrets or `.streamlit/secrets.toml`."
        )
        st.stop()

    client = _base_supabase_client(url, key)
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
        generation_config={"response_mime_type": "application/json"},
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
- Keep to 3-4 activities per day with short descriptions so generation stays fast."""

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


def save_generated_itinerary(supabase: Client, trip_id: str, ai_result: dict) -> None:
    """Persist AI-generated days and activities using bulk inserts."""
    supabase.table("itinerary_days").delete().eq("trip_id", trip_id).execute()

    days_list = ai_result.get("days", [])
    if not days_list:
        return

    days_payload = [
        {
            "trip_id": trip_id,
            "day_number": day.get("day_number"),
            "date": day.get("date") or None,
            "title": day.get("title"),
            "summary": day.get("summary"),
        }
        for day in days_list
    ]
    day_res = supabase.table("itinerary_days").insert(days_payload).execute()
    day_id_by_num = {row["day_number"]: row["id"] for row in day_res.data}
    ALLOWED_CATEGORIES = {"attraction", "dining", "accommodation"}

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
    }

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

            activities_payload.append(
                {
                    "day_id": day_id,
                    "time_slot": act.get("time_slot"),
                    "start_time": act.get("start_time") or None,
                    "end_time": act.get("end_time") or None,
                    "title": act.get("title") or "Activity",
                    "description": act.get("description"),
                    "category": clean_category,
                    "location_name": act.get("location_name"),
                    "location_address": act.get("location_address"),
                    "estimated_cost": act.get("estimated_cost"),
                    "currency": act.get("currency", "USD"),
                    "notes": act.get("notes"),
                    "sort_order": idx,
                }
            )

    if activities_payload:
        supabase.table("activities").insert(activities_payload).execute()

    supabase.table("trips").update({"status": "generated"}).eq("id", trip_id).execute()
    fetch_itinerary.clear()
    fetch_user_trips.clear()


@st.cache_data(ttl=120, max_entries=50)
def fetch_user_trips(user_id: str, access_token: str) -> list[dict]:
    """Fetch and cache all trips for a user."""
    supabase = get_supabase()
    return (
        supabase.table("trips")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
        .execute()
        .data
    )


@st.cache_data(ttl=300, max_entries=50)
def fetch_itinerary(trip_id: str, access_token: str) -> list[dict]:
    """Fetch all days and nested activities in a single Supabase join query."""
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


# ── Auth Views ───────────────────────────────────────────────────────────────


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
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

            if submitted:
                try:
                    supabase = get_supabase()
                    res = supabase.auth.sign_in_with_password({"email": email, "password": password})
                    st.session_state["user"] = res.user
                    st.session_state["session"] = res.session
                    st.success("Welcome back!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Login failed: {e}")
            try:
                oauth_res = get_supabase().auth.sign_in_with_oauth(
                    {
                        "provider": "google",
                        "options": {
                            "redirect_to": "https://travel-planner-2ovr5tn5z5dycsmepncfjt.streamlit.app"
                        },
                    }
                )
                if oauth_res and getattr(oauth_res, "url", None):
                    st.link_button("Continue with Google", oauth_res.url, use_container_width=True)
            except Exception as e:
                st.error(f"Google button error: {e}")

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

    status_filter = st.selectbox("Filter by status", ["all", "draft", "generated", "saved"])
    filtered = trips if status_filter == "all" else [t for t in trips if t.get("status") == status_filter]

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


def render_trip_detail(supabase: Client, user_id: str) -> None:
    """Render trip details, AI generation, regeneration, and day-by-day itinerary."""
    trip_id = st.session_state.get("selected_trip_id")
    if not trip_id:
        st.info("Select a trip from the Dashboard first.")
        return

    res = (
        supabase.table("trips")
        .select("*")
        .eq("id", trip_id)
        .eq("user_id", user_id)
        .single()
        .execute()
    )
    trip = res.data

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
                        save_generated_itinerary(supabase, trip_id, ai_result)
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
                            save_generated_itinerary(supabase, trip_id, ai_result)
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
            st.session_state.pop("selected_trip_id", None)
            st.session_state["page"] = "Dashboard"
            st.success("Trip deleted.")
            st.rerun()

    if days:
        st.divider()
        st.subheader("🗓️ Day-by-Day Itinerary")
        tabs = st.tabs([f"Day {d['day_number']}" for d in days])

        for tab, day in zip(tabs, days):
            with tab:
                day_title = day.get("title") or f"Day {day['day_number']}"
                st.markdown(f"### {day_title}")
                if day.get("summary"):
                    st.write(f"*{day['summary']}*")

                for act in day.get("activities", []):
                    slot = act.get("time_slot") or "morning"
                    cat = act.get("category") or "attraction"
                    time_range = " – ".join(
                        [t for t in [act.get("start_time"), act.get("end_time")] if t]
                    )
                    cost = (
                        f"💵 {act['estimated_cost']} {act.get('currency', 'USD')}"
                        if act.get("estimated_cost") is not None
                        else ""
                    )
                    loc = act.get("location_name") or ""
                    if act.get("location_address"):
                        loc = (
                            f"{loc} ({act['location_address']})"
                            if loc
                            else act["location_address"]
                        )
                    photo_url = None
                    if cat in {"attraction", "culture", "nature", "entertainment", "desert", "adventure"}:
                        photo_url = get_accurate_photo_url(
                            place_name=act.get("title") or act.get("location_name") or "",
                            destination=trip.get("destination") or "",
                            category=cat,
                            location_name=act.get("location_name") or "",
                        )

                    photo_html = (
                        f'<img src="{photo_url}" alt="{act.get("title", "Place")}" '
                        f'style="width:100%;height:220px;object-fit:cover;background:#f8fafc;border-radius:8px;margin-bottom:0.65rem;" />'
                        if photo_url
                        else ""
                    )
                    card_html = "".join(
                        [
                            '<div class="activity-card">',
                            photo_html,
                            "<div>",
                            f'<span class="badge badge-{slot}">{slot.upper()}</span>',
                            f'<span class="badge badge-cat">{cat.upper()}</span>',
                            f'<span style="color:#64748b;font-size:0.85rem;">{time_range}</span>',
                            "</div>",
                            f'<h4 style="margin:0.5rem 0 0.25rem 0;color:#0f172a;">{act.get("title")}</h4>',
                            f'<p style="margin:0 0 0.5rem 0;color:#475569;font-size:0.92rem;">{act.get("description") or ""}</p>',
                            '<div style="font-size:0.85rem;color:#334155;">',
                            f"📍 {loc} &nbsp;&nbsp;" if loc else "",
                            f"{cost}",
                            "</div>",
                            (
                                f'<div style="margin-top:0.5rem;padding:0.4rem 0.6rem;background:#f8fafc;border-radius:6px;font-size:0.82rem;color:#475569;">💡 {act["notes"]}</div>'
                                if act.get("notes")
                                else ""
                            ),
                            "</div>",
                        ]
                    )
                    st.markdown(card_html, unsafe_allow_html=True)


# ── Main Router ──────────────────────────────────────────────────────────────


def main() -> None:
    auth_code = st.query_params.get("code")
    if auth_code and not st.session_state.get("user"):
        try:
            session_res = get_supabase().auth.exchange_code_for_session({"auth_code": auth_code})
            if session_res and getattr(session_res, "user", None):
                st.session_state["user"] = session_res.user
                if getattr(session_res, "session", None):
                    st.session_state["session"] = session_res.session
                st.query_params.clear()
                st.rerun()
        except Exception as e:
            st.error(f"Google sign-in failed: {e}")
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

        current_page = st.session_state.get("page", "Dashboard")
        nav_options = ["Dashboard", "Plan New Trip"]
        if st.session_state.get("selected_trip_id"):
            nav_options.append("Trip Detail")

        choice = st.radio(
            "Navigation",
            nav_options,
            index=nav_options.index(current_page) if current_page in nav_options else 0,
        )
        if choice != current_page:
            st.session_state["page"] = choice
            st.rerun()

        st.divider()
        if st.button("Sign Out", use_container_width=True):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            st.session_state.clear()
            st.rerun()

    page = st.session_state.get("page", "Dashboard")
    if page == "Dashboard":
        render_dashboard(supabase, user_id)
    elif page == "Plan New Trip":
        render_trip_builder(supabase, user_id)
    elif page == "Trip Detail":
        render_trip_detail(supabase, user_id)


if __name__ == "__main__":
    main()
