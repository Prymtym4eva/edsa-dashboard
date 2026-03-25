# ⚡ EDSA Customer Meter Installations Dashboard

Real-time monitoring dashboard for **EDSA** (Electricity Distribution & Supply Authority), Sierra Leone.  
Built with **Streamlit** + **Folium** + **Plotly**, pulling live data from **ODK Central** via the OData API.

---

## Features

| Feature | Detail |
|---|---|
| **Live OData API** | Pulls directly from `https://edsagis.com/v1/projects/1/forms/customer.svc` with pagination |
| **Interactive Map** | Clustered markers, individual markers, or heat map — 5 base maps including Esri Satellite |
| **Cascading Filters** | Meter Type → Meter Make → Primary Substation → Primary Feeder → Secondary Substation → LV Feeder |
| **"Other" handling** | When secondary substation = "Unknown", the free-text `other_secondary_susbtation` value is used |
| **LV Feeder filter** | Free-text `secondary_feeder_name` field is cleaned and filterable |
| **7 KPI cards** | Total, Today, This Week, Single Phase, Three Phase, GPS Captured, Active Feeders |
| **5 Dashboard tabs** | Live Map, Analysis, Network Hierarchy, Trends, Data Table |
| **Network Sunburst** | Interactive Substation → Feeder → Secondary Substation hierarchy |
| **Trend Charts** | Daily + cumulative, weekly by type/substation, hour-of-day, day-of-week, 7-day rolling avg |
| **Data Table** | Searchable, sortable, downloadable CSV |
| **Auto-refresh** | Configurable 30s – 5 min interval |
| **Label mapping** | All ODK choice names mapped to human-readable labels |

---

## Quick Start (Local)

```bash
git clone https://github.com/YOUR_USERNAME/edsa-dashboard.git
cd edsa-dashboard
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# Edit secrets.toml with your ODK Central credentials
streamlit run app.py
```

---

## Deploy on Streamlit Cloud (via GitHub)

### Step 1: Push to GitHub

```bash
cd edsa-dashboard
git init
git add .
git commit -m "EDSA meter installations dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/edsa-dashboard.git
git push -u origin main
```

### Step 2: Deploy

1. Go to **[share.streamlit.io](https://share.streamlit.io)**
2. Click **New app** → select your repo → set **Main file path** = `app.py`
3. Open **Advanced settings → Secrets** and paste:

```toml
ODK_CENTRAL_URL = "https://edsagis.com"
ODK_PROJECT_ID  = "1"
ODK_FORM_ID     = "customer"
ODK_EMAIL       = "your-email@example.com"
ODK_PASSWORD    = "your-password"
```

4. Click **Deploy**

> The ODK user must have at least **Viewer** access to Project 1.

---

## Project Structure

```
edsa-dashboard/
├── app.py                       # Main dashboard (single file)
├── requirements.txt             # Python dependencies
├── .gitignore
├── .streamlit/
│   ├── config.toml              # Streamlit theme & server config
│   └── secrets.toml.example     # Credential template (safe to commit)
└── README.md
```

---

## How the API Connection Works

1. **Authentication** — `POST /v1/sessions` with email/password → Bearer token
2. **Data fetch** — `GET /v1/projects/1/forms/customer.svc/Submissions?$wkt=true&$top=1000&$skip=0&$count=true`
3. **Pagination** — loops with `$skip` increments until all records are fetched
4. **Geopoint parsing** — WKT `POINT(lon lat alt)` → separate lat/lon columns
5. **Cache** — Streamlit `@st.cache_data(ttl=90)` to avoid hammering the server

---

## ODK Form Field Mapping

| ODK Field | Group | Dashboard Column |
|---|---|---|
| `name_of_customer` | customer_info_grp | Customer Name |
| `sex` | customer_info_grp | Gender |
| `meter_type` | meter_info_group | Meter Type |
| `meter_make` | meter_info_group | Meter Make |
| `meter_no` | meter_info_group | Meter Number |
| `primary_substation` | meter_info_group | Primary Substation |
| `primary_feeder` | meter_info_group | Primary Feeder |
| `seconday_substation_name` | meter_info_group | Secondary Substation |
| `other_secondary_susbtation` | meter_info_group | ↳ used when sec_sub = "unknown" |
| `secondary_feeder_name` | meter_info_group | LV Feeder Name |
| `location` | attachment_grp | GPS (lat/lon) |

---

## License

Internal use — EDSA, Sierra Leone.
