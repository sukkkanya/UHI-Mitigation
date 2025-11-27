import streamlit as st
import pandas as pd
import joblib
import plotly.express as px
import io

# =====================
# Load Model
# =====================
model = joblib.load("final.pkl")

# =====================
# Fixed Label Mappings
# =====================
city_mapping = {
    'Ahmedabad': 0, 'Bengaluru': 1, 'Bhopal': 2, 'Chennai': 3, 'Delhi': 4,
    'Ghaziabad': 5, 'Hyderabad': 6, 'Indore': 7, 'Jaipur': 8, 'Kanpur': 9,
    'Kolkata': 10, 'Lucknow': 11, 'Ludhiana': 12, 'Mumbai': 13, 'Nagpur': 14,
    'Patna': 15, 'Pune': 16, 'Thane': 17, 'Vadodara': 18, 'Visakhapatnam': 19
}

landcover_mapping = {
    'Agriculture': 0, 'Coastal': 1, 'Forest': 2, 'Industrial': 3, 'Urban': 4
}

target_mapping = {0: 'High', 1: 'Low', 2: 'Medium'}

# =====================
# Mitigation strategies (dynamic base)
# =====================
mitigation_strategies = {
    "Low": "✅ Maintain current greenness and promote sustainable urban planning.",
    "Medium": "🌿 Increase tree plantation, adopt cool roofs, improve public transport.",
    "High": "🚨 Urgent: expand green cover, reduce emissions, reflective pavements, regulate construction."
}

# =====================
# Custom Green Progress Bar
# =====================
def green_progress_bar(percentage: int):
    st.markdown(
        f"""
        <div style="background-color:#e0e0e0; border-radius:20px; height:25px; width:100%;">
            <div style="background-color:#4CAF50; width:{percentage}%; height:100%; 
                        border-radius:20px; text-align:center; color:white; font-weight:bold;">
                {percentage}%
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

# =====================
# Streamlit UI
# =====================
st.set_page_config(page_title="UHI Mitigation Planner", layout="wide", page_icon="🌆")

st.title("🌆 Urban Heat Island Mitigation Planner")
st.write("AI-powered tool to analyze and suggest strategies for UHI mitigation.")

# --- File Upload ---
uploaded_file = st.file_uploader("📂 Upload a CSV file with city data", type=["csv"])

if uploaded_file is not None:
    # Load uploaded data
    original_data = pd.read_csv(uploaded_file)
    data = original_data.copy()

    # Handle missing values gracefully
    data = data.fillna(method="ffill").fillna(method="bfill")

    # Apply fixed encodings
    if "City Name" in data.columns:
        data["City Name"] = data["City Name"].map(city_mapping)

    if "Land Cover" in data.columns:
        data["Land Cover"] = data["Land Cover"].map(landcover_mapping)

    # Drop target if present
    if "UHI_Risk" in data.columns:
        data = data.drop(columns=["UHI_Risk"])

    # Predict risks
    y_pred = model.predict(data)
    original_data["Predicted UHI Risk"] = [target_mapping[p] for p in y_pred]

    # Add mitigation strategies dynamically
    original_data["Mitigation Strategy"] = original_data["Predicted UHI Risk"].apply(
        lambda risk: mitigation_strategies[risk]
    )

    # --- Tabs for navigation ---
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Dashboard", "🗺️ Map", "🏙️ City Details", "📂 Export"])

    with tab1:
        st.subheader("📊 Risk Distribution")

        # --- Filter by Risk Level ---
        risk_filter = st.multiselect(
            "Filter by UHI Risk Level:",
            options=original_data["Predicted UHI Risk"].unique(),
            default=original_data["Predicted UHI Risk"].unique()
        )

        filtered_data = original_data[original_data["Predicted UHI Risk"].isin(risk_filter)]

        risk_counts = filtered_data["Predicted UHI Risk"].value_counts().reset_index()
        risk_counts.columns = ["Risk Level", "Count"]

        col1, col2 = st.columns(2)
        with col1:
            fig_pie = px.pie(risk_counts, names="Risk Level", values="Count", title="UHI Risk Distribution")
            st.plotly_chart(fig_pie, use_container_width=True)
        with col2:
            fig_bar = px.bar(risk_counts, x="Risk Level", y="Count", color="Risk Level",
                             title="Number of Cities per Risk Level")
            st.plotly_chart(fig_bar, use_container_width=True)

        st.subheader("📋 City Predictions")
        st.dataframe(filtered_data, use_container_width=True)

    with tab2:
        if "Latitude" in original_data.columns and "Longitude" in original_data.columns:
            st.subheader("🗺️ UHI Risk Map")
            fig = px.scatter_mapbox(
                original_data,
                lat="Latitude",
                lon="Longitude",
                color="Predicted UHI Risk",
                hover_name="City Name",
                hover_data=["Temperature (°C)", "Air Quality Index (AQI)", "Urban Greenness Ratio (%)"],
                zoom=3,
                height=600,
                mapbox_style="carto-positron"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("⚠️ No latitude/longitude columns found in dataset for mapping.")

    with tab3:
        st.subheader("🏙️ City-Level Insights")
        selected_city = st.selectbox("Select a City:", original_data["City Name"].unique())
        city_data = original_data[original_data["City Name"] == selected_city].iloc[0]

        st.write(f"**Predicted UHI Risk:** {city_data['Predicted UHI Risk']}")

        greenness_value = int(city_data["Urban Greenness Ratio (%)"])
        st.write(f"**Urban Greenness Ratio (%):** {greenness_value}")

        # --- Green Progress Bar ---
        green_progress_bar(greenness_value)

        st.info(f"**Suggested Strategy:** {city_data['Mitigation Strategy']}")

        # Show detailed stats for selected city
        with st.expander("🔎 Detailed City Data"):
            st.write(city_data)

    with tab4:
        st.subheader("📂 Export Predictions")
        csv = original_data.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="⬇️ Download Predictions as CSV",
            data=csv,
            file_name="uhi_predictions.csv",
            mime="text/csv"
        )

        # Excel export
        excel_buffer = io.BytesIO()
        with pd.ExcelWriter(excel_buffer, engine="xlsxwriter") as writer:
            original_data.to_excel(writer, index=False, sheet_name="UHI Predictions")
        st.download_button(
            label="⬇️ Download Predictions as Excel",
            data=excel_buffer,
            file_name="uhi_predictions.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

else:
    st.info("👆 Please upload a dataset to start predicting UHI Risk.")
