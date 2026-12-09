import pandas as pd
import plotly.express as px
import streamlit as st

# One color, one meaning
CORAL = "#FF7A59"  # Germany, the market the team watches
NAVY = "#1E2A4A"  # all users
GREY = "#C9D3E6"  # context: the other countries


@st.cache_data
def load_users():
    users = pd.read_csv("data/carnet_users.csv")
    users["month"] = users["signup_date"].str[:7]
    users["market"] = "Other countries"
    users.loc[users["country"] == "DE", "market"] = "Germany"
    return users


def month_numbers(data):
    germany = data[data["country"] == "DE"]
    numbers = {
        "new_users": len(data),
        "germany": len(germany),
        "upgrade_rate": data["upgraded"].mean(),
    }
    return numbers


users = load_users()

# Header
st.title("Carnet Pulse 📓")
st.markdown("New users and Premium upgrades, for the Monday product meeting.")
st.caption("Carnet is a fictional company. Its data is generated for this course.")

# Filters
all_countries = sorted(users["country"].unique())
all_months = sorted(users["month"].unique())

with st.sidebar:
    st.header("Filters")
    countries = st.multiselect("Countries", all_countries, default=all_countries)
    start_month, end_month = st.select_slider(
        "Months",
        options=all_months,
        value=(all_months[0], all_months[-1]),
    )

selected = users[users["country"].isin(countries)]
selected = selected[selected["month"] >= start_month]
selected = selected[selected["month"] <= end_month]

if len(selected) == 0:
    st.warning("No user matches these filters. Choose at least one country.")
    st.stop()

# 1. Key numbers: the last month of the selection, compared with the month before
position = all_months.index(end_month)
if position == 0:
    st.info("Choose an end month after January 2025: the key numbers compare two months.")
    st.stop()
previous_month = all_months[position - 1]
in_countries = users[users["country"].isin(countries)]
this_rows = in_countries[in_countries["month"] == end_month]
before_rows = in_countries[in_countries["month"] == previous_month]
this_month = month_numbers(this_rows)
month_before = month_numbers(before_rows)

month_label = pd.to_datetime(end_month).strftime("%B %Y")
previous_label = pd.to_datetime(previous_month).strftime("%B")
new_users_change = this_month["new_users"] - month_before["new_users"]
germany_change = this_month["germany"] - month_before["germany"]
rate_change = (this_month["upgrade_rate"] - month_before["upgrade_rate"]) * 100

st.subheader(month_label)
col1, col2, col3 = st.columns(3)
col1.metric(
    "New users",
    f"{this_month['new_users']:,}",
    delta=f"{new_users_change:+,}",
    delta_description=f"vs {previous_label}",
    border=True,
)
col2.metric(
    "New users in Germany",
    f"{this_month['germany']:,}",
    delta=f"{germany_change:+,}",
    delta_description=f"vs {previous_label}",
    border=True,
)
col3.metric(
    "Upgrade rate within 60 days",
    f"{this_month['upgrade_rate']:.1%}",
    delta=f"{rate_change:+.1f} pts",
    delta_description=f"vs {previous_label}",
    border=True,
)

# 2. New users per month, Germany in coral
monthly = selected.groupby(["month", "market"]).size()
monthly = monthly.reset_index(name="new_users")
fig_months = px.bar(
    monthly,
    x="month",
    y="new_users",
    color="market",
    color_discrete_map={"Germany": CORAL, "Other countries": GREY},
    category_orders={"market": ["Germany", "Other countries"]},
    labels={"month": "", "new_users": "New users", "market": ""},
    title="New users per month",
)
fig_months.update_layout(legend={"orientation": "h", "y": 1.12})
fig_months.add_vline(x="2026-02-15", line_dash="dot", line_color=NAVY)
fig_months.add_annotation(
    x="2026-02-15",
    y=1,
    yref="paper",
    text="Launch in Germany",
    showarrow=False,
    xanchor="right",
)

# 3. New users by country, Germany in coral
by_country = selected.groupby("country").size()
by_country = by_country.sort_values()
by_country = by_country.reset_index(name="new_users")
colors = {}
for country in all_countries:
    colors[country] = GREY
colors["DE"] = CORAL
fig_countries = px.bar(
    by_country,
    x="new_users",
    y="country",
    orientation="h",
    color="country",
    color_discrete_map=colors,
    text_auto=",",
    labels={"new_users": "New users", "country": ""},
    title="New users by country",
)
fig_countries.update_traces(textposition="outside", cliponaxis=False)
fig_countries.update_layout(showlegend=False, margin={"r": 60})

left, right = st.columns([2, 1])
left.plotly_chart(fig_months)
right.plotly_chart(fig_countries)

# 4. Upgrade rate by device and by channel, one color
by_device = selected.groupby("device")["upgraded"].mean()
by_device = by_device.sort_values()
by_device = by_device.reset_index(name="upgrade_rate")
fig_device = px.bar(
    by_device,
    x="upgrade_rate",
    y="device",
    orientation="h",
    text_auto=".1%",
    color_discrete_sequence=[NAVY],
    labels={"upgrade_rate": "Upgrade rate within 60 days", "device": ""},
    title="Upgrade rate by device",
    height=320,
)
fig_device.update_xaxes(tickformat=".0%")

by_channel = selected.groupby("channel")["upgraded"].mean()
by_channel = by_channel.sort_values()
by_channel = by_channel.reset_index(name="upgrade_rate")
fig_channel = px.bar(
    by_channel,
    x="upgrade_rate",
    y="channel",
    orientation="h",
    text_auto=".1%",
    color_discrete_sequence=[NAVY],
    labels={"upgrade_rate": "Upgrade rate within 60 days", "channel": ""},
    title="Upgrade rate by acquisition channel",
    height=320,
)
fig_channel.update_xaxes(tickformat=".0%")

left, right = st.columns(2)
left.plotly_chart(fig_device)
right.plotly_chart(fig_channel)

# 5. The data, closed by default, with readable column names
names = {
    "user_id": "User",
    "signup_date": "Sign-up date",
    "country": "Country",
    "device": "Device",
    "channel": "Channel",
    "active_days_30d": "Active days (first 30 days)",
    "notes_30d": "Notes (first 30 days)",
    "shared_notes_30d": "Shared notes (first 30 days)",
    "upgraded": "Premium within 60 days",
}
table = selected.drop(columns=["month", "market"])
table = table.rename(columns=names)
with st.expander("See the users of the selection"):
    st.dataframe(table, hide_index=True)
