import os

import httpx
import pandas as pd
import streamlit as st

# The address of the Carnet API: an environment variable, or the API on this computer
API_URL = os.environ.get("CARNET_API_URL", "http://localhost:8000")


@st.cache_resource
def get_client():
    client = httpx.Client(base_url=API_URL, timeout=60)
    return client


st.title("Upgrade predictor 🔮")
st.markdown(
    "Describe a new user. The **Carnet API** returns the probability "
    "that this user moves to Premium within 60 days."
)
st.caption(f"Carnet API: {API_URL}")

if "predictions" not in st.session_state:
    st.session_state["predictions"] = []

left, right = st.columns(2)

with left:
    with st.form("profile"):
        device = st.selectbox("Device", ["iOS", "Android", "Web"])
        channel = st.selectbox(
            "Acquisition channel",
            ["App Store search", "Word of mouth", "Social ads", "Partner school"],
        )
        active_days = st.slider("Active days in the first 30 days", 0, 30, 12)
        notes = st.number_input("Notes written in the first 30 days", min_value=0, value=20)
        shared_notes = st.number_input("Notes shared in the first 30 days", min_value=0, value=2)
        submitted = st.form_submit_button("Predict", type="primary")

with right:
    if submitted:
        profile = {
            "device": device,
            "channel": channel,
            "active_days_30d": active_days,
            "notes_30d": notes,
            "shared_notes_30d": shared_notes,
        }
        client = get_client()
        try:
            with st.spinner("Asking the Carnet API..."):
                response = client.post("/predict-upgrade", json=profile)
                response.raise_for_status()
        except httpx.HTTPError as error:
            st.error(f"The Carnet API at {API_URL} did not answer. Check that it runs, then try again.")
            st.caption(f"Details: {error}")
            st.stop()

        result = response.json()
        probability = result["upgrade_probability"]
        st.metric("Probability to upgrade within 60 days", f"{probability:.1%}", border=True)

        row = {
            "Device": device,
            "Channel": channel,
            "Active days": active_days,
            "Notes": notes,
            "Shared notes": shared_notes,
            "Probability": f"{probability:.1%}",
        }
        st.session_state["predictions"].append(row)

st.subheader("Predictions of this session")
if len(st.session_state["predictions"]) == 0:
    st.write("No prediction yet. Describe a user and click **Predict**.")
else:
    history = pd.DataFrame(st.session_state["predictions"])
    st.dataframe(history, hide_index=True)
