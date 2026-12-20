import glob
import os
import base64
from decimal import Decimal, ROUND_HALF_UP
import html
import unicodedata

import streamlit as st
import pandas as pd

# ----------------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="MPAM FC | Player Cards",
    page_icon="⚽",
    layout="wide",
)

# ----------------------------------------------------------------------------
# Theme: orange & black
# ----------------------------------------------------------------------------
ORANGE = "#FF7A00"
ORANGE_DARK = "#CC6200"
BLACK = "#0d0d0d"
CARD = "#161616"
TEAM_NAME = "MPAM FC"

st.markdown(
    f"""
    <style>
    .stApp {{ background-color: {BLACK}; }}

    .center-header {{
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        margin-bottom: 0.6rem;
    }}
    .center-header img {{
        height: 90px;
        margin-bottom: 0.4rem;
    }}
    .team-sub {{
        color: #b5b5b5;
        margin: 0;
        font-size: 0.9rem;
        letter-spacing: 0.03em;
    }}
    .matchup {{
        color: {ORANGE};
        margin: 0.3rem 0 0.1rem 0;
        font-size: 1.15rem;
        font-weight: 800;
        letter-spacing: 0.02em;
    }}

    .section-title {{
        color: {ORANGE};
        font-size: 1.05rem;
        font-weight: 700;
        margin-top: 1.3rem;
        margin-bottom: 0.4rem;
        border-bottom: 2px solid {ORANGE_DARK};
        padding-bottom: 0.3rem;
    }}

    .stat-table {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 0.5rem;
    }}
    .stat-table td {{
        padding: 0.45rem 0.7rem;
        border-bottom: 1px solid #2a2a2a;
        color: #e5e5e5;
        font-size: 0.92rem;
    }}
    .stat-table td.label {{
        color: #a3a3a3;
    }}
    .stat-table td.value {{
        text-align: right;
        font-weight: 700;
        color: {ORANGE};
    }}
    .stat-table tr:last-child td {{
        border-bottom: none;
    }}

    .compare-table {{
        width: 100%;
        border-collapse: collapse;
        margin-bottom: 0.5rem;
    }}
    .compare-table th {{
        padding: 0.5rem 0.7rem;
        font-size: 0.75rem;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #a3a3a3;
        border-bottom: 2px solid {ORANGE_DARK};
        text-align: center;
        font-weight: 700;
    }}
    .att-sub {{ font-size: 0.72rem; color: #8a8a8a; white-space: nowrap; }}
    .compare-table th:first-child {{
        text-align: left;
    }}
    .compare-table td {{
        padding: 0.5rem 0.7rem;
        border-bottom: 1px solid #2a2a2a;
        font-size: 0.92rem;
        text-align: center;
    }}
    .compare-table td:first-child {{
        text-align: left;
        color: #a3a3a3;
    }}
    .compare-table tr:last-child td {{
        border-bottom: none;
    }}
    .data-table th, .data-table td {{
        white-space: nowrap;
    }}

    .headline-card {{
        background-color: {CARD};
        border: 1px solid #2a2a2a;
        border-left: 4px solid {ORANGE};
        border-radius: 8px;
        padding: 0.7rem 1rem;
        text-align: center;
    }}
    .headline-value {{
        font-size: 1.35rem;
        font-weight: 800;
        color: {ORANGE};
    }}
    .headline-label {{
        font-size: 0.72rem;
        color: #a3a3a3;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }}

    section[data-testid="stSidebar"] {{
        background-color: #111111 !important;
        border-right: 1px solid {ORANGE_DARK};
    }}
    .sidebar-logo {{
        display: flex;
        justify-content: center;
        margin-bottom: 0.6rem;
    }}
    .sidebar-logo img {{
        height: 60px;
    }}

    /* ------------------------------------------------------------------
       Force dark styling on Streamlit's own native widgets, regardless
       of whether the user's browser/system or the Settings menu has
       Light mode selected. Our CSS above only covers elements we built
       ourselves (tables, cards); without this, switching to Light makes
       dropdowns, inputs, and the sidebar chrome render with Streamlit's
       default light colors, clashing with everything else.
       ------------------------------------------------------------------ */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        background-color: {BLACK} !important;
    }}
    :where(.stApp, .stApp p, .stApp span, .stApp label, .stApp div) {{
        color: #e5e5e5;
    }}
    [data-baseweb="select"] > div {{
        background-color: {CARD} !important;
        color: #e5e5e5 !important;
        border-color: #2a2a2a !important;
    }}
    [data-baseweb="popover"], [data-baseweb="menu"] {{
        background-color: {CARD} !important;
    }}
    li[role="option"] {{
        background-color: {CARD} !important;
        color: #e5e5e5 !important;
    }}
    li[role="option"]:hover {{
        background-color: #2a2a2a !important;
    }}
    [data-baseweb="input"] input, [data-baseweb="base-input"] input {{
        background-color: {CARD} !important;
        color: #e5e5e5 !important;
    }}
    [data-testid="stRadio"] label, [data-baseweb="radio"] label {{
        color: #e5e5e5 !important;
    }}
    [data-testid="stDataFrame"] {{
        background-color: {CARD} !important;
    }}
    button {{
        background-color: {CARD} !important;
        color: #e5e5e5 !important;
        border-color: #2a2a2a !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def get_logo_base64():
    with open("mpam_logo.png", "rb") as f:
        return base64.b64encode(f.read()).decode()


LOGO_B64 = get_logo_base64()

def _normalize(text):
    """Lowercase and strip Greek accents, so 'Νίκη' == 'Νικη' and 'Εντός' == 'Εντος'."""
    text = unicodedata.normalize("NFD", str(text).strip().lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


# Keys are accent-free lowercase, matched through _normalize().
PLAYING_TYPE_LABELS = {
    "βασικος": "Starter",
    "αλλαγη": "Substitute",
}


def playing_type_label(raw):
    return PLAYING_TYPE_LABELS.get(_normalize(raw), str(raw))

POSITION_LABELS = {
    "GK": "Goalkeeper",
    "CB": "Center Back",
    "LB": "Left Back",
    "RB": "Right Back",
    "DM": "Defensive Midfielder",
    "CM": "Central Midfielder",
    "AM": "Attacking Midfielder",
    "LW": "Left Winger",
    "RW": "Right Winger",
    "W": "Winger",
    "CF": "Center Forward",
    "ST": "Striker",
}


def format_position(pos_raw):
    """Expand position abbreviations to full names; handles combos like 'CM/RB'."""
    parts = [p.strip() for p in str(pos_raw).split("/")]
    return " / ".join(POSITION_LABELS.get(p, p) for p in parts)


# Columns that describe a player-row (not a stat to add up across matches)
NON_STAT_COLS = [
    "NAME", "POSITION", "Playing Type", "Opponent", "Competition",
    "Outcome", "Round", "Game ID", "__match_id", "__matchup", "__date",
]

# Sheet1 columns that describe a match (not a team stat to add up across matches)
TEAM_NON_STAT_COLS = [
    "Opponent", "Competition", "Outcome", "Location", "Surface", "Round",
    "Game ID", "Date", "__match_id", "__matchup", "__date",
    # Pre-computed percentage columns — never summed; we recompute % from
    # summed won/total ourselves so it stays mathematically correct.
    "Offensive Duels %", "Defensive Duels %", "Aerial Duels %", "Long Balls %",
]

OUTCOME_LABELS = {
    "νικη": "Win",
    "ισοπαλια": "Draw",
    "ηττα": "Loss",
}


def outcome_label(raw):
    return OUTCOME_LABELS.get(_normalize(raw), str(raw))

# ----------------------------------------------------------------------------
# Discover every match workbook sitting next to this app, and load them all
# ----------------------------------------------------------------------------
def discover_match_files():
    files = [f for f in glob.glob("*.xlsx") if not os.path.basename(f).startswith("~$")]
    return sorted(files)


def _files_fingerprint():
    """Cache-busting key: changes whenever a file is added, removed, or edited."""
    return tuple((f, os.path.getmtime(f)) for f in discover_match_files())


# ---- Matches without video ----------------------------------------------
# Some matches have no footage, so only what is known without video is
# filled in (result, cards, lineup/minutes, GPS) and every event cell is left
# BLANK. Such a match is spotted automatically: all of Sheet1's event cells
# are blank and Sheet2's event columns are empty. It still counts for the
# result, record, goals, cards, minutes and GPS, but it is left out of every
# event stat (shots, passes, duels...) and of every event average, so its
# blanks never show up as zeros. Rule for data entry: leave unknown cells
# blank — a 0 counts as a real 0.
KNOWN_WITHOUT_VIDEO_TEAM = {"Goals Scored", "Goals Conceded", "Yellow Cards", "Red Cards"}
KNOWN_WITHOUT_VIDEO_PLAYER = {"MINUTES", "GOAL", "ASSISTS", "YELLOW CARDS", "RED CARDS", "GOALS CONCEDED"}


@st.cache_data
def load_all_matches(fingerprint):
    match_files = [f for f, _ in fingerprint]
    player_frames = []
    team_rows = []
    opponent_rows = []
    gps_frames = []
    gps_team_rows = []
    gps_unmatched = []
    match_meta = []
    skipped = []

    for f in match_files:
        try:
            # Open the workbook ONCE and parse each sheet from it (much faster
            # than re-opening the file for every sheet).
            with pd.ExcelFile(f) as xls:
                sheet1 = xls.parse("Sheet1")
                sheet2 = xls.parse("Sheet2")
                sheet3 = xls.parse("Sheet3") if "Sheet3" in xls.sheet_names else pd.DataFrame()
                sheet4 = xls.parse("Sheet4") if "Sheet4" in xls.sheet_names else pd.DataFrame()
        except Exception:
            skipped.append(f"{f} (could not be read)")
            continue

        # The first column header looks like "NAME" but is typed with Greek
        # lookalike letters in the source file, so rename it explicitly.
        sheet2 = sheet2.rename(columns={sheet2.columns[0]: "NAME"})
        sheet2 = sheet2[sheet2["NAME"].notna()].copy()
        # Stray spaces would split one player into two ("ΚΝΑJ " vs "ΚΝΑJ").
        sheet2["NAME"] = sheet2["NAME"].astype(str).str.split().str.join(" ")
        sheet2 = sheet2[sheet2["NAME"] != ""]
        if sheet2.empty:
            skipped.append(f"{f} (no players in Sheet2)")
            continue

        # Every page sorts and groups by date, so a match needs one. A typed
        # date like 07/11/2026 is read day-first (7 Nov), the Greek way.
        date_val = None
        if "Date" in sheet1.columns and sheet1["Date"].notna().any():
            date_val = pd.to_datetime(sheet1["Date"].dropna().iloc[0], dayfirst=True, errors="coerce")
        if date_val is None or pd.isna(date_val):
            skipped.append(f"{f} (no valid Date in Sheet1)")
            continue

        text_cols = ["NAME", "POSITION", "Playing Type", "Opponent", "Competition", "Outcome"]
        team_text_cols = ["Opponent", "Competition", "Outcome", "Location", "Surface"]

        # No-video match? (see KNOWN_WITHOUT_VIDEO_* above)
        _s1_events = [c for c in sheet1.columns
                      if c not in team_text_cols and c not in ("Date", "Round", "Game ID")
                      and c not in KNOWN_WITHOUT_VIDEO_TEAM]
        _s2_events = [c for c in sheet2.columns
                      if c not in text_cols and c not in ("Round", "Game ID")
                      and c not in KNOWN_WITHOUT_VIDEO_PLAYER]
        _s1_blank = bool(_s1_events) and sheet1[_s1_events].iloc[0].isna().all()
        _s2_empty = (sheet2[_s2_events].apply(pd.to_numeric, errors="coerce").fillna(0) == 0).all().all()
        no_events = bool(_s1_blank and _s2_empty)

        for col in sheet2.columns:
            if col not in text_cols:
                sheet2[col] = pd.to_numeric(sheet2[col], errors="coerce").fillna(0)

        # Internal match key = the file name, which is always unique. (Using the
        # sheet's Game ID would silently merge two matches if a file is copied
        # from a template and the Game ID isn't updated.)
        game_id = f
        opponent = str(sheet2["Opponent"].iloc[0]) if "Opponent" in sheet2.columns else "Unknown"
        competition = str(sheet2["Competition"].iloc[0]) if "Competition" in sheet2.columns else ""

        location_raw = ""
        if "Location" in sheet1.columns and sheet1["Location"].notna().any():
            location_raw = str(sheet1["Location"].dropna().iloc[0]).strip()
        is_home = _normalize(location_raw) == "εντος"

        matchup = f"{TEAM_NAME} vs {opponent}" if is_home else f"{opponent} vs {TEAM_NAME}"

        sheet2["__match_id"] = game_id
        sheet2["__matchup"] = matchup
        sheet2["__date"] = date_val

        player_frames.append(sheet2)
        match_meta.append({
            "match_id": game_id,
            "file": f,
            "matchup": matchup,
            "competition": competition,
            "opponent": opponent,
            "date": date_val,
            "no_events": no_events,
        })

        # Team-level row, straight from Sheet1 (one row per match)
        team_row = sheet1.iloc[0].copy()
        for col in sheet1.columns:
            if col not in team_text_cols and col != "Date":
                team_row[col] = pd.to_numeric(pd.Series([team_row[col]]), errors="coerce").fillna(0).iloc[0]
        team_row["__match_id"] = game_id
        team_row["__matchup"] = matchup
        team_row["__date"] = date_val
        team_rows.append(team_row)

        # Opponent shooting row, from Sheet3 (one row per match)
        # Sheet3 contains the only opponent-level information available.
        if not sheet3.empty:
            opponent_row = sheet3.iloc[0].copy()
            opponent_text_cols = ["Opponent", "Game ID"]
            for col in sheet3.columns:
                if col not in opponent_text_cols:
                    opponent_row[col] = pd.to_numeric(
                        pd.Series([opponent_row[col]]), errors="coerce"
                    ).fillna(0).iloc[0]
            opponent_row["__match_id"] = game_id
            opponent_row["__matchup"] = matchup
            opponent_row["__date"] = date_val
            opponent_rows.append(opponent_row)

        # GPS data, from Sheet4 (full-match totals only). Layout:
        #   Player | Distance | Max Speed | Dist. Speed 20 → 25 (km/h)
        # One "Team Average" row, then one row per player. Distances are in
        # meters. Matches without GPS (missing or empty Sheet4) are fine —
        # they just get no GPS rows and show "No GPS data available".
        if not sheet4.empty and sheet4.shape[1] >= 4:
            sheet4 = sheet4.iloc[:, :4].copy()
            sheet4.columns = ["Player", "Distance", "Max Speed", "Dist Speed 20-25"]
            sheet4 = sheet4[sheet4["Player"].notna()]
            sheet2_names = set(sheet2["NAME"].astype(str).str.strip())
            for _, r in sheet4.iterrows():
                name = " ".join(str(r["Player"]).split())
                if not name:
                    continue
                distance = pd.to_numeric(r["Distance"], errors="coerce")
                max_speed = pd.to_numeric(r["Max Speed"], errors="coerce")
                dist_speed = pd.to_numeric(r["Dist Speed 20-25"], errors="coerce")
                if name.lower() == "team average":
                    gps_team_rows.append({
                        "Team_Distance": distance,
                        "Team_MaxSpeed": max_speed,
                        "Team_DistSpeed": dist_speed,
                        "__match_id": game_id,
                        "__matchup": matchup,
                        "__date": date_val,
                    })
                    continue
                if name not in sheet2_names:
                    # Spelling differs from Sheet2 — GPS can't attach to a
                    # player card. Surfaced in the sidebar so it gets fixed.
                    gps_unmatched.append(f"{name} ({matchup})")
                gps_frames.append({
                    "NAME": name,
                    "Distance": distance,
                    "Max Speed": max_speed,
                    "Dist Speed 20-25": dist_speed,
                    "__match_id": game_id,
                    "__matchup": matchup,
                    "__date": date_val,
                })

    if not player_frames:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), [], skipped, []

    combined = pd.concat(player_frames, ignore_index=True)
    team_df = pd.DataFrame(team_rows).reset_index(drop=True)
    opponent_df = pd.DataFrame(opponent_rows).reset_index(drop=True)
    gps_df = pd.DataFrame(gps_frames) if gps_frames else pd.DataFrame(
        columns=["NAME", "Distance", "Max Speed", "Dist Speed 20-25", "__match_id", "__matchup", "__date"]
    )
    gps_team_df = pd.DataFrame(gps_team_rows) if gps_team_rows else pd.DataFrame(
        columns=["Team_Distance", "Team_MaxSpeed", "Team_DistSpeed", "__match_id", "__matchup", "__date"]
    )
    match_meta.sort(key=lambda m: m["date"] if m["date"] is not None else pd.Timestamp.min, reverse=True)
    return combined, team_df, opponent_df, gps_df, gps_team_df, match_meta, skipped, gps_unmatched


combined_df, team_df, opponent_df, gps_df, gps_team_df, matches, skipped_files, gps_unmatched = load_all_matches(_files_fingerprint())

# Matches with no video (no event data): see KNOWN_WITHOUT_VIDEO_* above.
NO_EVENT_IDS = {m["match_id"] for m in matches if m.get("no_events")}
MATCH_SHORT = {m["match_id"]: f'{m["opponent"]} ({m["date"].strftime("%d %b")})' for m in matches}
NO_VIDEO_NOTE = "📹 No video for this match, so there are no event stats (shots, passes, duels…). Result, cards, minutes and GPS are shown."
NO_VIDEO_NOTE_ALL = "📹 None of these matches has video, so there are no event stats (shots, passes, duels…). Result, cards, minutes and GPS are shown."


def no_video_caption(match_ids, labels):
    """'Event stats from 11 of 12 matches (no video: …)' — or None if all have video."""
    missing = [labels[i] for i in match_ids if i in NO_EVENT_IDS]
    if not missing:
        return None
    n = len(set(match_ids))
    return (f"📹 Event stats come from {n - len(missing)} of {n} matches "
            f"(no video: {', '.join(missing)}). Result, cards, minutes and GPS include every match.")


if combined_df.empty:
    st.error("No match files found. Add at least one .xlsx match export to this app's folder.")
    st.stop()


def match_label(m):
    date_str = m["date"].strftime("%d %b %Y") if m["date"] is not None else "date n/a"
    return f'{m["matchup"]} ({date_str})'


# ----------------------------------------------------------------------------
# Sidebar: logo (top-left), view toggle, match filter, player filter
# ----------------------------------------------------------------------------
st.sidebar.markdown(
    f'<div class="sidebar-logo"><img src="data:image/png;base64,{LOGO_B64}"></div>',
    unsafe_allow_html=True,
)

# ---- View toggle ----
st.sidebar.markdown("### 📊 View")
view_mode = st.sidebar.radio("View", ["Team Stats", "Player Stats", "Compare"], label_visibility="collapsed", key="view_mode")

# ---- Competition filter ----
# Narrows the WHOLE app to the chosen competition: the match list, the
# All Games totals, and the season averages used in the GPS +/-% comparisons.
COMPETITION_KEYWORDS = {"League": "πρωταθλημα", "Cup": "κυπελλο"}


st.sidebar.markdown("### 🏆 Competition")
competition_filter = st.sidebar.radio(
    "Competition", ["All Games", "League", "Cup"],
    horizontal=True, label_visibility="collapsed", key="competition_filter",
)

if competition_filter != "All Games":
    _keyword = COMPETITION_KEYWORDS[competition_filter]
    matches = [m for m in matches if _keyword in _normalize(m["competition"])]
    if not matches:
        st.info(f"No {competition_filter} matches yet.")
        st.stop()

# ---- Month filter ----
# Same idea as Competition, and the two combine (e.g. League + October 2026):
# everything — totals, averages, GPS and Compare baselines — uses only the
# matches left after both filters. Only months that have matches are listed.
def month_name(d):
    return d.strftime("%B %Y")

_month_keys = sorted({(m["date"].year, m["date"].month) for m in matches if m["date"] is not None}, reverse=True)
month_options = ["All Months"] + [month_name(pd.Timestamp(year=y, month=mo, day=1)) for y, mo in _month_keys]
st.sidebar.markdown("### 📅 Month")
if "month_filter" not in st.session_state or st.session_state["month_filter"] not in month_options:
    st.session_state["month_filter"] = "All Months"
month_filter = st.sidebar.selectbox("Month", month_options, label_visibility="collapsed", key="month_filter")

if month_filter != "All Months":
    matches = [m for m in matches if m["date"] is not None and month_name(m["date"]) == month_filter]

if competition_filter != "All Games" or month_filter != "All Months":
    _allowed_ids = {m["match_id"] for m in matches}
    combined_df = combined_df[combined_df["__match_id"].isin(_allowed_ids)]
    team_df = team_df[team_df["__match_id"].isin(_allowed_ids)]
    opponent_df = opponent_df[opponent_df["__match_id"].isin(_allowed_ids)] if not opponent_df.empty else opponent_df
    gps_df = gps_df[gps_df["__match_id"].isin(_allowed_ids)]
    gps_team_df = gps_team_df[gps_team_df["__match_id"].isin(_allowed_ids)]

# Shown in the All Games headers, e.g. "3 League Matches" / "· October 2026"
scope_word = f"{competition_filter} " if competition_filter != "All Games" else ""
month_suffix = f" · {month_filter}" if month_filter != "All Months" else ""

if view_mode != "Compare":
    # ---- Match filter (searchable) ----
    st.sidebar.markdown("### 🗓️ Select Match")
    all_match_labels = [match_label(m) for m in matches] + ["All Games"]
    match_search = st.sidebar.text_input("Search match", placeholder="Type to search matches...", label_visibility="collapsed")

    if match_search:
        filtered_match_labels = [l for l in all_match_labels if match_search.lower() in l.lower()]
        if not filtered_match_labels:
            filtered_match_labels = all_match_labels
    else:
        filtered_match_labels = all_match_labels

    # Make sure the stored selection is valid for the current option list BEFORE
    # creating the widget, then let the widget's own key own the state from here
    # on — this is what actually persists the user's click across reruns.
    if "selected_match_label" not in st.session_state or st.session_state["selected_match_label"] not in filtered_match_labels:
        st.session_state["selected_match_label"] = filtered_match_labels[0]

    selected_match_label = st.sidebar.selectbox("Match", filtered_match_labels, key="selected_match_label")

    if selected_match_label == "All Games":
        selected_match_id = "ALL"
        selected_match_meta = None
    else:
        selected_idx = all_match_labels.index(selected_match_label)
        selected_match_meta = matches[selected_idx]
        selected_match_id = selected_match_meta["match_id"]

else:
    selected_match_label = "All Games"
    selected_match_id = "ALL"
    selected_match_meta = None

# ---- Player filter (searchable) — Player Stats and Compare views ----
# Compare has a Player / Team switch on the page; its value is already in
# session_state when this runs, so the player picker can hide for Team.
compare_subject = st.session_state.get("compare_subject", "Player")
if view_mode == "Player Stats" or (view_mode == "Compare" and compare_subject == "Player"):
    st.sidebar.markdown("### 🔍 Select Player")
    if selected_match_id == "ALL":
        scoped_df = combined_df
    else:
        scoped_df = combined_df[combined_df["__match_id"] == selected_match_id]

    player_names = sorted(scoped_df["NAME"].unique().tolist())
    player_search = st.sidebar.text_input("Search player", placeholder="Type to search players...", label_visibility="collapsed")

    if player_search:
        filtered_player_names = [p for p in player_names if player_search.lower() in p.lower()]
        if not filtered_player_names:
            filtered_player_names = player_names
    else:
        filtered_player_names = player_names

    # Keep the previously selected player if they're in this match's roster too;
    # only fall back to the first player when they aren't (e.g. they didn't play
    # in the newly selected match, or the search filtered them out). This check
    # runs BEFORE the widget is created — the widget's own key then owns the
    # value from here on, which is what actually makes the selection stick.
    if "selected_player" not in st.session_state or st.session_state["selected_player"] not in filtered_player_names:
        st.session_state["selected_player"] = filtered_player_names[0] if filtered_player_names else None

    selected_player = st.sidebar.selectbox("Player", filtered_player_names, key="selected_player")

if selected_match_id != "ALL":
    st.sidebar.markdown(f"**Opponent:** {selected_match_meta['opponent']}")
else:
    st.sidebar.markdown(f"**{len(matches)} matches loaded**")

if skipped_files:
    st.sidebar.caption(f"⚠️ Skipped files: {', '.join(skipped_files)}")

if gps_unmatched:
    st.sidebar.caption(
        "⚠️ GPS names not found in Sheet2 (check spelling): " + ", ".join(gps_unmatched)
    )

st.sidebar.markdown("---")
st.sidebar.caption("Open this app on your phone and bookmark it for quick access after every match.")

# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def html_table(df, styles=None):
    """Light HTML table (replaces st.dataframe's heavy interactive grid, which
    is slow to load on phones). styles: same-shape DataFrame of inline CSS."""
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    body = ""
    for i in range(len(df)):
        cells = ""
        for j, c in enumerate(df.columns):
            css = styles.iat[i, j] if styles is not None else ""
            style_attr = f' style="{css}"' if css else ""
            cells += f"<td{style_attr}>{html.escape(str(df.iat[i, j]))}</td>"
        body += f"<tr>{cells}</tr>"
    st.markdown(
        f'<div style="overflow-x:auto;"><table class="compare-table data-table">'
        f"<tr>{head}</tr>{body}</table></div>",
        unsafe_allow_html=True,
    )


def stat_table(pairs):
    """pairs: list of (label, value) tuples"""
    rows_html = "".join(
        f'<tr><td class="label">{label}</td><td class="value">{value}</td></tr>'
        for label, value in pairs
    )
    st.markdown(f'<table class="stat-table">{rows_html}</table>', unsafe_allow_html=True)


def round_half_up(value, digits=0):
    """Round like people expect: .5 always goes up (12.5 → 13, 31.05 → 31.1).
    Python's built-in rounding sends .5 to the even number (12.5 → 12) and is
    thrown off by tiny float errors (31.05 stored as 31.0499999…)."""
    cleaned = Decimal(repr(round(float(value), 9)))  # strip float noise first
    return float(cleaned.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def pct(won, total):
    return f"{round_half_up(won / total * 100):.0f}%" if total > 0 else "—"


def fmt(n):
    return f"{int(n)}" if float(n).is_integer() else f"{n}"


# ----------------------------------------------------------------------------
# GPS comparison: each match vs the average of all OTHER matches
# ----------------------------------------------------------------------------
GPS_MIN_MINUTES = 20        # shorter appearances get no per-90 numbers (too noisy)
GPS_MIN_OTHER_MATCHES = 2   # need at least this many other matches before comparing
GPS_NEUTRAL_BAND = 3        # within ±3% of the average counts as "normal" (gray)


def fmt_m(v):
    """Meters, whole numbers with thousands separator."""
    return "—" if v is None or pd.isna(v) else f"{round_half_up(v):,.0f}"


def fmt_kmh(v):
    """Speed, 1 decimal."""
    return "—" if v is None or pd.isna(v) else f"{round_half_up(v, 1):.1f}"


def gps_diff(this_val, avg_val):
    """Percent difference vs average, plus a color: orange above, red below,
    gray when within the neutral band. Color and text use the same rounded
    number, so they always agree."""
    if this_val is None or avg_val is None or pd.isna(this_val) or pd.isna(avg_val) or avg_val == 0:
        return "—", "#9ca3af"
    change = int(round_half_up((this_val - avg_val) / avg_val * 100))
    if change > GPS_NEUTRAL_BAND:
        color = ORANGE
    elif change < -GPS_NEUTRAL_BAND:
        color = "#ef4444"
    else:
        color = "#9ca3af"
    sign = "+" if change > 0 else "−" if change < 0 else ""
    return f"{sign}{abs(change)}%", color


def gps_compare_table(rows, with_avg=True):
    """rows: list of (label, this_val, avg_val, formatter[, compare]).
    compare=False makes an info-only row (no Season Avg / +/-)."""
    if with_avg:
        header = "<tr><th></th><th>This Match</th><th>Season Avg</th><th>+/-</th></tr>"
    else:
        header = "<tr><th></th><th>This Match</th></tr>"
    body = ""
    for label, this_val, avg_val, f, *opts in rows:
        compare = opts[0] if opts else True
        body += f'<tr><td>{label}</td><td style="color:#e5e5e5;">{f(this_val)}</td>'
        if with_avg and not compare:
            body += "<td></td><td></td>"
        elif with_avg:
            diff_text, color = gps_diff(this_val, avg_val)
            body += (
                f'<td style="color:#a3a3a3;">{f(avg_val)}</td>'
                f'<td style="font-weight:700; color:{color};">{diff_text}</td>'
            )
        body += "</tr>"
    st.markdown(f'<table class="compare-table">{header}{body}</table>', unsafe_allow_html=True)


# Player GPS rows + minutes played (from Sheet2), so we can scale to per 90.
gps_full = gps_df.merge(
    combined_df[["NAME", "__match_id", "MINUTES"]],
    on=["NAME", "__match_id"], how="left",
)
gps_full["MINUTES"] = pd.to_numeric(gps_full["MINUTES"], errors="coerce").fillna(0)
_qualifies = gps_full["MINUTES"] >= GPS_MIN_MINUTES
_safe_minutes = gps_full["MINUTES"].where(gps_full["MINUTES"] > 0)
gps_full["Distance p90"] = (gps_full["Distance"] / _safe_minutes * 90).where(_qualifies)
gps_full["Dist Speed p90"] = (gps_full["Dist Speed 20-25"] / _safe_minutes * 90).where(_qualifies)

# Team totals per match (sum of every player), plus the fastest player.
_total_rows = []
for _mid, _g in gps_full.groupby("__match_id"):
    _speeds = _g["Max Speed"]
    _fastest = _g.loc[_speeds.idxmax(), "NAME"] if _speeds.notna().any() else ""
    # Team-wide sprint level: average of each player's max speed, excluding
    # short cameos so a 10' sub doesn't drag it down.
    _avg_max = _g.loc[_g["MINUTES"] >= GPS_MIN_MINUTES, "Max Speed"].mean()
    _total_rows.append({
        "__match_id": _mid,
        "__matchup": _g["__matchup"].iloc[0],
        "__date": _g["__date"].iloc[0],
        "Total Distance": _g["Distance"].sum(),
        "Total Dist Speed": _g["Dist Speed 20-25"].sum(),
        "Top Speed": _speeds.max(),
        "Top Speed Player": _fastest,
        "Avg Max Speed": _avg_max,
    })
gps_match_totals = pd.DataFrame(
    _total_rows,
    columns=["__match_id", "__matchup", "__date", "Total Distance", "Total Dist Speed", "Top Speed", "Top Speed Player", "Avg Max Speed"],
).set_index("__match_id")


# ============================================================================
# COMPARE: a player in one match vs his own season average (per match numbers)
# ============================================================================
# Rules:
#   * "His Avg" = his OTHER matches (never the one being compared) with
#     GPS_MIN_MINUTES+ minutes; a comparison needs GPS_MIN_OTHER_MATCHES of them.
#     Short cameos are left out so they don't drag his average down.
#   * % stats are pooled: total won / total attempts over those matches.
#   * "+/-" is shown as % for big-volume stats, as a plain difference for rare
#     events (goals, shots...), and for % stats as the gap between the two %s.
#   * Colors: orange = better than his average, red = worse, gray = normal.
#     For "lower is better" stats (possessions lost, fouls...) this flips.
SHOT_COLS = ["INSIDE ON TARGET", "INSIDE OFF TARGET", "INSIDE BLOCKED",
             "OUTSIDE ON TARGET", "OUTSIDE OFF TARGET", "OUTSIDE BLOCKED"]
DUEL_WON_COLS = ["OFFENSIVE DUELS WON", "DEFENSIVE DUELS WON", "AERIAL DUES WON"]
DUEL_TOTAL_COLS = ["TOTAL OFFENSIVE DUELS", "TOTAL DEFENSIVE DUELS", "TOTAL AERIAL DUELS"]
POSS_LOST_COLS = ["POSSESION LOST OWN HALF", "POSSESSION LOST OWN HALF LED TO A SHOT",
                  "POSSESSION LOST OPPs HALF", "POSSESSION LOST OPPs HALF LED TO A SHOT"]
RECOVERY_COLS = ["BALL RECOVERY OWN HALF", "BALL RECOVERY OWN HALF LED TO A SHOT",
                 "BALL RECOVERY OPPs HALF", "BALL RECOVERY OPPs HALF LED TO A SHOT"]
PASS_COLS = ["PASSES OWN HALF", "PASSES OPPS HALF"]
CMP_GRAY = "#9ca3af"
CMP_RED = "#ef4444"


def _cols(*cols):
    return lambda r: float(sum(float(r[c]) for c in cols))


def _col_or_none(col):
    def get(r):
        v = pd.to_numeric(r.get(col), errors="coerce")
        return None if pd.isna(v) else float(v)
    return get


def _count(label, fn, diff="event", better="high", fmt_kind="num", known=False):
    # known=True: also known in a match with no video (goals, cards, GPS...)
    return {"label": label, "kind": "count", "fn": fn, "diff": diff, "better": better, "fmt": fmt_kind,
            "known": known}


def _rate(label, num_cols, den_cols, attempts=True):
    return {"label": label, "kind": "rate", "num": _cols(*num_cols), "den": _cols(*den_cols),
            "diff": "pts", "better": "high", "fmt": "pct", "attempts": attempts}


def cmp_attempts(m, r):
    """'3/5' under a % stat, so a 0% from a single duel reads as what it is."""
    if not m.get("attempts"):
        return ""
    den = m["den"](r)
    if den <= 0:
        return ""
    return f'<div class="att-sub">{fmt(m["num"](r))}/{fmt(den)}</div>'


def _peak(label, fn):
    return {"known": True, "label": label, "kind": "peak", "fn": fn, "diff": "pct", "better": "high", "fmt": "kmh"}


CMP_DUELS = [
    _count("Total Duels", _cols(*DUEL_TOTAL_COLS), diff="pct"),
    _rate("Duels Won %", DUEL_WON_COLS, DUEL_TOTAL_COLS),
    _rate("Offensive Duels Won %", ["OFFENSIVE DUELS WON"], ["TOTAL OFFENSIVE DUELS"]),
    _rate("Defensive Duels Won %", ["DEFENSIVE DUELS WON"], ["TOTAL DEFENSIVE DUELS"]),
    _rate("Aerial Duels Won %", ["AERIAL DUES WON"], ["TOTAL AERIAL DUELS"]),
]
CMP_PASSING = [
    _count("Total Passes", _cols(*PASS_COLS), diff="pct"),
    _rate("Pass Accuracy %", ["ACCURATE PASSES"], PASS_COLS),
    _count("Progressive Passes", _cols("PROGRESSIVE PASSES"), diff="pct"),
    _rate("Progressive Pass Accuracy %", ["ACCURATE PROGRESSIVE PASSES"], ["PROGRESSIVE PASSES"]),
    _rate("Cross Accuracy %", ["ACCURATE CROSSES"], ["CROSSES"]),
    _rate("Long Ball Accuracy %", ["SUCCESSFUL LONG BALLS"], ["TOTAL LONG BALLS"]),
]
CMP_GPS = [
    _count("Distance (meters)", _col_or_none("GPS Distance"), diff="pct", fmt_kind="m", known=True),
    _count("Dist. Speed 20→25", _col_or_none("GPS DistSpeed"), diff="pct", fmt_kind="m", known=True),
    _peak("Max Speed (km/h)", _col_or_none("GPS MaxSpeed")),
]
COMPARE_OUTFIELD = {
    "Attacking": [
        _count("Goals", _cols("GOAL"), known=True),
        _count("Assists", _cols("ASSISTS"), known=True),
        _count("Total Shots", _cols(*SHOT_COLS)),
        _count("Shots On Target", _cols("INSIDE ON TARGET", "OUTSIDE ON TARGET")),
        _count("Key Passes", _cols("KEY PASSES")),
        _count("Big Chances Created", _cols("BIG CHANCES CREATED")),
    ],
    "Duels": CMP_DUELS,
    "Passing": CMP_PASSING,
    "Defending": [
        _count("Tackles Won", _cols("TACKLES WON")),
        _count("Interceptions", _cols("INTERCEPTIONS")),
        _count("Clearances", _cols("CLEARANCES")),
        _count("Ball Recoveries", _cols(*RECOVERY_COLS), diff="pct"),
        _count("Possessions Lost", _cols(*POSS_LOST_COLS), diff="pct", better="low"),
        _count("Fouls Won", _cols("FOULS WON")),
        _count("Fouls Committed", _cols("FOULS COMMITTED"), better="low"),
    ],
    "GPS": CMP_GPS,
}
COMPARE_GK = {
    "Goalkeeping": [
        _count("Saves", _cols("SAVES INSIDE THE BOX", "SAVES OUTSIDE THE BOX")),
        _count("Goals Conceded", _cols("GOALS CONCEDED"), better="low", known=True),
        _count("Big Chances Saved", _cols("BIG CHANCES SAVED")),
        _rate("Save %", ["SAVES INSIDE THE BOX", "SAVES OUTSIDE THE BOX"],
              ["SAVES INSIDE THE BOX", "SAVES OUTSIDE THE BOX", "GOALS CONCEDED"], attempts=False),
    ],
    "Duels": CMP_DUELS,
    "Passing": CMP_PASSING,
    "GPS": CMP_GPS,
}


def cmp_unknown(m, r):
    """True when this stat can't be known for this match (no video)."""
    return r["__match_id"] in NO_EVENT_IDS and not m.get("known")


def cmp_value(m, r):
    """A metric's value for one match row (None = not available)."""
    if cmp_unknown(m, r):
        return None
    if m["kind"] == "rate":
        den = m["den"](r)
        return m["num"](r) / den * 100 if den > 0 else None
    return m["fn"](r)


def cmp_average(m, rows):
    """His average over `rows` (his other qualifying matches), or None if
    fewer than GPS_MIN_OTHER_MATCHES of them have this metric."""
    if m["kind"] == "rate":
        valid = [r for r in rows if not cmp_unknown(m, r) and m["den"](r) > 0]
        if len(valid) < GPS_MIN_OTHER_MATCHES:
            return None
        return sum(m["num"](r) for r in valid) / sum(m["den"](r) for r in valid) * 100
    vals = [v for v in (cmp_value(m, r) for r in rows) if v is not None]
    return sum(vals) / len(vals) if len(vals) >= GPS_MIN_OTHER_MATCHES else None


def cmp_fmt(m, v):
    if v is None or pd.isna(v):
        return "—"
    if m["fmt"] == "pct":
        return f"{round_half_up(v):.0f}%"
    if m["fmt"] == "m":
        return fmt_m(v)
    if m["fmt"] == "kmh":
        return fmt_kmh(v)
    r1 = round_half_up(v, 1)
    return f"{int(r1)}" if float(r1).is_integer() else f"{r1:.1f}"


def cmp_diff(m, this_val, avg_val):
    """(+/- text, color). Text and color come from the same rounded number."""
    if this_val is None or avg_val is None:
        return "—", CMP_GRAY
    if m["diff"] == "pct":
        if avg_val == 0:
            return "—", CMP_GRAY
        d = int(round_half_up((this_val - avg_val) / avg_val * 100))
        text, band = f"{abs(d)}%", GPS_NEUTRAL_BAND
    elif m["diff"] == "pts":
        # % stats: the gap between the two numbers as shown, so 56% vs 52% reads +4%
        d = int(round_half_up(this_val) - round_half_up(avg_val))
        text, band = f"{abs(d)}%", GPS_NEUTRAL_BAND
    else:  # rare events: plain difference, again from the numbers as shown
        d = round_half_up(round_half_up(this_val, 1) - round_half_up(avg_val, 1), 1)
        text, band = f"{abs(d):.1f}", 0
    sign = "+" if d > 0 else "−" if d < 0 else ""
    if d > band:
        color = ORANGE if m["better"] == "high" else CMP_RED
    elif d < -band:
        color = CMP_RED if m["better"] == "high" else ORANGE
    else:
        color = CMP_GRAY
    return f"{sign}{text}", color



# ---- Team version: the team in one match vs the team's other matches -------
# Same rules and colors as the player version, without the minutes rule.
# Stats come from the same sheets as the Team Stats page (Sheet1 = "T",
# Sheet2 summed over players = "P", Sheet3 = "O", GPS team totals = "G").
def _src(prefix, *cols):
    def get(r):
        total = 0.0
        for c in cols:
            v = pd.to_numeric(r.get(f"{prefix}:{c}"), errors="coerce")
            if pd.isna(v):
                return None  # e.g. no Sheet3 / no GPS for this match
            total += float(v)
        return total
    return get


def _tcount(label, prefix, cols, diff="pct", better="high", fmt_kind="num"):
    # Known without video: GPS, and Sheet1's result/cards columns
    known = prefix == "G" or (prefix == "T" and set(cols) <= KNOWN_WITHOUT_VIDEO_TEAM)
    return _count(label, _src(prefix, *cols), diff=diff, better=better, fmt_kind=fmt_kind, known=known)


def _trate(label, prefix, num_cols, den_cols):
    num, den = _src(prefix, *num_cols), _src(prefix, *den_cols)
    return {"label": label, "kind": "rate", "num": lambda r: num(r) or 0.0, "den": lambda r: den(r) or 0.0,
            "diff": "pts", "better": "high", "fmt": "pct", "attempts": True}


T_DUEL_TOTALS = ["Total Offensive Duels", "Total Defensive Duels", "Total Aerial Duels"]
T_DUEL_WON = ["Offensive Duels Won", "Defensive Duels Won", "Aerial Duels Won"]
COMPARE_TEAM = {
    "Result": [
        _tcount("Goals Scored", "T", ["Goals Scored"], diff="event"),
        _tcount("Goals Conceded", "T", ["Goals Conceded"], diff="event", better="low"),
    ],
    "Shooting": [
        _tcount("Total Shots", "P", SHOT_COLS),
        _tcount("Shots On Target", "P", ["INSIDE ON TARGET", "OUTSIDE ON TARGET"]),
        _tcount("Shots Inside the Box", "P", ["INSIDE ON TARGET", "INSIDE OFF TARGET", "INSIDE BLOCKED"]),
        _tcount("Big Chances", "P", ["BIG CHANCES SCORED", "BIG CHANCES MISSED"]),
    ],
    "Shots Against": [
        _tcount("Shots Against", "O", ["Total Shots Opp"], better="low"),
        _tcount("On Target Against", "O", ["Shots On Target Opp"], better="low"),
        _tcount("Big Chances Against", "O", ["Big Chances Opp"], better="low"),
    ],
    "Duels": [
        _tcount("Total Duels", "T", T_DUEL_TOTALS),
        _trate("Duels Won %", "T", T_DUEL_WON, T_DUEL_TOTALS),
        _trate("Offensive Duels Won %", "T", ["Offensive Duels Won"], ["Total Offensive Duels"]),
        _trate("Defensive Duels Won %", "T", ["Defensive Duels Won"], ["Total Defensive Duels"]),
        _trate("Aerial Duels Won %", "T", ["Aerial Duels Won"], ["Total Aerial Duels"]),
    ],
    "Passing": [
        _tcount("Total Passes", "P", PASS_COLS),
        _trate("Pass Accuracy %", "P", ["ACCURATE PASSES"], PASS_COLS),
        _trate("Opp. Half Pass Accuracy %", "P", ["OPPS HALF ACCURATE PASSES"], ["PASSES OPPS HALF"]),
        _tcount("Progressive Passes", "P", ["PROGRESSIVE PASSES"]),
        _trate("Progressive Pass Accuracy %", "P", ["ACCURATE PROGRESSIVE PASSES"], ["PROGRESSIVE PASSES"]),
        _trate("Cross Accuracy %", "P", ["ACCURATE CROSSES"], ["CROSSES"]),
        _trate("Long Ball Accuracy %", "P", ["SUCCESSFUL LONG BALLS"], ["TOTAL LONG BALLS"]),
    ],
    "Creativity": [
        _tcount("Big Chances Created", "T", ["Created"]),
        _tcount("Key Passes", "P", ["KEY PASSES"]),
    ],
    "Possession": [
        _tcount("Possessions Lost", "T", ["Possession Lost Own Half", "Possession Lost Own Half led to a shot",
                                          "Possession Lost Opps Half", "Possession Lost Opps Half led to a shot"], better="low"),
        _tcount("Ball Recoveries", "T", ["Ball Recoveries Own Half", "Ball Recoveries Own Half led to a shot",
                                         "Ball Recoveries Opps Half", "Ball Recoveries Opps Half led to a shot"]),
    ],
    "Defending & Discipline": [
        _tcount("Tackles Won", "P", ["TACKLES WON"]),
        _tcount("Fouls Won", "T", ["Fouls Won"]),
        _tcount("Fouls Committed", "T", ["Fouls Commited"], better="low"),
        _tcount("Yellow Cards", "T", ["Yellow Cards"], better="low"),
    ],
    "Set Pieces": [
        _tcount("Corners", "T", ["Corners"]),
        _tcount("Corners Against", "T", ["Opps Corners"], better="low"),
    ],
    "GPS": [
        _tcount("Total Distance (meters)", "G", ["Total Distance"], fmt_kind="m"),
        _tcount("Total Dist. Speed 20→25", "G", ["Total Dist Speed"], fmt_kind="m"),
        {"label": "Avg Max Speed (km/h)", "kind": "peak", "fn": _src("G", "Avg Max Speed"), "known": True,
         "diff": "pct", "better": "high", "fmt": "kmh"},
    ],
}


def compare_tables(categories, this, others, with_avg, avg_header):
    """One table per category: This Match | avg | +/- (avg columns only when
    there are enough other matches). A category with nothing for this match
    (no GPS, no Sheet3) gets a short note instead. For a match with no video
    only the stats known without video are listed (one note at the top of the
    page says why)."""
    for cat, metrics in categories.items():
        if this["__match_id"] in NO_EVENT_IDS:
            metrics = [m for m in metrics if m.get("known")]
            if not metrics:
                continue
        st.markdown(f'<div class="section-title">{cat}</div>', unsafe_allow_html=True)
        values = [cmp_value(m, this) for m in metrics]
        if all(v is None for v in values):
            st.caption(f"No {cat} data for this match.")
            continue
        if with_avg:
            body = f"<tr><th></th><th>This Match</th><th>{avg_header}</th><th>+/-</th></tr>"
        else:
            body = "<tr><th></th><th>This Match</th></tr>"
        for m, tv in zip(metrics, values):
            body += f'<tr><td>{m["label"]}</td><td style="color:#e5e5e5;">{cmp_fmt(m, tv)}{cmp_attempts(m, this)}</td>'
            if with_avg:
                av = cmp_average(m, others)
                dtext, dcolor = cmp_diff(m, tv, av)
                body += (f'<td style="color:#a3a3a3;">{cmp_fmt(m, av)}</td>'
                         f'<td style="font-weight:700; color:{dcolor}; white-space:nowrap;">{dtext}</td>')
            body += "</tr>"
        st.markdown(f'<table class="compare-table">{body}</table>', unsafe_allow_html=True)


def _match_label(r):
    return f'{r["__matchup"]} ({r["__date"].strftime("%d %b %Y")})'


if view_mode == "Compare":
    n_scope = len(matches)
    _subtitle = "Team Progress" if compare_subject == "Team" else "Player Progress"
    st.markdown(
        f"""
        <div class="center-header">
            <img src="data:image/png;base64,{LOGO_B64}">
            <p class="matchup">Compare</p>
            <p class="team-sub">{n_scope} {scope_word}Match{'es' if n_scope != 1 else ''}{month_suffix} · {_subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.radio("Compare", ["Player", "Team"], horizontal=True, key="compare_subject", label_visibility="collapsed")

    if compare_subject == "Team":
        # One record per match in the current filters, newest first.
        _p_cols = [c for c in combined_df.columns if c not in NON_STAT_COLS]
        _p_sums = combined_df.groupby("__match_id")[_p_cols].sum()
        team_records = []
        for mm in sorted(matches, key=lambda x: x["date"], reverse=True):
            mid = mm["match_id"]
            _t = team_df[team_df["__match_id"] == mid]
            if _t.empty:
                continue
            rec = {"__match_id": mid, "__matchup": mm["matchup"], "__date": mm["date"]}
            rec.update({f"T:{k}": v for k, v in _t.iloc[0].items()})
            if mid in _p_sums.index:
                rec.update({f"P:{k}": v for k, v in _p_sums.loc[mid].items()})
            _o = opponent_df[opponent_df["__match_id"] == mid] if not opponent_df.empty else opponent_df
            if not _o.empty:
                rec.update({f"O:{k}": v for k, v in _o.iloc[0].items()})
            if mid in gps_match_totals.index:
                rec.update({f"G:{k}": v for k, v in gps_match_totals.loc[mid].items()})
            team_records.append(rec)

        st.markdown(f'<h2 style="margin:0.3rem 0 0.2rem 0;">{TEAM_NAME}</h2>', unsafe_allow_html=True)
        if not team_records:
            st.info("No team data for these filters.")
            st.stop()
        t_labels = [_match_label(r) for r in team_records]
        if "compare_team_match" not in st.session_state or st.session_state["compare_team_match"] not in t_labels:
            st.session_state["compare_team_match"] = t_labels[0]
        chosen = st.selectbox("Match", t_labels, key="compare_team_match")
        this = team_records[t_labels.index(chosen)]
        others = [r for r in team_records if r["__match_id"] != this["__match_id"]]
        with_avg = len(others) >= GPS_MIN_OTHER_MATCHES
        st.caption(f'{outcome_label(this["T:Outcome"])} · {fmt(this["T:Goals Scored"])}-{fmt(this["T:Goals Conceded"])} '
                   f'· {this["T:Competition"]}')
        if not with_avg:
            st.caption(f"Season comparison appears once there are {GPS_MIN_OTHER_MATCHES} other matches "
                       f"in these filters.")
        if this["__match_id"] in NO_EVENT_IDS:
            st.info(NO_VIDEO_NOTE)
        compare_tables(COMPARE_TEAM, this, others, with_avg, "Team Avg")
        if with_avg:
            _cap = f"Team Avg = the team's other {len(others)} matches in these filters."
            _k = sum(r["__match_id"] in NO_EVENT_IDS for r in others)
            if _k:
                _cap += f" Event stats leave out the {_k} with no video."
            st.caption(_cap)
        st.markdown("---")
        st.caption("MPAM FC · Team Progress")
        st.stop()

    cmp_player_rows = combined_df[combined_df["NAME"] == selected_player].copy()
    _gps_cols = gps_df[["NAME", "__match_id", "Distance", "Max Speed", "Dist Speed 20-25"]].rename(
        columns={"Distance": "GPS Distance", "Max Speed": "GPS MaxSpeed", "Dist Speed 20-25": "GPS DistSpeed"}
    )
    cmp_player_rows = cmp_player_rows.merge(_gps_cols, on=["NAME", "__match_id"], how="left")
    cmp_player_rows = cmp_player_rows.sort_values("__date", ascending=False).reset_index(drop=True)
    cmp_records = cmp_player_rows.to_dict("records")
    _pos_mode = cmp_player_rows["POSITION"].mode()
    cmp_position = _pos_mode.iat[0] if not _pos_mode.empty else cmp_player_rows["POSITION"].iloc[0]
    cmp_categories = COMPARE_GK if str(cmp_position).strip().upper() == "GK" else COMPARE_OUTFIELD

    st.markdown(f'<h2 style="margin:0.3rem 0 0.2rem 0;">{selected_player}</h2>', unsafe_allow_html=True)
    st.markdown(f"**Position:** {format_position(cmp_position)}")

    cmp_labels = [_match_label(r) for r in cmp_records]
    if "compare_match" not in st.session_state or st.session_state["compare_match"] not in cmp_labels:
        st.session_state["compare_match"] = cmp_labels[0]
    chosen = st.selectbox("Match", cmp_labels, key="compare_match")
    this = cmp_records[cmp_labels.index(chosen)]
    mins = float(this["MINUTES"])
    others = [r for r in cmp_records
              if r["__match_id"] != this["__match_id"] and float(r["MINUTES"]) >= GPS_MIN_MINUTES]
    short = mins < GPS_MIN_MINUTES
    with_avg = not short and len(others) >= GPS_MIN_OTHER_MATCHES
    st.caption(f"⏱️ {fmt(mins)}' played · {playing_type_label(this['Playing Type'])}")
    if short:
        st.caption(f"Short appearance (under {GPS_MIN_MINUTES}') — his numbers only, no comparison.")
    elif not with_avg:
        st.caption(f"Season comparison appears once he has {GPS_MIN_OTHER_MATCHES} other matches "
                   f"with {GPS_MIN_MINUTES}+ minutes.")

    if this["__match_id"] in NO_EVENT_IDS:
        st.info(NO_VIDEO_NOTE)
    compare_tables(cmp_categories, this, others, with_avg, "His Avg")
    if with_avg:
        avg_mins = sum(float(r["MINUTES"]) for r in others) / len(others)
        _cap = (f"His Avg = his other {len(others)} matches with {GPS_MIN_MINUTES}+ minutes "
                f"(he averaged {fmt(round_half_up(avg_mins))}' in them).")
        _k = sum(r["__match_id"] in NO_EVENT_IDS for r in others)
        if _k:
            _cap += f" Event stats leave out the {_k} with no video."
        st.caption(_cap)

    st.markdown("---")
    st.caption("MPAM FC · Player Progress")
    st.stop()


if view_mode == "Player Stats":
    # ----------------------------------------------------------------------------
    # Build the row of stats to display: single match, or season aggregate
    # ----------------------------------------------------------------------------
    is_all_games = selected_match_id == "ALL"

    if is_all_games:
        player_history = combined_df[combined_df["NAME"] == selected_player].sort_values("__date", ascending=False)
        stat_cols = [c for c in player_history.columns if c not in NON_STAT_COLS]
        row = player_history[stat_cols].sum()
        position_mode = player_history["POSITION"].mode()
        row["POSITION"] = position_mode.iat[0] if not position_mode.empty else player_history["POSITION"].iloc[0]
        matches_played = player_history["__match_id"].nunique()
    else:
        player_row_df = scoped_df[scoped_df["NAME"] == selected_player]
        if player_row_df.empty:
            st.markdown(
                f"""
                <div class="center-header">
                    <img src="data:image/png;base64,{LOGO_B64}">
                    <p class="matchup">{selected_match_meta['matchup']}</p>
                    <p class="team-sub">{selected_match_meta['competition']} · Player Review</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
            st.info(f"{selected_player} didn't feature in this match. Pick another match, or select **All Games**.")
            st.stop()
        row = player_row_df.iloc[0]
        matches_played = 1

    is_gk = str(row["POSITION"]).strip().upper() == "GK"

    # ----------------------------------------------------------------------------
    # Center header: logo + matchup / season info, above player name
    # ----------------------------------------------------------------------------
    if is_all_games:
        line1 = "All Games"
        line2 = f"{len(matches)} {scope_word}Match{'es' if len(matches) != 1 else ''}{month_suffix} · {'Month' if month_suffix else 'Season'} Review"
    else:
        line1 = selected_match_meta["matchup"]
        line2 = f'{selected_match_meta["competition"]} · Player Review'

    st.markdown(
        f"""
        <div class="center-header">
            <img src="data:image/png;base64,{LOGO_B64}">
            <p class="matchup">{line1}</p>
            <p class="team-sub">{line2}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


    # ----------------------------------------------------------------------------
    # Player header + headline boxes
    # ----------------------------------------------------------------------------
    st.markdown(f'<h2 style="margin:0.3rem 0 0.2rem 0;">{selected_player}</h2>', unsafe_allow_html=True)
    st.markdown(f"**Position:** {format_position(row['POSITION'])}")

    c1, c2, c3, c4 = st.columns(4)
    if is_all_games:
        headline = [
            (c1, "Matches Played", fmt(matches_played)),
            (c2, "Minutes", fmt(row["MINUTES"])),
            (c3, "Goals", fmt(row["GOAL"])),
            (c4, "Assists", fmt(row["ASSISTS"])),
        ]
    else:
        playing_type_raw = str(row["Playing Type"]).strip()
        started_label = playing_type_label(playing_type_raw)
        headline = [
            (c1, "Minutes", fmt(row["MINUTES"])),
            (c2, "Goals", fmt(row["GOAL"])),
            (c3, "Assists", fmt(row["ASSISTS"])),
            (c4, "Playing Type", started_label),
        ]

    for col, label, value in headline:
        col.markdown(
            f'<div class="headline-card"><div class="headline-value">{value}</div>'
            f'<div class="headline-label">{label}</div></div>',
            unsafe_allow_html=True,
        )

    # ----------------------------------------------------------------------------
    # Match-by-match breakdown (All Games mode only) — see every game at once
    # ----------------------------------------------------------------------------
    if is_all_games:
        st.markdown('<div class="section-title">📅 Match-by-Match</div>', unsafe_allow_html=True)
        breakdown = pd.DataFrame({
            "Date": player_history["__date"].dt.strftime("%d %b %Y"),
            "Match": player_history["__matchup"],
            "Competition": player_history["Competition"],
            "Result": player_history["Outcome"].map(outcome_label),
            "Started": player_history["Playing Type"].map(playing_type_label),
            "Minutes": player_history["MINUTES"].astype(int),
            "Goals": player_history["GOAL"].astype(int),
            "Assists": player_history["ASSISTS"].astype(int),
        })
        html_table(breakdown)

    # Matches on this page; if none has video there are no event stats at all.
    _page_ids = list(player_history["__match_id"].unique()) if is_all_games else [selected_match_id]
    player_no_video = all(i in NO_EVENT_IDS for i in _page_ids)
    if is_all_games and not player_no_video:
        _cap = no_video_caption(_page_ids, MATCH_SHORT)
        if _cap:
            st.caption(_cap)

    if player_no_video:
        # No event stats here: only what is known without video.
        st.info(NO_VIDEO_NOTE_ALL if is_all_games and len(_page_ids) > 1 else NO_VIDEO_NOTE)
        st.markdown('<div class="section-title">🛡️ Discipline</div>', unsafe_allow_html=True)
        _known_rows = [
            ("Yellow Cards", fmt(row["YELLOW CARDS"])),
            ("Red Cards", fmt(row["RED CARDS"])),
        ]
        if is_gk:
            _known_rows.insert(0, ("Goals Conceded", fmt(row["GOALS CONCEDED"])))
        stat_table(_known_rows)
    else:
        def render_duels():
            st.markdown('<div class="section-title">🥊 Duels</div>', unsafe_allow_html=True)
            total_duels_won = row["OFFENSIVE DUELS WON"] + row["DEFENSIVE DUELS WON"] + row["AERIAL DUES WON"]
            total_duels = row["TOTAL OFFENSIVE DUELS"] + row["TOTAL DEFENSIVE DUELS"] + row["TOTAL AERIAL DUELS"]
            stat_table([
                ("Offensive Duels", f'{fmt(row["OFFENSIVE DUELS WON"])} / {fmt(row["TOTAL OFFENSIVE DUELS"])} won ({pct(row["OFFENSIVE DUELS WON"], row["TOTAL OFFENSIVE DUELS"])})'),
                ("Defensive Duels", f'{fmt(row["DEFENSIVE DUELS WON"])} / {fmt(row["TOTAL DEFENSIVE DUELS"])} won ({pct(row["DEFENSIVE DUELS WON"], row["TOTAL DEFENSIVE DUELS"])})'),
                ("Aerial Duels", f'{fmt(row["AERIAL DUES WON"])} / {fmt(row["TOTAL AERIAL DUELS"])} won ({pct(row["AERIAL DUES WON"], row["TOTAL AERIAL DUELS"])})'),
                ("Total Duels", f'{fmt(total_duels_won)} / {fmt(total_duels)} won ({pct(total_duels_won, total_duels)})'),
            ])


        if is_gk:
            # ------------------------------------------------------------------------
            # Goalkeeper (shown first, replaces Shooting, for GKs only)
            # ------------------------------------------------------------------------
            st.markdown('<div class="section-title">🧤 Goalkeeper</div>', unsafe_allow_html=True)
            total_saves = row["SAVES INSIDE THE BOX"] + row["SAVES OUTSIDE THE BOX"]
            gk_rows = [
                ("Goals Conceded", fmt(row["GOALS CONCEDED"])),
                ("Total Saves", fmt(total_saves)),
                ("Saves — Inside the Box", fmt(row["SAVES INSIDE THE BOX"])),
                ("Saves — Outside the Box", fmt(row["SAVES OUTSIDE THE BOX"])),
                ("Big Chances Saved", fmt(row["BIG CHANCES SAVED"])),
            ]
            if row["PENALTY SAVED"] > 0:
                gk_rows.append(("Penalty Saved", fmt(row["PENALTY SAVED"])))
            stat_table(gk_rows)
        else:
            # ------------------------------------------------------------------------
            # Shooting
            # ------------------------------------------------------------------------
            st.markdown('<div class="section-title">🎯 Shooting</div>', unsafe_allow_html=True)
            total_shots = (
                row["INSIDE ON TARGET"] + row["INSIDE OFF TARGET"] + row["INSIDE BLOCKED"]
                + row["OUTSIDE ON TARGET"] + row["OUTSIDE OFF TARGET"] + row["OUTSIDE BLOCKED"]
            )
            total_shots_on_target = row["INSIDE ON TARGET"] + row["OUTSIDE ON TARGET"]
            total_shots_off_target = row["INSIDE OFF TARGET"] + row["OUTSIDE OFF TARGET"]
            total_shots_blocked = row["INSIDE BLOCKED"] + row["OUTSIDE BLOCKED"]
            stat_table([
                ("Total Shots", fmt(total_shots)),
                ("Total Shots On Target", fmt(total_shots_on_target)),
                ("Total Shots Off Target", fmt(total_shots_off_target)),
                ("Total Shots Blocked", fmt(total_shots_blocked)),
            ])
            shoot_col1, shoot_col2 = st.columns(2)
            with shoot_col1:
                st.markdown("**Inside the Box**")
                stat_table([
                    ("Shots On Target", fmt(row["INSIDE ON TARGET"])),
                    ("Shots Off Target", fmt(row["INSIDE OFF TARGET"])),
                    ("Shots Blocked", fmt(row["INSIDE BLOCKED"])),
                ])
            with shoot_col2:
                st.markdown("**Outside the Box**")
                stat_table([
                    ("Shots On Target", fmt(row["OUTSIDE ON TARGET"])),
                    ("Shots Off Target", fmt(row["OUTSIDE OFF TARGET"])),
                    ("Shots Blocked", fmt(row["OUTSIDE BLOCKED"])),
                ])
            st.markdown("**Big Chances**")
            big_chance_rows = [
                ("Big Chances Scored", fmt(row["BIG CHANCES SCORED"])),
                ("Big Chances Missed", fmt(row["BIG CHANCES MISSED"])),
            ]
            if row["BIG CHANCES SAVED"] > 0:
                big_chance_rows.append(("Big Chances Saved", fmt(row["BIG CHANCES SAVED"])))
            if row["PENALTY SCORED"] > 0:
                big_chance_rows.append(("Penalty Scored", fmt(row["PENALTY SCORED"])))
            if row["PENALTY MISSED"] > 0:
                big_chance_rows.append(("Penalty Missed", fmt(row["PENALTY MISSED"])))
            stat_table(big_chance_rows)

            # Duels sits right after Shooting for outfield players
            render_duels()

        # ----------------------------------------------------------------------------
        # Passing
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🔄 Passing</div>', unsafe_allow_html=True)
        total_passes = row["PASSES OWN HALF"] + row["PASSES OPPS HALF"]
        total_accurate_passes = row["ACCURATE PASSES"]
        own_half_accurate_passes = total_accurate_passes - row["OPPS HALF ACCURATE PASSES"]
        pass_col1, pass_col2 = st.columns(2)
        with pass_col1:
            stat_table([
                ("Total Passes", f'{fmt(total_accurate_passes)} / {fmt(total_passes)} accurate ({pct(total_accurate_passes, total_passes)})'),
                ("Passes — Own Half", f'{fmt(own_half_accurate_passes)} / {fmt(row["PASSES OWN HALF"])} accurate ({pct(own_half_accurate_passes, row["PASSES OWN HALF"])})'),
                ("Passes — Opponent's Half", f'{fmt(row["OPPS HALF ACCURATE PASSES"])} / {fmt(row["PASSES OPPS HALF"])} accurate ({pct(row["OPPS HALF ACCURATE PASSES"], row["PASSES OPPS HALF"])})'),
            ])
        with pass_col2:
            stat_table([
                ("Progressive Passes", f'{fmt(row["ACCURATE PROGRESSIVE PASSES"])} / {fmt(row["PROGRESSIVE PASSES"])} accurate ({pct(row["ACCURATE PROGRESSIVE PASSES"], row["PROGRESSIVE PASSES"])})'),
                ("Crosses", f'{fmt(row["ACCURATE CROSSES"])} / {fmt(row["CROSSES"])} accurate ({pct(row["ACCURATE CROSSES"], row["CROSSES"])})'),
                ("Long Balls", f'{fmt(row["SUCCESSFUL LONG BALLS"])} / {fmt(row["TOTAL LONG BALLS"])} successful ({pct(row["SUCCESSFUL LONG BALLS"], row["TOTAL LONG BALLS"])})'),
            ])

        # ----------------------------------------------------------------------------
        # Creativity (chance creation)
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">✨ Creativity</div>', unsafe_allow_html=True)
        stat_table([
            ("Key Passes", fmt(row["KEY PASSES"])),
            ("Big Chances Created", fmt(row["BIG CHANCES CREATED"])),
        ])

        # ----------------------------------------------------------------------------
        # Possession
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">⚠️ Possession Lost & Recovered</div>', unsafe_allow_html=True)
        total_possession_lost = (
            row["POSSESION LOST OWN HALF"]
            + row["POSSESSION LOST OWN HALF LED TO A SHOT"]
            + row["POSSESSION LOST OPPs HALF"]
            + row["POSSESSION LOST OPPs HALF LED TO A SHOT"]
        )
        total_ball_recovery = (
            row["BALL RECOVERY OWN HALF"]
            + row["BALL RECOVERY OWN HALF LED TO A SHOT"]
            + row["BALL RECOVERY OPPs HALF"]
            + row["BALL RECOVERY OPPs HALF LED TO A SHOT"]
        )
        poss_col1, poss_col2 = st.columns(2)
        with poss_col1:
            stat_table([
                ("Total Possessions Lost", fmt(total_possession_lost)),
                ("Possession Lost — Own Half", fmt(row["POSSESION LOST OWN HALF"])),
                ("Possession Lost — Own Half Led to Opponent Shot", fmt(row["POSSESSION LOST OWN HALF LED TO A SHOT"])),
                ("Possession Lost — Opponent's Half", fmt(row["POSSESSION LOST OPPs HALF"])),
                ("Possession Lost — Opponent's Half Led to Opponent Shot", fmt(row["POSSESSION LOST OPPs HALF LED TO A SHOT"])),
            ])
        with poss_col2:
            stat_table([
                ("Total Ball Recoveries", fmt(total_ball_recovery)),
                ("Ball Recovery — Own Half", fmt(row["BALL RECOVERY OWN HALF"])),
                ("Ball Recovery — Own Half Led to Our Shot", fmt(row["BALL RECOVERY OWN HALF LED TO A SHOT"])),
                ("Ball Recovery — Opponent's Half", fmt(row["BALL RECOVERY OPPs HALF"])),
                ("Ball Recovery — Opponent's Half Led to Our Shot", fmt(row["BALL RECOVERY OPPs HALF LED TO A SHOT"])),
            ])

        # ----------------------------------------------------------------------------
        # Defensive & discipline
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🛡️ Defensive & Discipline</div>', unsafe_allow_html=True)
        def_col1, def_col2 = st.columns(2)
        with def_col1:
            stat_table([
                ("Tackles", f'{fmt(row["TACKLES WON"])} won / {fmt(row["TACKLES LOST"])} lost'),
                ("Clearances", fmt(row["CLEARANCES"])),
                ("Interceptions", fmt(row["INTERCEPTIONS"])),
            ])
        with def_col2:
            discipline_rows = [
                ("Fouls Won", fmt(row["FOULS WON"])),
                ("Fouls Committed", fmt(row["FOULS COMMITTED"])),
                ("Yellow Cards", fmt(row["YELLOW CARDS"])),
                ("Red Cards", fmt(row["RED CARDS"])),
            ]
            if row["PENALTY WON"] > 0:
                discipline_rows.append(("Penalty Won", fmt(row["PENALTY WON"])))
            if row["PENALTY COMMITTED"] > 0:
                discipline_rows.append(("Penalty Committed", fmt(row["PENALTY COMMITTED"])))
            stat_table(discipline_rows)

        # Duels sits last, only for goalkeepers
        if is_gk:
            render_duels()

    # --------------------------------------------------------------------------
    # GPS Metrics
    # --------------------------------------------------------------------------
    st.markdown('<div class="section-title">🏃 GPS Metrics</div>', unsafe_allow_html=True)
    player_gps_all = gps_full[gps_full["NAME"] == selected_player]

    if not is_all_games:
        this_rows = player_gps_all[player_gps_all["__match_id"] == selected_match_id]
        if this_rows.empty:
            st.caption("No GPS data available.")
        else:
            this = this_rows.iloc[0]
            mins = this["MINUTES"]
            st.caption(f"⏱️ {fmt(mins)}' played · {fmt_m(this['Distance'])} m covered")
            if mins < GPS_MIN_MINUTES:
                # Short cameo: per-90 would be wildly inflated, so raw numbers only.
                gps_compare_table([
                    ("Distance (meters)", this["Distance"], None, fmt_m),
                    ("Dist. Speed 20→25 (km/h)", this["Dist Speed 20-25"], None, fmt_m),
                    ("Max Speed (km/h)", this["Max Speed"], None, fmt_kmh),
                ], with_avg=False)
                st.caption(f"Short appearance (under {GPS_MIN_MINUTES}') — no per-90 comparison for this match.")
            else:
                # His other matches with enough minutes = his personal season baseline.
                others = player_gps_all[
                    (player_gps_all["__match_id"] != selected_match_id)
                    & (player_gps_all["MINUTES"] >= GPS_MIN_MINUTES)
                ]
                with_avg = len(others) >= GPS_MIN_OTHER_MATCHES
                gps_compare_table([
                    ("Distance per 90 (meters)", this["Distance p90"], others["Distance p90"].mean(), fmt_m),
                    ("Dist. Speed 20→25 per 90 (km/h)", this["Dist Speed p90"], others["Dist Speed p90"].mean(), fmt_m),
                    ("Max Speed (km/h)", this["Max Speed"], others["Max Speed"].mean(), fmt_kmh),
                ], with_avg=with_avg)
                if with_avg:
                    st.caption(
                        f"Season Avg = his other {len(others)} matches with {GPS_MIN_MINUTES}+ minutes. "
                        "Per 90 scales to a full match, so starts and sub appearances compare fairly."
                    )
                else:
                    st.caption(
                        f"Season comparison appears once he has {GPS_MIN_OTHER_MATCHES} other matches "
                        f"with {GPS_MIN_MINUTES}+ minutes."
                    )
    else:
        if player_gps_all.empty:
            st.caption("No GPS data available.")
        else:
            q = player_gps_all[player_gps_all["MINUTES"] >= GPS_MIN_MINUTES]
            q_minutes = q["MINUTES"].sum()
            d90 = q["Distance"].sum() / q_minutes * 90 if q_minutes > 0 else None
            s90 = q["Dist Speed 20-25"].sum() / q_minutes * 90 if q_minutes > 0 else None
            stat_table([
                ("Distance per 90 (meters)", fmt_m(d90)),
                ("Dist. Speed 20→25 per 90 (km/h)", fmt_m(s90)),
                ("Best Max Speed (km/h)", fmt_kmh(player_gps_all["Max Speed"].max())),
            ])
            hist = player_gps_all.sort_values("__date", ascending=False)

            # Match-by-match: each match vs his average in his OTHER matches
            # (20+ min only), same rule as the single-match view. The +/-% sits
            # inside the cell and the cell is colored orange/red/gray.
            compared_cols = [
                ("Distance per 90", "Distance p90", fmt_m),
                ("Dist. Speed 20→25 per 90", "Dist Speed p90", fmt_m),
                ("Max Speed", "Max Speed", fmt_kmh),
            ]
            display = pd.DataFrame({
                "Match": hist["__matchup"].values,
                "Min": hist["MINUTES"].map(fmt).values,
                "Distance (m)": hist["Distance"].map(fmt_m).values,
                "Distance per 90": "",
                "Dist. Speed 20→25": hist["Dist Speed 20-25"].map(fmt_m).values,
                "Dist. Speed 20→25 per 90": "",
                "Max Speed": "",
            })
            colors = pd.DataFrame("", index=display.index, columns=display.columns)
            for i, (_, r) in enumerate(hist.iterrows()):
                others = q[q["__match_id"] != r["__match_id"]]
                can_compare = (
                    r["MINUTES"] >= GPS_MIN_MINUTES and len(others) >= GPS_MIN_OTHER_MATCHES
                )
                for col_name, src_col, f in compared_cols:
                    text = f(r[src_col])
                    if can_compare and pd.notna(r[src_col]):
                        diff_text, color = gps_diff(r[src_col], others[src_col].mean())
                        text = f"{text} ({diff_text})"
                        colors.loc[i, col_name] = f"color: {color}; font-weight: 700;"
                    display.loc[i, col_name] = text
            html_table(display, colors)
            n_gps = len(hist)
            st.caption(
                f"Based on {n_gps} match{'es' if n_gps != 1 else ''} with GPS data. "
                f"+/-% = that match vs his average in his other matches ({GPS_MIN_MINUTES}+ min)."
            )

    st.markdown("---")
    st.caption("MPAM FC · Player Review Dashboard")
else:
    # ============================================================================
    # TEAM STATS DASHBOARD
    # ============================================================================
    is_all_games_team = selected_match_id == "ALL"

    if is_all_games_team:
        team_history = team_df.sort_values("__date", ascending=False)
        team_stat_cols = [c for c in team_history.columns if c not in TEAM_NON_STAT_COLS]
        trow = team_history[team_stat_cols].sum()
        matches_played_team = team_history["__match_id"].nunique()
        _outcomes = team_history["Outcome"].map(outcome_label)
        wins = int((_outcomes == "Win").sum())
        draws = int((_outcomes == "Draw").sum())
        losses = int((_outcomes == "Loss").sum())
        record = f"{wins}W-{draws}D-{losses}L"
    else:
        trow_df = team_df[team_df["__match_id"] == selected_match_id]
        if trow_df.empty:
            st.info("No team data found for this match.")
            st.stop()
        trow = trow_df.iloc[0]

    # Sheet2-based team aggregation (sum of every player's stats) — used for
    # Shooting, Passing, and Tackles so those sections match the player-card
    # format and source exactly.
    if is_all_games_team:
        player_subset = combined_df
    else:
        player_subset = combined_df[combined_df["__match_id"] == selected_match_id]
    p2_stat_cols = [c for c in player_subset.columns if c not in NON_STAT_COLS]
    p2row = player_subset[p2_stat_cols].sum()

    # Sheet3-based opponent shooting aggregation.
    # In "All Games" mode we sum the opponent's shot totals across matches;
    # for a single match we use that match's Sheet3 row.
    if is_all_games_team:
        opponent_subset = opponent_df
    else:
        opponent_subset = opponent_df[opponent_df["__match_id"] == selected_match_id]

    if not opponent_subset.empty:
        opponent_shooting = opponent_subset[
            [c for c in [
                "Total Shots Opp",
                "Shots On Target Opp",
                "Shots Off Target Opp",
                "Shots Blocked Opp",
                "Inside the Box Opp",
                "Outside the Box Opp",
                "Big Chances Opp",
                "GK Saves Opp",
            ] if c in opponent_subset.columns]
        ].sum()
    else:
        opponent_shooting = pd.Series(dtype=float)

    # ----------------------------------------------------------------------------
    # Center header: logo + matchup / season info
    # ----------------------------------------------------------------------------
    if is_all_games_team:
        line1 = "All Games"
        line2 = f"{len(matches)} {scope_word}Match{'es' if len(matches) != 1 else ''}{month_suffix} · Team Review"
    else:
        line1 = selected_match_meta["matchup"]
        line2 = f'{selected_match_meta["competition"]} · Team Review'

    st.markdown(
        f"""
        <div class="center-header">
            <img src="data:image/png;base64,{LOGO_B64}">
            <p class="matchup">{line1}</p>
            <p class="team-sub">{line2}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(f'<h2 style="margin:0.3rem 0 0.2rem 0;">{TEAM_NAME}</h2>', unsafe_allow_html=True)

    if is_all_games_team:
        c1, c2, c3, c4 = st.columns(4)
        headline = [
            (c1, "Matches Played", fmt(matches_played_team)),
            (c2, "Record", record),
            (c3, "Goals Scored", fmt(trow["Goals Scored"])),
            (c4, "Goals Conceded", fmt(trow["Goals Conceded"])),
        ]
        for col, label, value in headline:
            col.markdown(
                f'<div class="headline-card"><div class="headline-value">{value}</div>'
                f'<div class="headline-label">{label}</div></div>',
                unsafe_allow_html=True,
            )
    else:
        outcome_raw = str(trow["Outcome"]).strip()
        result_label = outcome_label(outcome_raw)

        result_colors = {"Win": ORANGE, "Draw": "#9ca3af", "Loss": "#ef4444"}
        result_color = result_colors.get(result_label, ORANGE)

        matchup_str = selected_match_meta["matchup"]
        team_left, team_right = [t.strip() for t in matchup_str.split(" vs ")]
        if team_left == TEAM_NAME:
            left_goals, right_goals = trow["Goals Scored"], trow["Goals Conceded"]
        else:
            left_goals, right_goals = trow["Goals Conceded"], trow["Goals Scored"]

        st.markdown(
            f"""
            <div style="background-color:{CARD}; border:1px solid #2a2a2a;
                        border-left:4px solid {result_color}; border-radius:10px;
                        padding:1.2rem; text-align:center; margin-bottom:1rem;">
                <div style="font-size:1.6rem; font-weight:800; color:#e5e5e5;">
                    {team_left} <span style="color:{result_color};">{fmt(left_goals)}</span>
                    &nbsp;-&nbsp;
                    <span style="color:{result_color};">{fmt(right_goals)}</span> {team_right}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ----------------------------------------------------------------------------
    # Match-by-match breakdown (All Games mode only)
    # ----------------------------------------------------------------------------
    if is_all_games_team:
        st.markdown('<div class="section-title">📅 Match-by-Match</div>', unsafe_allow_html=True)
        team_breakdown = pd.DataFrame({
            "Date": team_history["__date"].dt.strftime("%d %b %Y"),
            "Match": team_history["__matchup"],
            "Competition": team_history["Competition"],
            "Result": team_history["Outcome"].map(outcome_label),
            "GF": team_history["Goals Scored"].astype(int),
            "GA": team_history["Goals Conceded"].astype(int),
        })
        html_table(team_breakdown)

    # Matches on this page; if none has video there are no event stats at all.
    _page_ids = list(team_history["__match_id"].unique()) if is_all_games_team else [selected_match_id]
    team_no_video = all(i in NO_EVENT_IDS for i in _page_ids)
    if is_all_games_team and not team_no_video:
        _cap = no_video_caption(_page_ids, MATCH_SHORT)
        if _cap:
            st.caption(_cap)

    if team_no_video:
        # No event stats here: only what is known without video.
        st.info(NO_VIDEO_NOTE_ALL if is_all_games_team and len(_page_ids) > 1 else NO_VIDEO_NOTE)
        st.markdown('<div class="section-title">🛡️ Discipline</div>', unsafe_allow_html=True)
        stat_table([
            ("Yellow Cards", fmt(trow["Yellow Cards"])),
            ("Red Cards", fmt(trow["Red Cards"])),
        ])
    else:
        # ----------------------------------------------------------------------------
        # Shooting comparison — our shooting vs opponent shooting from Sheet3
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🎯 Shooting</div>', unsafe_allow_html=True)

        team_total_shots = (
            p2row["INSIDE ON TARGET"] + p2row["INSIDE OFF TARGET"] + p2row["INSIDE BLOCKED"]
            + p2row["OUTSIDE ON TARGET"] + p2row["OUTSIDE OFF TARGET"] + p2row["OUTSIDE BLOCKED"]
        )
        team_total_shots_on_target = p2row["INSIDE ON TARGET"] + p2row["OUTSIDE ON TARGET"]
        team_total_shots_off_target = p2row["INSIDE OFF TARGET"] + p2row["OUTSIDE OFF TARGET"]
        team_total_shots_blocked = p2row["INSIDE BLOCKED"] + p2row["OUTSIDE BLOCKED"]
        team_inside_box = p2row["INSIDE ON TARGET"] + p2row["INSIDE OFF TARGET"] + p2row["INSIDE BLOCKED"]
        team_outside_box = p2row["OUTSIDE ON TARGET"] + p2row["OUTSIDE OFF TARGET"] + p2row["OUTSIDE BLOCKED"]
        team_big_chances = p2row["BIG CHANCES SCORED"] + p2row["BIG CHANCES MISSED"]
        team_gk_saves = p2row["SAVES INSIDE THE BOX"] + p2row["SAVES OUTSIDE THE BOX"]

        opp_total_shots = opponent_shooting.get("Total Shots Opp", 0)
        opp_on_target = opponent_shooting.get("Shots On Target Opp", 0)
        opp_off_target = opponent_shooting.get("Shots Off Target Opp", 0)
        opp_blocked = opponent_shooting.get("Shots Blocked Opp", 0)
        opp_inside_box = opponent_shooting.get("Inside the Box Opp", 0)
        opp_outside_box = opponent_shooting.get("Outside the Box Opp", 0)
        opp_big_chances = opponent_shooting.get("Big Chances Opp", 0)
        opp_gk_saves = opponent_shooting.get("GK Saves Opp", 0)

        opponent_label = selected_match_meta["opponent"] if not is_all_games_team else "Opponents"

        # Contextual colors: whoever leads a given stat is highlighted (orange for
        # us, red for the opponent); the trailing side stays plain; a tie keeps
        # both neutral.
        LEAD_US = ORANGE
        LEAD_OPP = "#ef4444"
        TIE = "#9ca3af"

        def comparison_row(label, us_val, opp_val):
            if us_val > opp_val:
                us_style = f'font-weight:700; color:{LEAD_US};'
                opp_style = 'color:#e5e5e5;'
            elif opp_val > us_val:
                us_style = 'color:#e5e5e5;'
                opp_style = f'font-weight:700; color:{LEAD_OPP};'
            else:
                us_style = opp_style = f'color:{TIE};'

            return (
                f'<tr><td>{label}</td>'
                f'<td style="{us_style}">{fmt(us_val)}</td>'
                f'<td style="{opp_style}">{fmt(opp_val)}</td></tr>'
            )

        rows_html = "".join([
            comparison_row("Total Shots", team_total_shots, opp_total_shots),
            comparison_row("Shots On Target", team_total_shots_on_target, opp_on_target),
            comparison_row("Shots Off Target", team_total_shots_off_target, opp_off_target),
            comparison_row("Shots Blocked", team_total_shots_blocked, opp_blocked),
            comparison_row("Inside the Box", team_inside_box, opp_inside_box),
            comparison_row("Outside the Box", team_outside_box, opp_outside_box),
            comparison_row("Big Chances", team_big_chances, opp_big_chances),
            comparison_row("GK Saves", team_gk_saves, opp_gk_saves),
        ])

        st.markdown(
            f'<table class="compare-table"><tr><th></th><th>{TEAM_NAME}</th><th>{opponent_label}</th></tr>{rows_html}</table>',
            unsafe_allow_html=True,
        )

        # Keep the detailed MPAM FC shooting breakdown below the comparison.
        shoot_col1, shoot_col2 = st.columns(2)
        with shoot_col1:
            st.markdown(f"**{TEAM_NAME} — Inside the Box**")
            stat_table([
                ("Shots On Target", fmt(p2row["INSIDE ON TARGET"])),
                ("Shots Off Target", fmt(p2row["INSIDE OFF TARGET"])),
                ("Shots Blocked", fmt(p2row["INSIDE BLOCKED"])),
            ])
        with shoot_col2:
            st.markdown(f"**{TEAM_NAME} — Outside the Box**")
            stat_table([
                ("Shots On Target", fmt(p2row["OUTSIDE ON TARGET"])),
                ("Shots Off Target", fmt(p2row["OUTSIDE OFF TARGET"])),
                ("Shots Blocked", fmt(p2row["OUTSIDE BLOCKED"])),
            ])

        st.markdown(f"**{TEAM_NAME} — Big Chances**")
        team_big_chance_rows = [
            ("Big Chances Scored", fmt(p2row["BIG CHANCES SCORED"])),
            ("Big Chances Missed", fmt(p2row["BIG CHANCES MISSED"])),
        ]
        if p2row["PENALTY SCORED"] > 0:
            team_big_chance_rows.append(("Penalty Scored", fmt(p2row["PENALTY SCORED"])))
        if p2row["PENALTY MISSED"] > 0:
            team_big_chance_rows.append(("Penalty Missed", fmt(p2row["PENALTY MISSED"])))
        stat_table(team_big_chance_rows)

        # ----------------------------------------------------------------------------
        # Duels
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🥊 Duels</div>', unsafe_allow_html=True)
        team_total_duels_won = trow["Offensive Duels Won"] + trow["Defensive Duels Won"] + trow["Aerial Duels Won"]
        team_total_duels = trow["Total Offensive Duels"] + trow["Total Defensive Duels"] + trow["Total Aerial Duels"]

        def duel_row(label, won, total):
            if total > 0:
                win_pct = int(round_half_up(won / total * 100))
                pct_text = f"{win_pct}%"
                color = ORANGE if win_pct > 50 else "#ef4444" if win_pct < 50 else "#9ca3af"
            else:
                pct_text = "—"
                color = "#9ca3af"
            return (
                f'<tr><td class="label">{label}</td>'
                f'<td class="value" style="color:{color};">{fmt(won)} / {fmt(total)} won ({pct_text})</td></tr>'
            )

        duel_rows_html = "".join([
            duel_row("Offensive Duels", trow["Offensive Duels Won"], trow["Total Offensive Duels"]),
            duel_row("Defensive Duels", trow["Defensive Duels Won"], trow["Total Defensive Duels"]),
            duel_row("Aerial Duels", trow["Aerial Duels Won"], trow["Total Aerial Duels"]),
            duel_row("Total Duels", team_total_duels_won, team_total_duels),
        ])
        st.markdown(f'<table class="stat-table">{duel_rows_html}</table>', unsafe_allow_html=True)

        # ----------------------------------------------------------------------------
        # Passing (from Sheet2, summed across all players — same format as player cards)
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🔄 Passing</div>', unsafe_allow_html=True)
        team_total_passes = p2row["PASSES OWN HALF"] + p2row["PASSES OPPS HALF"]
        team_total_accurate_passes = p2row["ACCURATE PASSES"]
        team_own_half_accurate_passes = team_total_accurate_passes - p2row["OPPS HALF ACCURATE PASSES"]
        pass_col1, pass_col2 = st.columns(2)
        with pass_col1:
            stat_table([
                ("Total Passes", f'{fmt(team_total_accurate_passes)} / {fmt(team_total_passes)} accurate ({pct(team_total_accurate_passes, team_total_passes)})'),
                ("Passes — Own Half", f'{fmt(team_own_half_accurate_passes)} / {fmt(p2row["PASSES OWN HALF"])} accurate ({pct(team_own_half_accurate_passes, p2row["PASSES OWN HALF"])})'),
                ("Passes — Opponent's Half", f'{fmt(p2row["OPPS HALF ACCURATE PASSES"])} / {fmt(p2row["PASSES OPPS HALF"])} accurate ({pct(p2row["OPPS HALF ACCURATE PASSES"], p2row["PASSES OPPS HALF"])})'),
            ])
        with pass_col2:
            stat_table([
                ("Progressive Passes", f'{fmt(p2row["ACCURATE PROGRESSIVE PASSES"])} / {fmt(p2row["PROGRESSIVE PASSES"])} accurate ({pct(p2row["ACCURATE PROGRESSIVE PASSES"], p2row["PROGRESSIVE PASSES"])})'),
                ("Crosses", f'{fmt(p2row["ACCURATE CROSSES"])} / {fmt(p2row["CROSSES"])} accurate ({pct(p2row["ACCURATE CROSSES"], p2row["CROSSES"])})'),
                ("Long Balls", f'{fmt(p2row["SUCCESSFUL LONG BALLS"])} / {fmt(p2row["TOTAL LONG BALLS"])} successful ({pct(p2row["SUCCESSFUL LONG BALLS"], p2row["TOTAL LONG BALLS"])})'),
            ])

        # ----------------------------------------------------------------------------
        # Creativity
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">✨ Creativity</div>', unsafe_allow_html=True)
        stat_table([
            ("Big Chances Created", fmt(trow["Created"])),
            ("Key Passes", fmt(p2row["KEY PASSES"])),
        ])

        # ----------------------------------------------------------------------------
        # Possession
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">⚠️ Possession Lost & Recovered</div>', unsafe_allow_html=True)
        total_possession_lost_team = (
            trow["Possession Lost Own Half"]
            + trow["Possession Lost Own Half led to a shot"]
            + trow["Possession Lost Opps Half"]
            + trow["Possession Lost Opps Half led to a shot"]
        )
        total_ball_recovery_team = (
            trow["Ball Recoveries Own Half"]
            + trow["Ball Recoveries Own Half led to a shot"]
            + trow["Ball Recoveries Opps Half"]
            + trow["Ball Recoveries Opps Half led to a shot"]
        )
        poss_col1, poss_col2 = st.columns(2)
        with poss_col1:
            stat_table([
                ("Total Possessions Lost", fmt(total_possession_lost_team)),
                ("Possession Lost — Own Half", fmt(trow["Possession Lost Own Half"])),
                ("Possession Lost — Own Half Led to a Shot", fmt(trow["Possession Lost Own Half led to a shot"])),
                ("Possession Lost — Opponent's Half", fmt(trow["Possession Lost Opps Half"])),
                ("Possession Lost — Opponent's Half Led to a Shot", fmt(trow["Possession Lost Opps Half led to a shot"])),
            ])
        with poss_col2:
            stat_table([
                ("Total Ball Recoveries", fmt(total_ball_recovery_team)),
                ("Ball Recovery — Own Half", fmt(trow["Ball Recoveries Own Half"])),
                ("Ball Recovery — Own Half Led to a Shot", fmt(trow["Ball Recoveries Own Half led to a shot"])),
                ("Ball Recovery — Opponent's Half", fmt(trow["Ball Recoveries Opps Half"])),
                ("Ball Recovery — Opponent's Half Led to a Shot", fmt(trow["Ball Recoveries Opps Half led to a shot"])),
            ])

        # ----------------------------------------------------------------------------
        # Defensive & Discipline
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🛡️ Defensive & Discipline</div>', unsafe_allow_html=True)
        def_col1, def_col2 = st.columns(2)
        with def_col1:
            stat_table([
                ("Tackles", f'{fmt(p2row["TACKLES WON"])} won / {fmt(p2row["TACKLES LOST"])} lost'),
                ("Fouls Won", fmt(trow["Fouls Won"])),
                ("Fouls Committed", fmt(trow["Fouls Commited"])),
            ])
        with def_col2:
            stat_table([
                ("Yellow Cards", fmt(trow["Yellow Cards"])),
                ("Red Cards", fmt(trow["Red Cards"])),
            ])

        # ----------------------------------------------------------------------------
        # Set Pieces (corners + long-ball free-kick chances — team-only, no player equivalent)
        # ----------------------------------------------------------------------------
        st.markdown('<div class="section-title">🚩 Set Pieces</div>', unsafe_allow_html=True)
        st.caption("Free kicks here are long-ball delivery chances near the box, treated like corners — not the team's total fouls for the match (see Defensive & Discipline for that).")
        sp_col1, sp_col2 = st.columns(2)
        with sp_col1:
            st.markdown("**For**")
            stat_table([
                ("Corners", fmt(trow["Corners"])),
                ("Corners → Attempt", fmt(trow["Corners led to an attempt"])),
                ("Corners → Goal", fmt(trow["Corners led to goal"])),
                ("Long-Ball Free Kicks", fmt(trow["Fouls for"])),
                ("Free Kicks → Attempt", fmt(trow["Fouls led to an attempt"])),
                ("Free Kicks → Goal", fmt(trow["Fouls led to goal"])),
            ])
        with sp_col2:
            st.markdown("**Against**")
            stat_table([
                ("Corners", fmt(trow["Opps Corners"])),
                ("Corners → Attempt", fmt(trow["Opps Corners led to an attempt"])),
                ("Corners → Goal", fmt(trow["Opps Corners led to goal"])),
                ("Long-Ball Free Kicks", fmt(trow["Fouls Against"])),
                ("Free Kicks → Attempt", fmt(trow["Opps Fouls led to an attempt"])),
                ("Free Kicks → Goal", fmt(trow["Opps Fouls led to goal"])),
            ])

    # ----------------------------------------------------------------------------
    # GPS Metrics
    # ----------------------------------------------------------------------------
    st.markdown('<div class="section-title">🏃 GPS Metrics</div>', unsafe_allow_html=True)
    if gps_match_totals.empty:
        st.caption("No GPS data available.")
    elif not is_all_games_team:
        if selected_match_id not in gps_match_totals.index:
            st.caption("No GPS data available.")
        else:
            this = gps_match_totals.loc[selected_match_id]
            others = gps_match_totals.drop(index=selected_match_id)
            with_avg = len(others) >= GPS_MIN_OTHER_MATCHES
            fastest_text = (
                f'⚡ {this["Top Speed Player"]} · {fmt_kmh(this["Top Speed"])} km/h'
                if this["Top Speed Player"] else "—"
            )
            gps_compare_table([
                ("Total Distance (meters)", this["Total Distance"], others["Total Distance"].mean(), fmt_m),
                ("Total Dist. Speed 20→25 (km/h)", this["Total Dist Speed"], others["Total Dist Speed"].mean(), fmt_m),
                ("Average Max Speed (km/h)", this["Avg Max Speed"], others["Avg Max Speed"].mean(), fmt_kmh),
                ("Fastest Player", fastest_text, None, str, False),
            ], with_avg=with_avg)
    else:
        n_gps = len(gps_match_totals)
        top_val = gps_match_totals["Top Speed"].max()
        top_name = ""
        if gps_match_totals["Top Speed"].notna().any():
            top_name = gps_match_totals.loc[gps_match_totals["Top Speed"].idxmax(), "Top Speed Player"]
        stat_table([
            ("Avg Total Distance per Match (meters)", fmt_m(gps_match_totals["Total Distance"].mean())),
            ("Avg Total Dist. Speed 20→25 per Match (km/h)", fmt_m(gps_match_totals["Total Dist Speed"].mean())),
            ("Average Max Speed (km/h)", fmt_kmh(gps_match_totals["Avg Max Speed"].mean())),
            ("Fastest Player of the Season", f"⚡ {top_name} · {fmt_kmh(top_val)} km/h" if top_name else "—"),
        ])
        hist = gps_match_totals.sort_values("__date", ascending=False)
        html_table(
            pd.DataFrame({
                "Match": hist["__matchup"],
                "Total Distance (m)": hist["Total Distance"].map(fmt_m),
                "Dist. 20→25 (m)": hist["Total Dist Speed"].map(fmt_m),
                "Avg Max Speed": hist["Avg Max Speed"].map(fmt_kmh),
            }).reset_index(drop=True)
        )
        st.caption(f"Based on {n_gps} match{'es' if n_gps != 1 else ''} with GPS data.")

    st.markdown("---")
    st.caption("MPAM FC · Team Review Dashboard")
