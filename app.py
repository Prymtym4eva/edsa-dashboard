"""
EDSA Customer Meter Installations Dashboard
============================================
Real-time Streamlit dashboard pulling live data from ODK Central (OData API).
Designed for the Electricity Distribution & Supply Authority, Sierra Leone.
"""

import streamlit as st
import pandas as pd
import numpy as np
import requests
import json
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta, date
import time
import folium
from folium.plugins import MarkerCluster, HeatMap, Fullscreen, LocateControl
from streamlit_folium import st_folium

# ═══════════════════════════════════════════════════════════════════════════════
#  PAGE CONFIG
# ═══════════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="EDSA Meter Dashboard - Sierra Leone",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════════════════════
#  CUSTOM CSS
# ═══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
/* ── KPI metric cards ── */
div[data-testid="stMetric"] {
    background: linear-gradient(135deg, #003566 0%, #001D3D 100%);
    padding: 15px 18px;
    border-radius: 10px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
}
div[data-testid="stMetric"] label {
    color: #90CAF9 !important;
    font-weight: 500 !important;
    font-size: 0.82rem !important;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: #FFFFFF !important;
    font-size: 1.7rem !important;
    font-weight: 700 !important;
}
div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
    color: #81C784 !important;
}

/* ── Sidebar ── */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #001D3D 0%, #003566 50%, #001D3D 100%);
}
section[data-testid="stSidebar"] * {
    color: #E0E0E0 !important;
}
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 {
    color: #FFD60A !important;
}
section[data-testid="stSidebar"] .stMultiSelect > label,
section[data-testid="stSidebar"] .stSelectbox > label,
section[data-testid="stSidebar"] .stDateInput > label {
    color: #90CAF9 !important;
    font-weight: 600 !important;
}

