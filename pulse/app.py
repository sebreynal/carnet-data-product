import streamlit as st

st.set_page_config(page_title="Carnet Pulse", page_icon="📓", layout="wide")

overview = st.Page("overview.py", title="Overview", icon="📈", default=True)
predictor = st.Page("predictor.py", title="Upgrade predictor", icon="🔮")

page = st.navigation([overview, predictor])
page.run()
