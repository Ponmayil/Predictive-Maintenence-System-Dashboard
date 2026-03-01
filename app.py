import streamlit as st
import pandas as pd
import joblib
import plotly.graph_objects as go
import random
import datetime
from streamlit_autorefresh import st_autorefresh
from twilio.rest import Client

# ================= PAGE CONFIG =================
st.set_page_config(page_title="AI Machine Live Monitor",
                   layout="wide",
                   page_icon="🏭")

# 🔄 AUTO REFRESH EVERY 3 SECONDS
st_autorefresh(interval=3000, key="refresh")

model = joblib.load("model.pkl")

# ================= TWILIO CONFIG =================
account_sid = "ACc84b0b6c5d4adfaff72aba9dd6e2c84c"
auth_token = "e7173c69d0f7fec0c0f65668b1fb8b47"
twilio_number = "+15078703517"      # Twilio number
officer_number = "+918925292109"   # Officer number

client = Client(account_sid, auth_token)

# Prevent repeated SMS
if "sms_sent" not in st.session_state:
    st.session_state.sms_sent = False

def send_sms_alert(message):
    try:
        client.messages.create(
            body=message,
            from_=twilio_number,
            to=officer_number
        )
        st.session_state.sms_sent = True
    except Exception as e:
        st.error(f"SMS Error: {e}")

st.title("🏭 Real-Time Smart Machine Monitoring")

# ================= SIDEBAR =================
st.sidebar.header("🔧 Machine Controls")

temperature = st.sidebar.slider("Air Temperature (K)", 250, 350, 300)
process_temp = st.sidebar.slider("Process Temperature (K)", 250, 350, 305)
vibration = st.sidebar.slider("Rotational Speed (rpm)", 1000, 3000, 1500)
torque = st.sidebar.slider("Torque (Nm)", 0, 100, 40)
tool_wear = st.sidebar.slider("Tool Wear (min)", 0, 250, 100)

machine_type = st.sidebar.selectbox("Machine Type", ["L", "M", "H"])

type_L = 1 if machine_type == "L" else 0
type_M = 1 if machine_type == "M" else 0
type_H = 1 if machine_type == "H" else 0

# ================= SIMULATED LIVE DATA =================
temperature += random.uniform(-1, 1)
vibration += random.uniform(-20, 20)
torque += random.uniform(-2, 2)
tool_wear += random.uniform(0, 0.5)

# ================= INTENSITY FUNCTION =================
def get_intensity(value, low, high):
    if value < low:
        return "🟢 Normal"
    elif low <= value < high:
        return "🟡 Moderate"
    else:
        return "🔴 High"

temp_status = get_intensity(temperature, 290, 320)
vib_status = get_intensity(vibration, 1800, 2500)
torque_status = get_intensity(torque, 50, 80)
wear_status = get_intensity(tool_wear, 120, 200)

# ================= MODEL INPUT =================
input_dict = {
    "Air temperature [K]": temperature,
    "Process temperature [K]": process_temp,
    "Rotational speed [rpm]": vibration,
    "Torque [Nm]": torque,
    "Tool wear [min]": tool_wear,
    "Type_L": type_L,
    "Type_M": type_M,
    "Type_H": type_H
}

input_data = pd.DataFrame([input_dict])
input_data = input_data[model.feature_names_in_]

prediction = model.predict(input_data)[0]

# ================= HEALTH SCORE =================
if prediction == 0:
    health_score = 90
    status = "🟢 Healthy"
    gauge_color = "green"
    st.session_state.sms_sent = False
else:
    health_score = 30
    status = "🔴 Failure Risk"
    gauge_color = "red"

# ================= STORE LIVE HISTORY =================
if "history" not in st.session_state:
    st.session_state.history = []

st.session_state.history.append({
    "time": datetime.datetime.now(),
    "temperature": temperature,
    "vibration": vibration,
    "torque": torque
})

if len(st.session_state.history) > 20:
    st.session_state.history.pop(0)

history_df = pd.DataFrame(st.session_state.history)

# ================= DASHBOARD LAYOUT =================
col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 Live Parameter Intensities")
    st.metric("Air Temp", f"{temperature:.2f} K", temp_status)
    st.metric("Speed", f"{vibration:.2f} rpm", vib_status)
    st.metric("Torque", f"{torque:.2f} Nm", torque_status)
    st.metric("Tool Wear", f"{tool_wear:.2f} min", wear_status)

with col2:
    st.subheader("❤️ Machine Health Score")

    fig_gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=health_score,
        title={'text': "Health"},
        gauge={
            'axis': {'range': [0, 100]},
            'bar': {'color': gauge_color},
            'steps': [
                {'range': [0, 40], 'color': "red"},
                {'range': [40, 70], 'color': "orange"},
                {'range': [70, 100], 'color': "green"}],
        }))

    st.plotly_chart(fig_gauge, use_container_width=True)
    st.markdown(f"### Status: {status}")

# ================= ANIMATED LIVE GRAPHS =================
st.subheader("📈 Live Animated Graphs")

fig_live = go.Figure()

fig_live.add_trace(go.Scatter(
    x=history_df["time"],
    y=history_df["temperature"],
    mode='lines+markers',
    name="Temperature"
))

fig_live.add_trace(go.Scatter(
    x=history_df["time"],
    y=history_df["vibration"],
    mode='lines+markers',
    name="Speed"
))

fig_live.add_trace(go.Scatter(
    x=history_df["time"],
    y=history_df["torque"],
    mode='lines+markers',
    name="Torque"
))

fig_live.update_layout(
    xaxis_title="Time",
    yaxis_title="Value",
    template="plotly_dark",
    height=400
)

st.plotly_chart(fig_live, use_container_width=True)

# ================= SMART ALERTS =================
st.subheader("🚨 Smart Alerts")

alerts = []

if "🔴" in temp_status:
    alerts.append("High Temperature detected!")

if "🔴" in vib_status:
    alerts.append("Excessive Vibration detected!")

if "🔴" in torque_status:
    alerts.append("High Torque stress!")

if "🔴" in wear_status:
    alerts.append("Tool wear critical!")

if prediction == 1:
    alerts.append("⚠ ML predicts FAILURE risk!")

    if not st.session_state.sms_sent:
        send_sms_alert(
            f"🚨 MACHINE ALERT 🚨\n"
            f"Temperature: {temperature:.2f} K\n"
            f"Speed: {vibration:.2f} rpm\n"
            f"Torque: {torque:.2f} Nm\n"
            f"Tool Wear: {tool_wear:.2f} min\n"
            f"Status: FAILURE RISK\n"
            f"Immediate action required!"
        )
        alerts.append("📩 SMS Alert Sent to Officer!")

if alerts:
    for alert in alerts:
        st.error(alert)
else:
    st.success("System Stable. No critical alerts.")
