import shutil, sys
src = sys.argv[1] if len(sys.argv) > 1 else 'app.py'
s = open(src, encoding='utf-8').read()

def sub(old, new, count=1):
    global s
    assert s.count(old) >= 1, old[:60]
    s = s.replace(old, new, count)

# 1. Full-bleed hero
a = s.index('.cover-img {'); b = s.index('.badge {', a)
s = s[:a] + '''.stApp .hero {
    width: 100%;
    aspect-ratio: 16 / 5;
    min-height: 180px;
    overflow: hidden;
    border-radius: 14px;
    margin-bottom: 1rem;
}
.stApp .hero img {
    width: 100% !important;
    height: 100% !important;
    max-width: none !important;
    margin: 0 !important;
    object-fit: cover;
    object-position: center;
    display: block;
}
''' + s[b:]
sub('f\'<img class="cover-img" src="{html.escape(cover_url)}" alt="{html.escape(trip["destination"])}" />\',',
    'f\'<div class="hero"><img src="{html.escape(cover_url)}" alt="{html.escape(trip["destination"])}" /></div>\',')

# 4. Edges: one background layer, one sidebar layer
sub('html, body, [data-testid="stAppViewContainer"] {', 'html, body { background-color: #0f172a !important; }\n[data-testid="stAppViewContainer"] {')
sub('''section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div {''', 'section[data-testid="stSidebar"] {')
sub('.stApp { background: transparent !important; }', '''.stApp { background: transparent !important; }
.stMainBlockContainer, .block-container {
    max-width: 1100px !important;
    padding-left: clamp(1rem, 4vw, 3rem) !important;
    padding-right: clamp(1rem, 4vw, 3rem) !important;
}
[data-testid="stColumn"] { min-width: 0; }''')

# 2. SVG icons (CSS masks, inherit text color)
sub('st.markdown(\n    "\\n".join(line.strip() for line in _APP_CSS', '''_ICONS = {
    "pin": '<path d="M12 2a7 7 0 0 0-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 0 0-7-7zm0 9.5A2.5 2.5 0 1 1 12 6.5a2.5 2.5 0 0 1 0 5z"/>',
    "calendar": '<path d="M7 2h2v2h6V2h2v2h4v18H3V4h4zm-2 8v10h14V10z"/>',
    "wallet": '<path d="M3 5h16v3h2v12H3zm2 5v8h14v-8zm9 3h3v2h-3z"/>',
    "compass": '<path fill-rule="evenodd" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20zm4 6-2 6-6 2 2-6z"/>',
    "people": '<path d="M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zm-7 10c0-4 3-8 7-8s7 4 7 8zm14-10a3.5 3.5 0 1 0-1-6.9 6 6 0 0 1 0 6.6zm2 10h4c0-4-2.500-7-6-7.500 1.300 2 2 4.500 2 7.500z"/>',
    "tip": '<path d="M12 2a7 7 0 0 0-4 12.700V18h8v-3.300A7 7 0 0 0 12 2zM9 20h6v2H9z"/>',
}


def icon(name: str) -> str:
    return f'<span class="ic ic-{name}" aria-hidden="true"></span>'


def _icon_css() -> str:
    rules = [
        '.stApp [data-testid="stMarkdownContainer"] span.ic { display:inline-block; width:1em; height:1em; '
        'margin-right:0.3em; vertical-align:-0.125em; background-color:currentColor !important; }'
    ]
    for name, path in _ICONS.items():
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{path}</svg>'
        url = f'url("data:image/svg+xml,{urllib.parse.quote(svg)}") center / contain no-repeat'
        rules.append(f".ic-{name} {{ -webkit-mask: {url}; mask: {url}; }}")
    rules.append(".meta { display:flex; flex-wrap:wrap; gap:0.35rem 1.1rem; font-size:0.9rem; margin-bottom:0.75rem; }")
    return "<style>\\n" + "\\n".join(rules) + "\\n</style>"


def meta_row(*items: tuple[str, str]) -> None:
    body = "".join(f"<span>{icon(n)}{html.escape(str(t))}</span>" for n, t in items)
    st.markdown(f'<div class="meta">{body}</div>', unsafe_allow_html=True)


st.markdown(_icon_css(), unsafe_allow_html=True)
st.markdown(
    "\\n".join(line.strip() for line in _APP_CSS''')

# title + metadata line
a = s.index('    st.title(f"📍 {trip'); b = s.index('    if trip.get("special_requests"):', a)
s = s[:a] + '''    place = trip["destination"] + (f", {trip['country']}" if trip.get("country") else "")
    st.markdown(f"<h1>{icon('pin')}{html.escape(place)}</h1>", unsafe_allow_html=True)
    meta_row(
        ("calendar", f"{trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} ({trip.get('num_days') or '?'} days)"),
        ("wallet", trip.get("budget_level")),
        ("compass", trip.get("travel_style")),
        ("people", f"{trip.get('num_travelers', 1)} traveler(s)"),
    )

''' + s[b:]

# dashboard cards
a = s.index('                st.subheader(\n                    f"📍'); b = s.index('            with right:', a)
s = s[:a] + '''                place = trip["destination"] + (f", {trip['country']}" if trip.get("country") else "")
                st.markdown(f"<h3>{icon('pin')}{html.escape(place)}</h3>", unsafe_allow_html=True)
                meta_row(
                    ("calendar", f"{trip.get('start_date') or 'Flexible'} → {trip.get('end_date') or 'Flexible'} ({trip.get('num_days') or '?'} days)"),
                    ("wallet", trip.get("budget_level", "mid-range")),
                    ("compass", trip.get("travel_style", "cultural")),
                    ("tip", f"Status: {trip.get('status', 'draft')}"),
                )
''' + s[b:]

# activity cards
sub('html.escape(f"💵 {act[\'estimated_cost\']} {act.get(\'currency\', \'USD\')}")', 'icon("wallet") + html.escape(f"{act[\'estimated_cost\']} {act.get(\'currency\', \'USD\')}")')
sub('f"📍 {html.escape(loc)} &nbsp;&nbsp;"', 'f"{icon(\'pin\')}{html.escape(loc)} &nbsp;&nbsp;"')
sub("f'💡 {html.escape", "f'{icon(\"tip\")}{html.escape")

# 3. One toolbar row
sub('col_gen, col_del = st.columns([3, 1])', 'col_gen, col_del, _ = st.columns([2, 1, 2])')
sub('with st.expander("🔄 Regenerate Itinerary with Feedback"):', 'with st.popover("Regenerate with feedback", icon=":material/refresh:", use_container_width=True):')
sub('st.button("🗑️ Delete Trip", use_container_width=True)', 'st.button("Delete trip", icon=":material/delete:", use_container_width=True)')
compile(s, src, 'exec')  # stop before writing if the result is invalid
shutil.copy(src, src + '.bak')
open(src, 'w', encoding='utf-8').write(s)
print('Updated', src, '(backup: ' + src + '.bak)')