/* ── Header banner ── */
.edsa-banner {
    background: linear-gradient(135deg, #001D3D 0%, #003566 60%, #0353A4 100%);
    padding: 22px 30px;
    border-radius: 12px;
    color: white;
    margin-bottom: 16px;
    box-shadow: 0 4px 16px rgba(0,0,0,0.18);
}
.edsa-banner h1 { margin: 0; font-size: 1.6rem; font-weight: 700; }
.edsa-banner p  { margin: 4px 0 0 0; opacity: 0.8; font-size: 0.92rem; }

/* ── Refresh bar ── */
.refresh-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    background: #F1F3F5;
    padding: 6px 14px;
    border-radius: 8px;
    font-size: 0.78rem;
    color: #495057;
    margin-bottom: 12px;
}

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] {
    padding: 8px 18px;
    border-radius: 8px 8px 0 0;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
#  ODK CHOICE -> LABEL LOOKUP TABLE  (built from the XLSForm)
# ═══════════════════════════════════════════════════════════════════════════════
LABEL = {
    # Meter Type
    "single_phase": "SINGLE PHASE",
    "three_phase": "THREE PHASE",
    # Meter Make
    "undefined": "UNDEFINED", "sagemcon": "SAGEMCON", "conlog": "CONLOG",
    "holley": "HOLLEY", "apator": "APATOR", "clou": "CLOU",
    "shenzen_haoningda": "SHENZEN HAONINGDA", "ningxia": "NINGXIA",
    "itron": "ITRON", "momas": "MOMAS", "wasion": "WASION",
    # Gender
    "male": "Male", "female": "Female",
    # Tariff
    "t1": "T1", "t2": "T2", "t3": "T3", "t4": "T4",
    "t5": "T5", "t6": "T6", "t7": "T7",
    # Meter Size
    "20_80_amps": "20-80 Amps", "20_100_amps": "20-100 Amps",
    # Connected Phase
    "a": "A", "b": "B", "c": "C", "abc_phase": "A B C Phase",
    # Primary Substation
    "jui_primary_substation": "Jui Primary Substation",
    "waterloo_primary_substation": "Waterloo Primary Substation",
    "moyamba": "Moyamba",
    # Primary Feeder
    "devil_hole_feeder": "Devil Hole Feeder",
    "rokel_feeder": "Rokel Feeder",
    "wellington_feeder": "Wellington Feeder",
    "grafton_motheim_feeder": "Grafton/Motheim Feeder",
    "tombo_feeder": "Tombo Feeder",
    "newton_feeder": "Newton Feeder",
    "camp_junction_5_5_feeder": "Camp Junction/5-5 Feeder",
    "deep_eye_water": "Deep Eye Water Feeder",
    "salina": "Salina",
    "senbenhun_road": "Senbenhun Road",
    "reservation": "Reservation",
    "kengibomeh_street_feeder": "Kengibomeh Street Feeder",
    # Secondary Substations (all 100+ choices from the sss list)
    "unknown": "Unknown / Other",
    "makeni_road": "Makeni Road", "y_junction": "Y Junction",
    "soldier_camp": "Soldier Camp", "a_junction": "A Junction",
    "gaindama_road": "Gaindama Road", "kondebotihun_road": "Kondebotihun Road",
    "cse_taninhun_junction": "CSE Taninhun Junction",
    "back_of_government_hospital": "Back of Govt Hospital",
    "main_junction": "Main Junction", "parishall_hall": "Parishall Hall",
    "new_london_water_tank": "New London Water Tank",
    "congowo_road": "Congowo Road", "new_york_junction": "New York Junction",
    "police_station": "Police Station", "maada_hagba_road": "Maada Hagba Road",
    "emmanuel_alie_drive": "Emmanuel Alie Drive",
    "kengibomeh_street": "Kengibomeh Street",
    "hasting_airfield_1": "Hasting Airfield 1",
    "hasting_airfield_2": "Hasting Airfield 2",
    "samson_newsite": "Samson Newsite",
    "pantap_water_hasting": "Pantap Water Hasting",
    "dafo_hasting": "Dafo Hasting", "rogbangba_2": "Rogbangba 2",
    "pmtc_3_upper_new_york": "PMTC 3 Upper New York",
    "pmtc_2_upper_new_york": "PMTC 2 Upper New York",
    "lower_new_york": "Lower New York",
    "upper_yams_farm": "Upper Yams Farm",
    "yarms_farm_old_railway_line": "Yarms Farm Old Railway Line",
    "rokel_poyo_bar": "Rokel Poyo Bar",
    "rokel_upper_container": "Rokel Upper Container",
    "maroute_road_limba_line": "Maroute Road Limba Line",
    "maroute_village": "Maroute Village",
    "john_thorpe_rokel": "John Thorpe Rokel",
    "kondoloh_rokel": "Kondoloh Rokel",
    "bomp_rocome_rokel": "Bomp Rocome Rokel",
    "ya_umu_street_rokel": "Ya Umu Street Rokel",
    "sima_town_rokel": "Sima Town Rokel",
    "sima_town_mansaray_step": "Sima Town Mansaray Step",
    "benguema_barracks_2": "Benguema Barracks 2",
    "viascity_junction": "Viascity Junction",
    "samuel_town_1": "Samuel Town 1", "samuel_town_2": "Samuel Town 2",
    "matindi_1": "Matindi 1", "matindi_2": "Matindi 2",
    "kosso_town": "Kosso Town", "madina_town": "Madina Town",
    "grassfield_": "Grassfield", "tombo_fuel_station": "Tombo Fuel Station",
    "corner_kick": "Corner Kick", "banga_farm": "Banga Farm",
    "morabi_1_": "Morabi 1", "camp_junction": "Camp Junction",
    "sierra_star": "Sierra Star", "morabi_2": "Morabi 2",
    "joe_town": "Joe Town", "kissy_town_airfield": "Kissy Town Airfield",
    "lovers_corner": "Lovers Corner", "liberia_camp": "Liberia Camp",
    "mercy_ship_1": "Mercy Ship 1", "mercy_ship_2": "Mercy Ship 2",
    "obasanjo_school": "Obasanjo School",
    "bah_drive_newton": "Bah Drive Newton",
    "kamara_lane": "Kamara Lane",
    "kamara_lane_junction": "Kamara Lane Junction",
    "fullah_town_junction": "Fullah Town Junction",
    "mission_street": "Mission Street",
    "fullah_town_field": "Fullah Town Field",
    "bishop_lane": "Bishop Lane", "grassfield_1": "Grassfield",
    "monkey_bush_1": "Monkey Bush 1", "monkey_bush_2": "Monkey Bush 2",
    "fatrahman/sankoh": "Fatrahman/Sankoh",
    "water_street,_waterloo": "Water Street Waterloo",
    "tengbeh_town,_waterloo": "Tengbeh Town Waterloo",
    "city_of_light": "City of Light",
    "campbell_town_1": "Campbell Town 1",
    "campbell_town_2": "Campbell Town 2",
    "kankalay_school": "Kankalay School", "cole_street": "Cole Street",
    "mabureh": "Mabureh",
    "blue_gate,_cole_town": "Blue Gate Cole Town",
    "bollima_1": "Bollima 1", "bollima_2": "Bollima 2",
    "5-5_market": "5-5 Market", "kpm_school": "KPM School",
    "mango_farm": "Mango Farm", "small_country": "Small Country",
    "fortune_lane": "Fortune Lane", "abb_line": "ABB Line",
    "wterloo_council": "Waterloo Council",
    "findley_street": "Findley Street", "ebo_town": "Ebo Town",
    "fire_mambo_1": "Fire Mambo 1", "fire_mambo_2": "Fire Mambo 2",
    "new_apostolic": "New Apostolic",
    "white_stone_wharf": "White Stone Wharf",
    "np,_white_stone": "NP White Stone",
    "deep_eye_water_junction": "Deep Eye Water Junction",
    "cemetry_road": "Cemetry Road", "cole_lane": "Cole Lane",
    "besberry_road": "Besberry Road", "loko_town": "Loko Town",
    "africell_pole": "Africell Pole", "upper_quarry": "Upper Quarry",
    "bah_drive,_deep_eye_water": "Bah Drive Deep Eye Water",
    "upper_bah_drive,_deep_eye_water": "Upper Bah Drive Deep Eye Water",
}


def lbl(raw_value):
    """Map an ODK choice name -> human-readable label (pass-through if unknown)."""
    if pd.isna(raw_value) or raw_value is None:
        return None
    s = str(raw_value).strip()
    if not s or s.lower() == "nan":
        return None
    return LABEL.get(s, s.replace("_", " ").title())


# ═══════════════════════════════════════════════════════════════════════════════
#  ODK CENTRAL API LAYER
# ═══════════════════════════════════════════════════════════════════════════════

def _cfg():
    """Read ODK Central config from Streamlit secrets."""
    return {
        "url": st.secrets["ODK_CENTRAL_URL"].rstrip("/"),
        "pid": st.secrets["ODK_PROJECT_ID"],
        "fid": st.secrets["ODK_FORM_ID"],
        "email": st.secrets["ODK_EMAIL"],
        "pw": st.secrets["ODK_PASSWORD"],
    }


@st.cache_data(ttl=120, show_spinner=False)
def _get_token(_url, _email, _pw):
    """Authenticate and return a Bearer token."""
    r = requests.post(
        f"{_url}/v1/sessions",
        json={"email": _email, "password": _pw},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["token"]


@st.cache_data(ttl=90, show_spinner="Fetching live data from ODK Central...")
def fetch_all_submissions(_cache_buster=None):
    """
    Pull every submission via the OData JSON endpoint with pagination.
    Uses $wkt=true so geopoints come back as 'POINT (lon lat [alt])'.
    """
    c = _cfg()
    token = _get_token(c["url"], c["email"], c["pw"])
    headers = {"Authorization": f"Bearer {token}"}
    base = f"{c['url']}/v1/projects/{c['pid']}/forms/{c['fid']}.svc/Submissions"

    rows, skip, page = [], 0, 1000
    while True:
        r = requests.get(
            base,
            headers=headers,
            params={"$top": page, "$skip": skip, "$count": "true", "$wkt": "true"},
            timeout=120,
        )
        r.raise_for_status()
        body = r.json()
        batch = body.get("value", [])
        if not batch:
            break
        rows.extend(batch)
        total = body.get("@odata.count", len(rows))
        if len(rows) >= total:
            break
        next_link = body.get("@odata.nextLink")
        if next_link:
            skip = len(rows)
        else:
            skip += page
    return rows


# ═══════════════════════════════════════════════════════════════════════════════
#  DATA PARSING & CLEANING
# ═══════════════════════════════════════════════════════════════════════════════

# OData nests fields under their XLSForm group names.
# After pd.json_normalize(sep="_") the columns look like:
#   customer_info_grp_name_of_customer
#   meter_info_group_meter_type
#   attachment_grp_location
#   __system_submissionDate
# We strip these prefixes for convenience.

_GROUP_PREFIXES = [
    "customer_info_grp_",
    "meter_info_group_",
    "attachment_grp_",
    "__system_",
    "meta_",
]


def _clean_col(c):
    for pfx in _GROUP_PREFIXES:
        if c.startswith(pfx):
            return c[len(pfx):]
    return c


def parse_submissions(raw):
    """Turn raw OData JSON list -> a clean, labelled DataFrame."""
    if not raw:
        return pd.DataFrame()

    df = pd.json_normalize(raw, sep="_")
    df.rename(columns={c: _clean_col(c) for c in df.columns}, inplace=True)

    # ── Parse WKT geopoint -> lat / lon ──
    if "location" in df.columns:
        def _parse_wkt(v):
            try:
                if isinstance(v, str) and v.upper().startswith("POINT"):
                    parts = v.split("(")[1].split(")")[0].strip().split()
                    return float(parts[1]), float(parts[0])  # lat, lon
                if isinstance(v, dict):
                    coords = v.get("coordinates", [])
                    if len(coords) >= 2:
                        return float(coords[1]), float(coords[0])
            except Exception:
                pass
            return np.nan, np.nan

        parsed = df["location"].apply(_parse_wkt)
        df["latitude"] = parsed.apply(lambda x: x[0])
        df["longitude"] = parsed.apply(lambda x: x[1])

    # ── Submission datetime ──
    for col_candidate in ["submissionDate", "submission_date", "createdAt"]:
        if col_candidate in df.columns:
            df["submission_dt"] = pd.to_datetime(df[col_candidate], errors="coerce", utc=True)
            break
    else:
        df["submission_dt"] = pd.NaT
    df["submission_date"] = df["submission_dt"].dt.date

    # ── Apply human-readable labels to coded fields ──
    label_cols = [
        "meter_type", "meter_make", "sex", "tarrif", "size_of_meter",
        "connected_phase", "primary_substation", "primary_feeder",
        "seconday_substation_name",
    ]
    for col in label_cols:
        if col in df.columns:
            df[col] = df[col].apply(lbl)

    # ── Build unified secondary substation (handles "Unknown / Other") ──
    if "seconday_substation_name" in df.columns:
        df["sec_substation"] = df["seconday_substation_name"]
        if "other_secondary_susbtation" in df.columns:
            unknown_mask = (
                df["seconday_substation_name"].isna()
                | df["seconday_substation_name"].isin(["Unknown / Other", "unknown", ""])
            )
            df.loc[unknown_mask, "sec_substation"] = (
                df.loc[unknown_mask, "other_secondary_susbtation"]
                .apply(lambda v: str(v).strip().title() if pd.notna(v) and str(v).strip() else "Unknown")
            )
    else:
        df["sec_substation"] = None

    # ── secondary_feeder_name is free-text -> clean it ──
    if "secondary_feeder_name" in df.columns:
        df["lv_feeder"] = (
            df["secondary_feeder_name"]
            .apply(lambda v: str(v).strip().title() if pd.notna(v) and str(v).strip() not in ("", "nan", "None") else None)
        )
    else:
        df["lv_feeder"] = None

    return df


# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR: REFRESH CONTROLS
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("## ⚡ EDSA Dashboard")
    st.caption("Customer Meter Installations\nSierra Leone")
    st.divider()

    auto_refresh = st.toggle("🔄 Auto-refresh", value=False, help="Automatically pull new data")
    refresh_sec = st.select_slider(
        "Interval",
        options=[30, 60, 120, 300],
        value=60,
        format_func=lambda s: f"{s}s" if s < 60 else f"{s // 60} min",
    )
    if st.button("⟳  Refresh Now", use_container_width=True, type="primary"):
        st.cache_data.clear()
        st.rerun()

    st.divider()


# ═══════════════════════════════════════════════════════════════════════════════
#  LOAD DATA
# ═══════════════════════════════════════════════════════════════════════════════

try:
    buster = str(int(time.time() // 90))
    raw = fetch_all_submissions(_cache_buster=buster)
    df_all = parse_submissions(raw)
except Exception as exc:
    st.markdown(
        '<div class="edsa-banner"><h1>⚡ EDSA Meter Dashboard</h1>'
        "<p>Could not connect to ODK Central</p></div>",
        unsafe_allow_html=True,
    )
    st.error(f"**Connection error:** {exc}")
    st.info(
        "Ensure your ODK Central credentials are set in **`.streamlit/secrets.toml`** "
        "(local) or in **Streamlit Cloud -> App Settings -> Secrets**."
    )
    st.code(
        'ODK_CENTRAL_URL = "https://edsagis.com"\n'
        'ODK_PROJECT_ID  = "1"\n'
        'ODK_FORM_ID     = "customer"\n'
        'ODK_EMAIL       = "you@example.com"\n'
        'ODK_PASSWORD    = "your-password"',
        language="toml",
    )
    st.stop()

if df_all.empty:
    st.warning("No submissions found yet. Start collecting data in ODK Collect!")
    st.stop()


# ═══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR: CASCADING FILTERS
# ═══════════════════════════════════════════════════════════════════════════════

with st.sidebar:
    st.markdown("### 🔍 Filters")

    # 1. Meter Type
    opts_mtype = sorted(df_all["meter_type"].dropna().unique()) if "meter_type" in df_all.columns else []
    sel_mtype = st.multiselect("Meter Type", opts_mtype, default=opts_mtype, key="f_mt")

    # 2. Meter Make
    opts_mmake = sorted(df_all["meter_make"].dropna().unique()) if "meter_make" in df_all.columns else []
    sel_mmake = st.multiselect("Meter Make", opts_mmake, default=opts_mmake, key="f_mm")

    # 3. Primary Substation
    opts_psub = sorted(df_all["primary_substation"].dropna().unique()) if "primary_substation" in df_all.columns else []
    sel_psub = st.multiselect("Primary Substation", opts_psub, default=opts_psub, key="f_ps")

    # 4. Primary Feeder (cascade: filtered by selected substations)
    if "primary_feeder" in df_all.columns and sel_psub:
        cascade_pf = df_all[df_all["primary_substation"].isin(sel_psub)]
        opts_pf = sorted(cascade_pf["primary_feeder"].dropna().unique())
    else:
        opts_pf = sorted(df_all["primary_feeder"].dropna().unique()) if "primary_feeder" in df_all.columns else []
    sel_pf = st.multiselect("Primary Feeder", opts_pf, default=opts_pf, key="f_pf")

    # 5. Secondary Substation (cascade from feeder)
    if sel_pf and "primary_feeder" in df_all.columns:
        cascade_ss = df_all[df_all["primary_feeder"].isin(sel_pf)]
        opts_ss = sorted(cascade_ss["sec_substation"].dropna().unique())
    else:
        opts_ss = sorted(df_all["sec_substation"].dropna().unique())
    sel_ss = st.multiselect("Secondary Substation", opts_ss, default=opts_ss, key="f_ss")

    # 6. LV Feeder Name (free text -- cascade from sec substation)
    if sel_ss:
        cascade_lv = df_all[df_all["sec_substation"].isin(sel_ss)]
        opts_lv = sorted(cascade_lv["lv_feeder"].dropna().unique())
    else:
        opts_lv = sorted(df_all["lv_feeder"].dropna().unique())
    sel_lv = st.multiselect("LV Feeder Name", opts_lv, default=opts_lv, key="f_lv")

    # 7. Date range
    st.markdown("### 📅 Date Range")
    dates_valid = df_all["submission_date"].dropna()
    if not dates_valid.empty:
        d_min, d_max = dates_valid.min(), dates_valid.max()
        sel_dates = st.date_input("Submission period", value=(d_min, d_max), min_value=d_min, max_value=d_max)
    else:
        sel_dates = None

    st.divider()
    st.caption(f"Total in database: **{len(df_all):,}** records")


# ═══════════════════════════════════════════════════════════════════════════════
#  APPLY FILTERS
# ═══════════════════════════════════════════════════════════════════════════════

df = df_all.copy()

if sel_mtype and "meter_type" in df.columns:
    df = df[df["meter_type"].isin(sel_mtype)]
if sel_mmake and "meter_make" in df.columns:
    df = df[df["meter_make"].isin(sel_mmake)]
if sel_psub and "primary_substation" in df.columns:
    df = df[df["primary_substation"].isin(sel_psub)]
if sel_pf and "primary_feeder" in df.columns:
    df = df[df["primary_feeder"].isin(sel_pf)]
if sel_ss:
    df = df[df["sec_substation"].isin(sel_ss)]
if sel_lv:
    df = df[df["lv_feeder"].isin(sel_lv)]
if sel_dates and len(sel_dates) == 2 and df["submission_date"].notna().any():
    df = df[(df["submission_date"] >= sel_dates[0]) & (df["submission_date"] <= sel_dates[1])]


# ═══════════════════════════════════════════════════════════════════════════════
#  HEADER
# ═══════════════════════════════════════════════════════════════════════════════

st.markdown(
    '<div class="edsa-banner">'
    "<h1>⚡ EDSA Customer Meter Installations Dashboard</h1>"
    "<p>Electricity Distribution &amp; Supply Authority -- Sierra Leone &nbsp;|&nbsp; "
    "Live data from ODK Central</p></div>",
    unsafe_allow_html=True,
)

now_utc = datetime.utcnow().strftime("%d %b %Y, %H:%M:%S UTC")
st.markdown(
    f'<div class="refresh-bar">'
    f"<span>🟢 Last refreshed: <b>{now_utc}</b></span>"
    f"<span>Showing <b>{len(df):,}</b> of <b>{len(df_all):,}</b> records</span>"
    f"</div>",
    unsafe_allow_html=True,
)

# ═══════════════════════════════════════════════════════════════════════════════
#  KPI ROW
# ═══════════════════════════════════════════════════════════════════════════════

today = date.today()
yesterday = today - timedelta(days=1)
week_ago = today - timedelta(days=7)

n_total = len(df)
n_today = int((df["submission_date"] == today).sum()) if df["submission_date"].notna().any() else 0
n_yesterday = int((df["submission_date"] == yesterday).sum()) if df["submission_date"].notna().any() else 0
n_week = int(((df["submission_date"] >= week_ago) & (df["submission_date"] <= today)).sum()) if df["submission_date"].notna().any() else 0
n_single = int((df["meter_type"] == "SINGLE PHASE").sum()) if "meter_type" in df.columns else 0
n_three = int((df["meter_type"] == "THREE PHASE").sum()) if "meter_type" in df.columns else 0
n_gps = int(df["latitude"].notna().sum()) if "latitude" in df.columns else 0
gps_pct = f"{n_gps / n_total * 100:.0f}%" if n_total > 0 else "0%"
n_feeders = df["primary_feeder"].nunique() if "primary_feeder" in df.columns else 0

k = st.columns(7)
k[0].metric("Total Installations", f"{n_total:,}")
k[1].metric("Today", f"{n_today:,}", delta=f"{n_today - n_yesterday:+,} vs yesterday" if n_yesterday else None)
k[2].metric("This Week", f"{n_week:,}")
k[3].metric("Single Phase", f"{n_single:,}")
k[4].metric("Three Phase", f"{n_three:,}")
k[5].metric("GPS Captured", f"{n_gps:,}", delta=gps_pct)
k[6].metric("Active Feeders", f"{n_feeders:,}")


# ═══════════════════════════════════════════════════════════════════════════════
#  TABS
# ═══════════════════════════════════════════════════════════════════════════════

tab_map, tab_charts, tab_network, tab_trends, tab_table = st.tabs([
    "🗺️  Live Map",
    "📊  Analysis",
    "🔌  Network",
    "📈  Trends",
    "📋  Data Table",
])


# ───────────────────── TAB 1: LIVE MAP ────────────────────────────────────────

with tab_map:
    map_df = df.dropna(subset=["latitude", "longitude"]).copy()

    if map_df.empty:
        st.info("No GPS coordinates in the current selection. Adjust your filters or wait for field data.")
    else:
        mc = st.columns([2, 2, 2, 2])
        with mc[0]:
            base_map = st.selectbox("Base Map", [
                "OpenStreetMap", "CartoDB Positron", "CartoDB Dark",
                "Esri Satellite", "Esri Topo",
            ], key="bm")
        with mc[1]:
            color_by = st.selectbox("Colour by", [
                "Meter Type", "Meter Make", "Primary Substation",
                "Primary Feeder", "Tariff", "Connected Phase",
            ], key="cb")
        with mc[2]:
            display_mode = st.selectbox("Display", [
                "Clustered Markers", "Individual Markers", "Heat Map",
            ], key="dm")
        with mc[3]:
            st.metric("Points on map", f"{len(map_df):,}")

        _cf_map = {
            "Meter Type": "meter_type", "Meter Make": "meter_make",
            "Primary Substation": "primary_substation",
            "Primary Feeder": "primary_feeder",
            "Tariff": "tarrif", "Connected Phase": "connected_phase",
        }
        color_col = _cf_map.get(color_by, "meter_type")
        if color_col not in map_df.columns:
            color_col = "meter_type"

        palette = [
            "#E6194B", "#3CB44B", "#4363D8", "#F58231", "#911EB4",
            "#42D4F4", "#F032E6", "#BFEF45", "#FABED4", "#469990",
            "#DCBEFF", "#9A6324", "#800000", "#AAFFC3", "#808000",
            "#FFD8B1", "#000075", "#A9A9A9",
        ]
        uniq_vals = sorted(map_df[color_col].dropna().unique())
        cmap = {v: palette[i % len(palette)] for i, v in enumerate(uniq_vals)}

        tile_cfg = {
            "OpenStreetMap": {"tiles": "OpenStreetMap"},
            "CartoDB Positron": {"tiles": "CartoDB Positron"},
            "CartoDB Dark": {"tiles": "CartoDB dark_matter"},
            "Esri Satellite": {
                "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                "attr": "Esri", "name": "Esri Satellite",
            },
            "Esri Topo": {
                "tiles": "https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
                "attr": "Esri", "name": "Esri Topo",
            },
        }

        center = [map_df["latitude"].mean(), map_df["longitude"].mean()]
        m = folium.Map(location=center, zoom_start=12, control_scale=True)
        tc = tile_cfg[base_map]
        if base_map != "OpenStreetMap":
            folium.TileLayer(**tc).add_to(m)

        Fullscreen(position="topleft").add_to(m)
        LocateControl(auto_start=False, strings={"title": "My location"}).add_to(m)

        if display_mode == "Heat Map":
            HeatMap(
                map_df[["latitude", "longitude"]].values.tolist(),
                radius=14, blur=10, max_zoom=14,
            ).add_to(m)
        else:
            group = MarkerCluster(name="Installations") if display_mode == "Clustered Markers" else folium.FeatureGroup(name="Installations")

            for _, row in map_df.iterrows():
                cat = row.get(color_col, "N/A") if color_col in map_df.columns else "N/A"
                clr = cmap.get(cat, "#808080")

                popup_html = (
                    f"<div style='min-width:220px;font-size:13px;line-height:1.5'>"
                    f"<b style='font-size:14px'>{row.get('name_of_customer','N/A')}</b><br>"
                    f"📞 {row.get('customer_telephone_number','N/A')}<br>"
                    f"📍 {row.get('address','N/A')}<hr style='margin:4px 0'>"
                    f"<b>Meter:</b> {row.get('meter_no','N/A')}<br>"
                    f"<b>Type:</b> {row.get('meter_type','N/A')}<br>"
                    f"<b>Make:</b> {row.get('meter_make','N/A')}<br>"
                    f"<b>Size:</b> {row.get('size_of_meter','N/A')}<br>"
                    f"<b>Tariff:</b> {row.get('tarrif','N/A')}<br>"
                    f"<b>Phase:</b> {row.get('connected_phase','N/A')}<br>"
                    f"<b>Load:</b> {row.get('load','N/A')} kW<hr style='margin:4px 0'>"
                    f"<b>Pri. Sub:</b> {row.get('primary_substation','N/A')}<br>"
                    f"<b>Pri. Feeder:</b> {row.get('primary_feeder','N/A')}<br>"
                    f"<b>Sec. Sub:</b> {row.get('sec_substation','N/A')}<br>"
                    f"<b>LV Feeder:</b> {row.get('lv_feeder','N/A')}<br>"
                    f"<b>Submitted:</b> {row.get('submission_date','N/A')}"
                    f"</div>"
                )

                folium.CircleMarker(
                    location=[row["latitude"], row["longitude"]],
                    radius=7,
                    color=clr,
                    fill=True, fill_color=clr, fill_opacity=0.85, weight=1.5,
                    popup=folium.Popup(popup_html, max_width=300),
                    tooltip=f"{row.get('name_of_customer','')} - {row.get('meter_no','')}",
                ).add_to(group)
            group.add_to(m)

        # Legend
        if display_mode != "Heat Map" and cmap:
            items = "".join(
                f'<span style="background:{c};width:12px;height:12px;'
                f'display:inline-block;border-radius:50%;margin-right:6px"></span>{v}<br>'
                for v, c in sorted(cmap.items())
            )
            legend = (
                '<div style="position:fixed;bottom:30px;left:30px;z-index:1000;'
                'background:white;padding:14px 18px;border-radius:10px;'
                'box-shadow:0 2px 8px rgba(0,0,0,0.25);font-size:12px;'
                f'max-height:280px;overflow-y:auto"><b>{color_by}</b><br>{items}</div>'
            )
            m.get_root().html.add_child(folium.Element(legend))

        folium.LayerControl(collapsed=False).add_to(m)
        st_folium(m, use_container_width=True, height=620, returned_objects=[])


# ───────────────────── TAB 2: ANALYSIS CHARTS ─────────────────────────────────

with tab_charts:
    r1c1, r1c2 = st.columns(2)

    with r1c1:
        if "meter_type" in df.columns:
            ct = df["meter_type"].value_counts().reset_index()
            ct.columns = ["Meter Type", "Count"]
            fig = px.pie(ct, names="Meter Type", values="Count",
                         title="Meter Type Distribution", hole=0.45,
                         color_discrete_sequence=["#003566", "#90CAF9", "#FFD60A"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360)
            st.plotly_chart(fig, use_container_width=True)

    with r1c2:
        if "meter_make" in df.columns:
            ct = df["meter_make"].value_counts().reset_index()
            ct.columns = ["Meter Make", "Count"]
            fig = px.bar(ct, y="Meter Make", x="Count", orientation="h",
                         title="Installations by Meter Make",
                         color="Count", color_continuous_scale=["#90CAF9", "#003566"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360,
                              yaxis_categoryorder="total ascending", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

    r2c1, r2c2 = st.columns(2)

    with r2c1:
        if "tarrif" in df.columns:
            ct = df["tarrif"].value_counts().reset_index()
            ct.columns = ["Tariff", "Count"]
            fig = px.bar(ct, x="Tariff", y="Count", title="Tariff Category Breakdown",
                         color="Tariff", color_discrete_sequence=px.colors.qualitative.Set2)
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with r2c2:
        if "connected_phase" in df.columns:
            ct = df["connected_phase"].value_counts().reset_index()
            ct.columns = ["Phase", "Count"]
            fig = px.pie(ct, names="Phase", values="Count",
                         title="Connected Phase Distribution", hole=0.45,
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360)
            st.plotly_chart(fig, use_container_width=True)

    r3c1, r3c2 = st.columns(2)

    with r3c1:
        if "sex" in df.columns:
            ct = df["sex"].value_counts().reset_index()
            ct.columns = ["Gender", "Count"]
            fig = px.pie(ct, names="Gender", values="Count",
                         title="Customer Gender", hole=0.45,
                         color_discrete_sequence=["#003566", "#FFB4C2"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=340)
            st.plotly_chart(fig, use_container_width=True)

    with r3c2:
        if "size_of_meter" in df.columns:
            ct = df["size_of_meter"].value_counts().reset_index()
            ct.columns = ["Meter Size", "Count"]
            fig = px.bar(ct, x="Meter Size", y="Count", title="Meter Size Distribution",
                         color="Meter Size", color_discrete_sequence=["#003566", "#90CAF9"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=340, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    # Cross-tabulation: meter make x meter type
    if "meter_make" in df.columns and "meter_type" in df.columns:
        cross = df.groupby(["meter_make", "meter_type"]).size().reset_index(name="Count")
        fig = px.bar(cross, x="meter_make", y="Count", color="meter_type",
                     title="Meter Make x Meter Type",
                     barmode="group", color_discrete_sequence=["#003566", "#FFD60A"])
        fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=380,
                          xaxis_title="Meter Make", legend_title="Meter Type")
        st.plotly_chart(fig, use_container_width=True)


# ───────────────────── TAB 3: NETWORK ─────────────────────────────────────────

with tab_network:
    st.subheader("Electrical Network Hierarchy")

    # Sunburst: Primary Sub -> Primary Feeder -> Secondary Sub
    hier_cols = ["primary_substation", "primary_feeder", "sec_substation"]
    hier_available = [c for c in hier_cols if c in df.columns]
    if len(hier_available) >= 2:
        hier_df = df.dropna(subset=hier_available[:2])
        if not hier_df.empty:
            grp = hier_df.groupby(hier_available).size().reset_index(name="Installations")
            fig = px.sunburst(
                grp, path=hier_available, values="Installations",
                title="Network Hierarchy: Substation -> Feeder -> Sec. Substation",
                color="Installations",
                color_continuous_scale=["#90CAF9", "#003566", "#001D3D"],
            )
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=550)
            st.plotly_chart(fig, use_container_width=True)

    nc1, nc2 = st.columns(2)

    with nc1:
        if "primary_substation" in df.columns:
            ct = df["primary_substation"].value_counts().reset_index()
            ct.columns = ["Primary Substation", "Count"]
            fig = px.bar(ct, x="Primary Substation", y="Count",
                         title="Installations per Primary Substation",
                         color="Primary Substation",
                         color_discrete_sequence=px.colors.qualitative.Bold)
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=400, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with nc2:
        if "primary_feeder" in df.columns:
            ct = df["primary_feeder"].value_counts().reset_index()
            ct.columns = ["Primary Feeder", "Count"]
            fig = px.bar(ct, y="Primary Feeder", x="Count", orientation="h",
                         title="Installations per Primary Feeder",
                         color="Count", color_continuous_scale=["#90CAF9", "#003566"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=400,
                              yaxis_categoryorder="total ascending", coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

    # Secondary substation top 25
    ss_ct = df["sec_substation"].value_counts().head(25).reset_index()
    ss_ct.columns = ["Secondary Substation", "Count"]
    fig = px.bar(ss_ct, y="Secondary Substation", x="Count", orientation="h",
                 title="Top 25 Secondary Substations",
                 color="Count", color_continuous_scale=["#BFEF45", "#003566"])
    fig.update_layout(
        margin=dict(t=50, b=10, l=10, r=10),
        height=max(420, len(ss_ct) * 22),
        yaxis_categoryorder="total ascending",
        coloraxis_showscale=False,
    )
    st.plotly_chart(fig, use_container_width=True)

    # LV Feeder top 25
    lv_ct = df["lv_feeder"].value_counts().head(25).reset_index()
    lv_ct.columns = ["LV Feeder", "Count"]
    fig = px.bar(lv_ct, y="LV Feeder", x="Count", orientation="h",
                 title="Top 25 LV Feeders (Secondary Feeder Names)",
                 color="Count", color_continuous_scale=["#FFD60A", "#003566"])
    fig.update_layout(
        margin=dict(t=50, b=10, l=10, r=10),
        height=max(420, len(lv_ct) * 22),
        yaxis_categoryorder="total ascending",
        coloraxis_showscale=False,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Cross-table: feeder x meter type
    if "primary_feeder" in df.columns and "meter_type" in df.columns:
        cross = df.groupby(["primary_feeder", "meter_type"]).size().reset_index(name="Count")
        fig = px.bar(cross, x="primary_feeder", y="Count", color="meter_type",
                     title="Meter Type per Primary Feeder",
                     barmode="stack", color_discrete_sequence=["#003566", "#FFD60A"])
        fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=400,
                          xaxis_title="Primary Feeder", legend_title="Meter Type",
                          xaxis_tickangle=-35)
        st.plotly_chart(fig, use_container_width=True)


# ───────────────────── TAB 4: TRENDS ──────────────────────────────────────────

with tab_trends:
    if df["submission_dt"].notna().any():
        st.subheader("Submission Trends Over Time")

        # Daily & cumulative
        daily = df.set_index("submission_dt").resample("D").size().reset_index(name="Count")
        daily.columns = ["Date", "Count"]
        daily["Cumulative"] = daily["Count"].cumsum()

        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(
            go.Bar(x=daily["Date"], y=daily["Count"], name="Daily",
                   marker_color="#003566", opacity=0.7),
            secondary_y=False,
        )
        fig.add_trace(
            go.Scatter(x=daily["Date"], y=daily["Cumulative"], name="Cumulative",
                       mode="lines", line=dict(color="#FFD60A", width=3)),
            secondary_y=True,
        )
        fig.update_layout(
            title="Daily Submissions & Cumulative Growth",
            margin=dict(t=50, b=10, l=10, r=10), height=380,
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
        )
        fig.update_yaxes(title_text="Daily Count", secondary_y=False)
        fig.update_yaxes(title_text="Cumulative", secondary_y=True)
        st.plotly_chart(fig, use_container_width=True)

        tc1, tc2 = st.columns(2)

        with tc1:
            if "meter_type" in df.columns:
                wk = df.groupby([pd.Grouper(key="submission_dt", freq="W"), "meter_type"]).size().reset_index(name="Count")
                wk.columns = ["Week", "Meter Type", "Count"]
                fig = px.bar(wk, x="Week", y="Count", color="Meter Type",
                             title="Weekly Installations by Meter Type",
                             barmode="stack", color_discrete_sequence=["#003566", "#90CAF9"])
                fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360)
                st.plotly_chart(fig, use_container_width=True)

        with tc2:
            if "primary_substation" in df.columns:
                wk = df.groupby([pd.Grouper(key="submission_dt", freq="W"), "primary_substation"]).size().reset_index(name="Count")
                wk.columns = ["Week", "Primary Substation", "Count"]
                fig = px.bar(wk, x="Week", y="Count", color="Primary Substation",
                             title="Weekly Installations by Substation",
                             barmode="stack", color_discrete_sequence=px.colors.qualitative.Bold)
                fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=360)
                st.plotly_chart(fig, use_container_width=True)

        tc3, tc4 = st.columns(2)

        with tc3:
            hour_ct = df["submission_dt"].dt.hour.value_counts().sort_index().reset_index()
            hour_ct.columns = ["Hour", "Count"]
            fig = px.bar(hour_ct, x="Hour", y="Count",
                         title="Submissions by Hour of Day",
                         color_discrete_sequence=["#003566"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=320,
                              xaxis=dict(dtick=1))
            st.plotly_chart(fig, use_container_width=True)

        with tc4:
            dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            dow_ct = df["submission_dt"].dt.day_name().value_counts().reindex(dow_order).fillna(0).reset_index()
            dow_ct.columns = ["Day", "Count"]
            fig = px.bar(dow_ct, x="Day", y="Count",
                         title="Submissions by Day of Week",
                         color_discrete_sequence=["#003566"])
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=320)
            st.plotly_chart(fig, use_container_width=True)

        # 7-day rolling average
        if len(daily) > 7:
            daily["7d_avg"] = daily["Count"].rolling(7, min_periods=1).mean()
            fig = px.area(daily, x="Date", y="7d_avg",
                          title="7-Day Rolling Average of Daily Installations",
                          color_discrete_sequence=["#003566"])
            fig.update_traces(fillcolor="rgba(0,53,102,0.15)")
            fig.update_layout(margin=dict(t=50, b=10, l=10, r=10), height=320,
                              yaxis_title="Avg daily installations")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No submission date information available to show trends.")


# ───────────────────── TAB 5: DATA TABLE ──────────────────────────────────────

with tab_table:
    st.subheader("Submission Records")

    display_cols = [c for c in [
        "name_of_customer", "sex", "address", "customer_telephone_number",
        "meter_no", "meter_type", "meter_make", "size_of_meter",
        "tarrif", "connected_phase", "load",
        "primary_substation", "primary_feeder",
        "sec_substation", "lv_feeder",
        "latitude", "longitude", "remarks", "submission_date",
    ] if c in df.columns]

    search = st.text_input("🔍  Search", placeholder="Name, meter number, address...")
    show_df = df[display_cols].copy()

    if search:
        mask = show_df.astype(str).apply(lambda c: c.str.contains(search, case=False, na=False)).any(axis=1)
        show_df = show_df[mask]

    st.dataframe(
        show_df,
        use_container_width=True,
        height=520,
        column_config={
            "submission_date": st.column_config.DateColumn("Submitted"),
            "latitude": st.column_config.NumberColumn("Lat", format="%.5f"),
            "longitude": st.column_config.NumberColumn("Lon", format="%.5f"),
            "name_of_customer": st.column_config.TextColumn("Customer Name"),
            "meter_no": st.column_config.TextColumn("Meter No."),
            "customer_telephone_number": st.column_config.TextColumn("Phone"),
            "sec_substation": st.column_config.TextColumn("Sec. Substation"),
            "lv_feeder": st.column_config.TextColumn("LV Feeder"),
        },
    )

    st.download_button(
        "📥  Download filtered data as CSV",
        show_df.to_csv(index=False).encode("utf-8"),
        f"edsa_installations_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv",
        "text/csv",
        use_container_width=True,
    )

    st.caption(f"Displaying {len(show_df):,} records")


# ═══════════════════════════════════════════════════════════════════════════════
#  AUTO-REFRESH LOOP
# ═══════════════════════════════════════════════════════════════════════════════
if auto_refresh:
    time.sleep(refresh_sec)
    st.cache_data.clear()
    st.rerun()
