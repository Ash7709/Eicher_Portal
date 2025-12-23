import streamlit as st

# Define pages
sa_page = st.Page("sa_summary.py", title="SA Summary", icon="👨‍🔧")
eos_page = st.Page("eos_summary.py", title="EOS Summary", icon="🎫")

# Navigation setup
pg = st.navigation({
    "Workshop Reports": [sa_page],
    "Emergency Services": [eos_page]
})

st.set_page_config(page_title="Eicher Portal", layout="wide")
pg.run()