import streamlit as st
import pandas as pd
import plotly.express as px

# Branding color
EICHER_RED = "#e31e24"

st.title("📊 Eicher Workshop - Complete Performance Dashboard")

uploaded_file = st.file_uploader("Upload SA Excel File", type=['xlsx', 'csv'])

if uploaded_file:
    try:
        # 1. Load the raw file
        df_raw = pd.read_excel(uploaded_file, header=None)

        # 2. Smart Header Detection
        target_row = None
        for i, row in df_raw.iterrows():
            if row.astype(str).str.contains('Vehicle no', case=False).any():
                target_row = i
                break
        
        if target_row is None:
            st.error("❌ Error: Could not find 'Vehicle no' in the Excel file.")
        else:
            # 3. Reload data starting from the found header row
            df = pd.read_excel(uploaded_file, skiprows=target_row)
            df = df.dropna(subset=['Vehicle no']) 

            # 4. Processing Dates & Late Invoices
            df['Out Date'] = pd.to_datetime(df['Out Date'], errors='coerce')
            df['Inv Date'] = pd.to_datetime(df['Inv Date'], errors='coerce')
            df['is_late'] = df['Inv Date'] > df['Out Date']

            # --- CALCULATE PERFORMANCE DATA ---
            # SA Efficiency
            sa_perf = df.groupby('SA Name').agg(
                Total_Jobs=('Vehicle no', 'count'),
                Delayed_Jobs=('is_late', 'sum')
            ).reset_index()
            sa_perf['Efficiency_%'] = ((sa_perf['Total_Jobs'] - sa_perf['Delayed_Jobs']) / sa_perf['Total_Jobs'] * 100).round(1)

            # Mechanic TAT
            mech_tat = df.groupby('Tech Name')['Diff btw in & out dt'].mean().sort_values().reset_index()

            # --- NEW: IDENTIFY BEST AND WORST ---
            best_sa = sa_perf.sort_values('Efficiency_%', ascending=False).iloc[0]
            worst_sa = sa_perf.sort_values('Efficiency_%', ascending=True).iloc[0]
            
            best_mech = mech_tat.sort_values('Diff btw in & out dt', ascending=True).iloc[0]
            worst_mech = mech_tat.sort_values('Diff btw in & out dt', ascending=False).iloc[0]

            # 5. ALL KPIs
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total Jobs", len(df))
            k2.metric("Avg Workshop TAT", f"{df['Diff btw in & out dt'].mean():.2f} Days")
            k3.metric("Total Delays", df['is_late'].sum())
            k4.metric("Avg Efficiency", f"{sa_perf['Efficiency_%'].mean():.1f}%")

            # --- NEW: BEST/WORST HIGHLIGHTS ---
            st.divider()
            h1, h2 = st.columns(2)
            with h1:
                st.success(f"🏆 **Best Performance**")
                st.write(f"**Best SA:** {best_sa['SA Name']} ({best_sa['Efficiency_%']}%)")
                st.write(f"**Best Mechanic:** {best_mech['Tech Name']} ({best_mech['Diff btw in & out dt']:.2f} Days)")
            
            with h2:
                st.error(f"⚠️ **Attention Required**")
                st.write(f"**Lowest Efficiency SA:** {worst_sa['SA Name']} ({worst_sa['Efficiency_%']}%)")
                st.write(f"**Highest TAT Mechanic:** {worst_mech['Tech Name']} ({worst_mech['Diff btw in & out dt']:.2f} Days)")

            st.divider()

            # 6. EFFICIENCY SECTION (SA Name, Total vs Delayed)
            st.subheader("📈 SA Efficiency: Total Jobs vs Delayed Jobs")
            fig_eff = px.bar(
                sa_perf, 
                x='SA Name', 
                y=['Total_Jobs', 'Delayed_Jobs'],
                barmode='group',
                text_auto=True,
                color_discrete_map={'Total_Jobs': '#333333', 'Delayed_Jobs': EICHER_RED},
                labels={'value': 'Number of Jobs', 'variable': 'Category'}
            )
            st.plotly_chart(fig_eff, use_container_width=True)

            # 7. MECHANIC PERFORMANCE SECTION
            st.subheader("🔧 Mechanic Performance (Avg TAT)")
            fig_mech = px.bar(
                mech_tat, 
                x='Tech Name', 
                y='Diff btw in & out dt',
                text_auto='.2f',
                color='Diff btw in & out dt',
                color_continuous_scale='Reds_r', # Reversed so low TAT is green/light
                labels={'Diff btw in & out dt': 'Avg Days'}
            )
            st.plotly_chart(fig_mech, use_container_width=True)

            # 8. PERFORMANCE RANKING TABLE
            st.subheader("🏆 SA Performance Ranking")
            st.dataframe(sa_perf.sort_values(by='Efficiency_%', ascending=False), use_container_width=True, hide_index=True)

            st.divider()

            # 9. RAW DATA PREVIEW WITH ALL FILTERS
            st.subheader("📋 Detailed Vehicle List")
            
            filter_col1, filter_col2 = st.columns(2)
            with filter_col1:
                all_sas = sorted(df['SA Name'].unique().tolist())
                selected_sas = st.multiselect("Filter by SA", options=all_sas, default=all_sas)
            
            with filter_col2:
                show_only_late = st.checkbox("Show Only Delayed Vehicles")

            # Apply Filters
            display_df = df[df['SA Name'].isin(selected_sas)]
            if show_only_late:
                display_df = display_df[display_df['is_late'] == True]

            st.dataframe(display_df, use_container_width=True)

            # Export
            csv = display_df.to_csv(index=False).encode('utf-8')
            st.download_button("📥 Download Filtered Data", data=csv, file_name="workshop_report.csv")

    except Exception as e:
        st.error(f"Something went wrong while processing: {e}")
else:
    st.info("👋 Please upload your Excel file to see all metrics.")