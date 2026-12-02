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
    /* 1. Starry mountain background + dark slate fallback (works on PC & Mobile Light/Dark mode) */
    html, body, [data-testid="stAppViewContainer"], .stApp {
        background-color: #0f172a !important;
        background-image:
            linear-gradient(180deg, rgba(9, 13, 22, 0.45) 0%, rgba(15, 23, 42, 0.90) 100%),
            url("https://images.unsplash.com/photo-1464822759823-fed622ff2c3b?auto=format&fit=crop&w=1600&q=80") !important;
        background-size: cover !important;
        background-position: center !important;
        background-repeat: no-repeat !important;
        background-attachment: scroll !important;
        color: #f8fafc !important;
    }

    section[data-testid="stMain"],
    .stMainBlockContainer,
    .block-container {
        background: transparent !important;
        background-color: transparent !important;
    }

    /* 2. Global crisp white text across main view */
    .stApp, .stApp p, .stApp label, .stApp span, .stMarkdown, h1, h2, h3,
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] {
        color: #f8fafc !important;
    }

    /* 3. Frosted dark-glass cards for bordered trip containers (prevents white-on-white on mobile) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        background-color: rgba(15, 23, 42, 0.62) !important;
        backdrop-filter: blur(8px) !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
        border-radius: 14px !important;
    }

    /* 4. Light activity cards with dark text */
    .trip-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.25rem;
        margin-bottom: 1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    .activity-card {
        background: #ffffff !important;
        border: 1px solid #e2e8f0;
        border-left: 4px solid #16a34a;
        border-radius: 12px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.85rem;
    }
    .activity-card, .activity-card p, .activity-card span, .activity-card div, .activity-card h4 {
        color: #0f172a !important;
    }
    .badge {
        display: inline-block;
        padding: 0.2rem 0.6rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-right: 0.4rem;
    }
    .badge-morning { background: #fef3c7; color: #92400e !important; }
    .badge-afternoon { background: #e0f2fe; color: #075985 !important; }
    .badge-evening { background: #f3e8ff; color: #6b21a8 !important; }
    .badge-night { background: #e0e7ff; color: #3730a3 !important; }
    .badge-cat { background: #f1f5f9; color: #334155 !important; }

    /* 5. Emerald green buttons ("Open Trip", "Sign Out", "Create Trip", etc.) */
    .stApp div[data-testid="stButton"] > button,
    .stApp div[data-testid="stFormSubmitButton"] > button,
    .stApp a[data-testid="stBaseLinkButton-secondary"],
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button {
        background-color: #16a34a !important;
        color: #ffffff !important;
        border: 1px solid #15803d !important;
        border-radius: 8px !important;
    }

    .stApp div[data-testid="stButton"] > button p,
    .stApp div[data-testid="stButton"] > button span,
    .stApp div[data-testid="stFormSubmitButton"] > button p,
    .stApp div[data-testid="stFormSubmitButton"] > button span,
    .stApp a[data-testid="stBaseLinkButton-secondary"] p,
    .stApp a[data-testid="stBaseLinkButton-secondary"] span,
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button p,
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button span {
        background-color: transparent !important;
        color: #ffffff !important;
    }

    .stApp div[data-testid="stButton"] > button:hover,
    .stApp div[data-testid="stFormSubmitButton"] > button:hover,
    .stApp a[data-testid="stBaseLinkButton-secondary"]:hover,
    section[data-testid="stSidebar"] div[data-testid="stButton"] > button:hover {
        background-color: #15803d !important;
        color: #ffffff !important;
    }

    /* 6. Frosted dark-glass "Filter by status" dropdown & all form inputs */
    .stApp div[data-baseweb="select"] > div,
    .stApp div[data-baseweb="input"] > div,
    .stApp div[data-baseweb="base-input"],
    .stApp input,
    .stApp textarea {
        background-color: rgba(15, 23, 42, 0.75) !important;
        backdrop-filter: blur(8px) !important;
        color: #f8fafc !important;
        border: 1px solid rgba(255, 255, 255, 0.25) !important;
        border-radius: 8px !important;
    }

    .stApp input::placeholder,
    .stApp textarea::placeholder {
        color: #cbd5e1 !important;
        opacity: 1 !important;
    }

    .stApp div[data-baseweb="select"] span,
    .stApp div[data-baseweb="select"] div,
    .stApp div[data-baseweb="select"] svg {
        background-color: transparent !important;
        color: #f8fafc !important;
        fill: #f8fafc !important;
    }

    /* 7. Frosted dark dropdown popup menu ("all", "draft", "generated", "saved") */
    div[data-baseweb="popover"],
    div[data-baseweb="popover"] > div,
    div[data-baseweb="popover"] ul,
    ul[role="listbox"],
    li[role="option"] {
        background-color: rgba(15, 23, 42, 0.95) !important;
        color: #f8fafc !important;
        border-color: rgba(255, 255, 255, 0.15) !important;
    }

    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background-color: rgba(22, 163, 74, 0.40) !important;
        color: #ffffff !important;
    }

    /* 8. Dark-glass sidebar & top header (fixes white mobile header bar) */
    section[data-testid="stSidebar"],
    section[data-testid="stSidebar"] > div {
        background-color: rgba(15, 23, 42, 0.90) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.12) !important;
    }

    header[data-testid="stHeader"],
    [data-testid="stToolbar"] {
        background-color: rgba(15, 23, 42, 0.65) !important;
        color: #f8fafc !important;
    }

    header[data-testid="stHeader"] svg,
    header[data-testid="stHeader"] button {
        color: #f8fafc !important;
        fill: #f8fafc !important;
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


@st.cache_data(ttl=86400, max_entries=300)
def fetch_place_photo(place_name: str, destination: str = "") -> str | None:
    """Fetch a thumbnail photo URL for a landmark/place from Wikipedia/Wikimedia."""
    if not place_name:
        return None

    queries = [f"{place_name} {destination}".strip(), place_name.strip()]
    headers = {"User-Agent": "TripCraftAI/1.0 (Streamlit Travel Planner)"}

    for q in queries:
        try:
            search_url = (
                "https://en.wikipedia.org/w/api.php?"
                + urllib.parse.urlencode(
                    {
                        "action": "query",
                        "generator": "search",
                        "gsrsearch": q,
                        "gsrlimit": 1,
                        "prop": "pageimages",
                        "piprop": "thumbnail",
                        "pithumbsize": 600,
                        "format": "json",
                    }
                )
            )
            req = urllib.request.Request(search_url, headers=headers)
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                thumb = page.get("thumbnail", {}).get("source")
                if thumb:
                    return thumb
        except Exception:
            continue

    return None


@st.cache_data(ttl=3600)
def _cached_config_value(key: str, default: str = "") -> str:
    return get_secret(key, default=default, cache=False)


def get_config(key: str, default: str = "") -> str:
    # Read API keys fresh so secret updates apply immediately after reboot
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

    activities_payload = []
    for day in days_list:
        day_id = day_id_by_num.get(day.get("day_number"))
        if not day_id:
            continue
        for idx, act in enumerate(day.get("activities", [])):
            activities_payload.append(
                {
                    "day_id": day_id,
                    "time_slot": act.get("time_slot"),
                    "start_time": act.get("start_time") or None,
                    "end_time": act.get("end_time") or None,
                    "title": act.get("title") or "Activity",
                    "description": act.get("description"),
                    "category": act.get("category"),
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
