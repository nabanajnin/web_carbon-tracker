import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import os
from datetime import datetime, timedelta

# Constants
DATA_FILE = "carbon_log.csv"
GRAMS_CO2_PER_GB = 810.0  # ~810 grams CO₂ per GB transferred (average estimate)

# ---------------- Functions ----------------
def normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
    return url

def fetch_page_size_bytes(url: str) -> int:
    r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return len(r.content)

def compute_co2_from_bytes(byte_count: int) -> float:
    gb = byte_count / (1024 ** 3)
    grams = gb * GRAMS_CO2_PER_GB
    return grams

def analyze_website(url: str) -> dict:
    url = normalize_url(url)
    size_bytes = fetch_page_size_bytes(url)
    size_kb = size_bytes / 1024.0
    co2_g = compute_co2_from_bytes(size_bytes)
    return {
        "url": url,
        "size_kb": round(size_kb, 2),
        "co2_per_visit_g": round(co2_g, 4)
    }

def log_result(entry: dict):
    entry2 = {
        "date": datetime.now().strftime("%Y-%m-%d"),
        "time": datetime.now().strftime("%H:%M:%S"),
        "url": entry["url"],
        "size_kb": entry["size_kb"],
        "co2_per_visit_g": entry["co2_per_visit_g"]
    }
    df = pd.DataFrame([entry2])
    if os.path.exists(DATA_FILE):
        df.to_csv(DATA_FILE, mode='a', header=False, index=False)
    else:
        df.to_csv(DATA_FILE, index=False)

# ---------------- Streamlit UI ----------------
st.set_page_config(page_title="Website Carbon Footprint Checker", page_icon="🌿")
st.title("🌿 Website Carbon Footprint Checker")
st.write("Enter a website URL to estimate its carbon footprint per visit and track emissions for 7 days.")

url_input = st.text_input("Website URL", placeholder="e.g., example.com or https://example.com")

if st.button("Analyze"):
    if not url_input:
        st.error("Please enter a URL.")
    else:
        with st.spinner("Analyzing..."):
            try:
                result = analyze_website(url_input)
                st.success("✅ Analysis complete!")
                st.write(f"**URL:** {result['url']}")
                st.write(f"**Total page size:** {result['size_kb']} KB")
                st.write(f"**Estimated CO₂ per visit:** {result['co2_per_visit_g']} g")
                log_result(result)
            except Exception as e:
                st.error(f"⚠️ Error during analysis: {e}")

# ---------------- Logged Data ----------------
st.write("### 📜 Logged Results")
if os.path.exists(DATA_FILE):
    df_log = pd.read_csv(DATA_FILE)
    st.dataframe(df_log.tail(20))

    # 7-day summary
    st.subheader("🗓️ 7-Day Emission Summary")

    # FIXED DATE PARSING
    try:
        df_log['date'] = pd.to_datetime(df_log['date'], format='%Y-%m-%d', errors='coerce')
    except Exception as e:
        st.warning(f"Date format issue: {e}")

    df_log = df_log.dropna(subset=['date'])  # remove any bad rows
    last_7_days = datetime.now() - timedelta(days=7)
    df_7 = df_log[df_log['date'] >= last_7_days]

    if not df_7.empty:
        total_emission = df_7['co2_per_visit_g'].sum()
        avg_emission = df_7['co2_per_visit_g'].mean()

        st.write(f"**Total CO₂ emitted (last 7 days):** {total_emission:.4f} g")
        st.write(f"**Average CO₂ per visit (last 7 days):** {avg_emission:.4f} g")

        st.download_button(
            label="📥 Download 7-Day Emission Log (CSV)",
            data=df_7.to_csv(index=False),
            file_name="7_days_emission_log.csv",
            mime="text/csv"
        )
    else:
        st.info("No data for the last 7 days yet. Start analyzing websites to build your log!")
else:
    st.info("No logged results yet. Run an analysis first!")
