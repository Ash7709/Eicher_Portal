import streamlit as st
import pandas as pd

EICHER_RED = "#e31e24"

st.set_page_config(page_title="Eicher EOS Master Dashboard", layout="wide")

st.title("🚛 Eicher EOS Performance & Incentive Master Dashboard")

uploaded_file = st.file_uploader("Upload EOS Excel File", type=['xlsx'])

if uploaded_file:
    try:
        df = pd.read_excel(uploaded_file)
        
        # --- 1. COLUMN DETECTION ---
        time_cols = [c for c in df.columns if any(word in str(c) for word in ["Time", "Created", "Assigned"])]
        loc_cols = [c for c in df.columns if "Dealer Name" in str(c)]
        type_cols = [c for c in df.columns if "Vehicle Type" in str(c)] 
        reach_cols = [c for c in df.columns if any(word in str(c).lower() for word in ["reach", "reached", "on site"])]
        preclosed_cols = [c for c in df.columns if any(word in str(c).lower() for word in ["preclosed", "pre-closed", "closed time"])]
        dist_cols = [c for c in df.columns if "Distance" in str(c)]

        if not time_cols or not loc_cols:
            st.error("❌ Required columns not found.")
        else:
            time_col, loc_col = time_cols[0], loc_cols[0]
            type_col = type_cols[0] if type_cols else None
            dist_col = dist_cols[0] if dist_cols else None
            preclose_col = preclosed_cols[0] if preclosed_cols else None
            reach_col = reach_cols[0] if reach_cols else None

            # --- 2. DATA PROCESSING ---
            df[time_col] = pd.to_datetime(df[time_col], errors='coerce')
            if preclose_col: df[preclose_col] = pd.to_datetime(df[preclose_col], errors='coerce')
            if reach_col: df[reach_col] = pd.to_datetime(df[reach_col], errors='coerce')
            
            df = df.dropna(subset=[time_col])
            df['Date_Only'] = df[time_col].dt.date
            df['Shift'] = df[time_col].dt.hour.apply(lambda x: 'Night' if x >= 20 or x < 8 else 'Day')
            
            # Status Flags
            df['Reached_Status'] = df[reach_col].apply(lambda x: 'Yes' if pd.notnull(x) and str(x).lower() not in ['no', 'nan', '0'] else 'No')
            df['Resolved_Status'] = df[preclose_col].apply(lambda x: 'Yes' if pd.notnull(x) else 'No')

            # --- 3. SLA CALCULATIONS ---
            def calculate_sla(row):
                reach_ok = False
                if pd.notnull(row[reach_col]) and pd.notnull(row[time_col]):
                    reach_hrs = (row[reach_col] - row[time_col]).total_seconds() / 3600
                    dist = row[dist_col] if dist_col and pd.notnull(row[dist_col]) else 0
                    limit = 2 if dist <= 50 else 3
                    reach_ok = reach_hrs <= limit
                
                recovery_ok = False
                if pd.notnull(row[preclose_col]) and pd.notnull(row[time_col]):
                    res_hrs = (row[preclose_col] - row[time_col]).total_seconds() / 3600
                    v_type = str(row[type_col]).upper() if type_col else ""
                    limit = 15 if "HD" in v_type else 10
                    recovery_ok = res_hrs <= limit
                return pd.Series([reach_ok, recovery_ok])

            df[['Reach_SLA_Met', 'Recovery_SLA_Met']] = df.apply(calculate_sla, axis=1)

            # --- 4. SECTION: OVERALL HISTORY ---
            st.header("🌍 1. Overall History (All Data)")
            overall_ws_filter = st.selectbox("Filter Overall Stats by Dealership:", ["All Dealerships", "Bharuch", "Ankleshwar"])
            ov_df = df.copy()
            if overall_ws_filter != "All Dealerships":
                ov_df = df[df[loc_col].astype(str).str.contains(overall_ws_filter, case=False)]

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total Tickets", len(ov_df))
            k2.metric("Day Shift Tickets", len(ov_df[ov_df['Shift'] == 'Day']))
            k3.metric("Night Shift Tickets", len(ov_df[ov_df['Shift'] == 'Night']))
            reach_rate_all = (ov_df['Reached_Status'] == 'Yes').mean() * 100 if len(ov_df) > 0 else 0
            k4.metric("Overall Reach Rate", f"{reach_rate_all:.1f}%")

            if type_col:
                st.subheader(f"🚛 {overall_ws_filter} Total Vehicle Breakdown")
                c1, c2, c3 = st.columns(3)
                c1.metric("HD Total", len(ov_df[ov_df[type_col].astype(str).str.contains("HD", case=False)]))
                c2.metric("LMD Total", len(ov_df[ov_df[type_col].astype(str).str.contains("LMD", case=False)]))
                c3.metric("Bus Total", len(ov_df[ov_df[type_col].astype(str).str.contains("BUS", case=False)]))

            st.divider()

            # --- 5. SECTION: DAILY PERFORMANCE ---
            st.header("📅 2. Daily Performance Stats")
            col_f1, col_f2, col_f3 = st.columns(3)
            with col_f1: mode = st.radio("Selection Mode:", ["Single Day", "Date Range"], horizontal=True)
            with col_f2:
                if mode == "Single Day":
                    sel_date = st.selectbox("Select Date:", sorted(df['Date_Only'].unique(), reverse=True))
                    day_df = df[df['Date_Only'] == sel_date]
                else:
                    rng = st.date_input("Select Range:", [df['Date_Only'].min(), df['Date_Only'].max()])
                    day_df = df[(df['Date_Only'] >= rng[0]) & (df['Date_Only'] <= rng[1])] if len(rng)==2 else df
            with col_f3: sel_ws = st.radio("Workshop Filter:", ["All Workshops", "Bharuch", "Ankleshwar"], horizontal=True)
            
            if sel_ws != "All Workshops":
                day_df = day_df[day_df[loc_col].astype(str).str.contains(sel_ws, case=False)]
            
            # Daily Subsets
            d_df = day_df[day_df['Shift'] == 'Day']
            n_df = day_df[day_df['Shift'] == 'Night']

            # --- ADDED: DAILY TOTALS BREAKDOWN ---
            dt1, dt2, dt3 = st.columns(3)
            dt1.metric("Selection: Total Tickets", len(day_df))
            dt2.metric("Selection: Day Tickets", len(d_df))
            dt3.metric("Selection: Night Tickets", len(n_df))
            st.divider()

            # 5a. Reach Statistics
            st.subheader("📍 Reach Statistics (2h / 3h Limit)")
            r1, r2, r3, r4 = st.columns(4)
            r1.metric("Day: Total Reached", len(d_df[d_df['Reached_Status'] == 'Yes']))
            r2.metric("Day: Within SLA", len(d_df[d_df['Reach_SLA_Met'] == True]))
            r3.metric("Night: Total Reached", len(n_df[n_df['Reached_Status'] == 'Yes']))
            r4.metric("Night: Within SLA", len(n_df[n_df['Reach_SLA_Met'] == True]))

            # 5b. Resolution Statistics
            st.subheader("🔧 Resolution Statistics (10h / 15h Limit)")
            res1, res2, res3, res4 = st.columns(4)
            res1.metric("Day: Total Resolved", len(d_df[d_df['Resolved_Status'] == 'Yes']))
            res2.metric("Day: Within SLA", len(d_df[d_df['Recovery_SLA_Met'] == True]))
            res3.metric("Night: Total Resolved", len(n_df[n_df['Resolved_Status'] == 'Yes']))
            res4.metric("Night: Within SLA", len(n_df[n_df['Recovery_SLA_Met'] == True]))

            # --- 6. DAILY BREAKDOWN ---
            st.divider()
            if type_col:
                st.write("**Daily Details Breakdown**")
                v1, v2, v3 = st.columns(3)
                v1.metric("HD Count", len(day_df[day_df[type_col].astype(str).str.contains('HD', case=False)]))
                v2.metric("LMD/Bus", len(day_df[~day_df[type_col].astype(str).str.contains('HD', case=False)]))
                v3.metric("Incentive Eligible", len(day_df[(day_df['Reach_SLA_Met']) & (day_df['Recovery_SLA_Met'])]))

            # --- 7. RAW DATA TABLE ---
            st.divider()
            st.subheader("📋 Detailed Records")
            st.dataframe(day_df, use_container_width=True)

    except Exception as e:
        st.error(f"⚠️ App Error: {e}")
else:
    st.info("👋 Please upload the EOS Excel file.")