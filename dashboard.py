import streamlit as st
import pandas as pd
import plotly.express as px
import os

# Set page configuration
st.set_page_config(layout="wide")

# Function to load data
@st.cache_data
def load_data():
    # The 'r' before the string is important for Windows paths.
    file_path = r"C:\Users\2110577\OneDrive - Cognizant\Desktop\VibeBoard – Team Performance Intelligence\Data\data.xlsx"

    try:
        df = pd.read_excel(file_path)
        # Convert relevant columns to datetime if they exist
        date_columns = ['Date', 'Raised Date', 'Resolved Date']
        for col in date_columns:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors='coerce')
        
        # --- Data Cleaning: Standardize column names ---
        # This is a crucial step to prevent errors from spaces, casing, etc. in Excel.
        # It cleans all column names to be lowercase with underscores.
        # e.g., "Attended by " becomes "attended_by"
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

        return df
    except FileNotFoundError:
        st.error("Error: File not found. The application could not locate the data file.")
        st.warning("The script is looking for the file at this exact path:")
        st.code(file_path, language='text')
        st.info(f"The script is running from this directory (Current Working Directory): {os.getcwd()}")
        st.warning("Please verify the path above is correct and that the file exists.")
        return pd.DataFrame()
    except PermissionError:
        st.error(f"Error: Permission denied for file at '{file_path}'. Please close the file if it's open in Excel and try again.")
        return pd.DataFrame()

df = load_data()

if not df.empty:
    # --- For Debugging: Display the actual column names seen by the script ---
    # This helps verify if the names match what's used in the filter logic.
    st.sidebar.expander("Show DataFrame Columns").write(df.columns.tolist())

    # --- Sidebar for Filters ---
    st.sidebar.header("Filter Options")

    # Define the standardized column names we will use throughout the script
    ATTENDED_BY_COL = 'attended_by'
    RAISED_BY_COL = 'raised_by'
    RESOLVED_BY_COL = 'resolved_by'
    RAISED_DATE_COL = 'raised_date'
    RESOLVED_DATE_COL = 'resolved_date'
    STATUS_COL = 'status'
    PRIORITY_COL = 'priority'

    all_attended_by = ['All'] + list(df[ATTENDED_BY_COL].unique()) if ATTENDED_BY_COL in df.columns else ['All']
    selected_attended_by = st.sidebar.multiselect("Attended by", all_attended_by, default=['All'])

    all_raised_by = ['All'] + list(df[RAISED_BY_COL].unique()) if RAISED_BY_COL in df.columns else ['All']
    selected_raised_by = st.sidebar.multiselect("Raised by", all_raised_by, default=['All'])

    all_resolved_by = ['All'] + list(df[RESOLVED_BY_COL].unique()) if RESOLVED_BY_COL in df.columns else ['All']
    selected_resolved_by = st.sidebar.multiselect("Resolved by", all_resolved_by, default=['All'])

    all_status = ['All'] + list(df[STATUS_COL].unique()) if STATUS_COL in df.columns else ['All']
    selected_status = st.sidebar.multiselect("Status", all_status, default=['All'])

    all_priority = ['All'] + list(df[PRIORITY_COL].unique()) if PRIORITY_COL in df.columns else ['All']
    selected_priority = st.sidebar.multiselect("Priority", all_priority, default=['All'])

    # Add a date range filter if 'Raised Date' column exists
    if RAISED_DATE_COL in df.columns:
        st.sidebar.markdown("---")
        st.sidebar.header("Filter by Date Range")
        # Ensure date column has no NaT values before finding min/max
        valid_dates = df[RAISED_DATE_COL].dropna()
        min_date = valid_dates.min().date()
        max_date = valid_dates.max().date()
        start_date = st.sidebar.date_input("Start Date", min_date, min_value=min_date, max_value=max_date)
        end_date = st.sidebar.date_input("End Date", max_date, min_value=min_date, max_value=max_date)

    # --- Apply Filters to the DataFrame ---
    # Start with a copy of the original dataframe to avoid modifying the cached data
    df_filtered = df.copy()

    # The logic here is: if 'All' is not selected, then filter the dataframe.
    # Otherwise, if 'All' is selected, do nothing for that specific filter.
    if 'All' not in selected_attended_by and ATTENDED_BY_COL in df_filtered.columns:
        df_filtered = df_filtered[df_filtered[ATTENDED_BY_COL].isin(selected_attended_by)]

    if 'All' not in selected_raised_by and RAISED_BY_COL in df_filtered.columns:
        df_filtered = df_filtered[df_filtered[RAISED_BY_COL].isin(selected_raised_by)]

    if 'All' not in selected_resolved_by and RESOLVED_BY_COL in df_filtered.columns:
        df_filtered = df_filtered[df_filtered[RESOLVED_BY_COL].isin(selected_resolved_by)]

    if 'All' not in selected_status and STATUS_COL in df_filtered.columns:
        df_filtered = df_filtered[df_filtered[STATUS_COL].isin(selected_status)]

    if 'All' not in selected_priority and PRIORITY_COL in df_filtered.columns:
        df_filtered = df_filtered[df_filtered[PRIORITY_COL].isin(selected_priority)]

    # Apply date filter if the widgets were created
    if RAISED_DATE_COL in df.columns and 'start_date' in locals():
        if start_date > end_date:
            st.sidebar.error("Error: Start date cannot be after end date.")
        else:
            df_filtered = df_filtered[(df_filtered[RAISED_DATE_COL].dt.date >= start_date) & (df_filtered[RAISED_DATE_COL].dt.date <= end_date)]

    # --- Main Page ---
    st.title("VibeBoard: Team Performance Intelligence")
    st.markdown("---")

    # --- KPI & Status Chart Section ---
    kpi_col, status_chart_col, priority_chart_col = st.columns([2, 1, 1])

    with kpi_col:
        st.subheader("Key Performance Indicators")
        # Define what statuses are considered "closed" or "resolved".
        # This makes the KPI calculation more accurate than relying on dates alone.
        CLOSED_STATUSES = ['completed', 'resolved', 'closed','Closed','Completed','Resolved']

        # --- Calculate KPIs from the filtered dataframe ---
        total_tasks = len(df_filtered)

        if STATUS_COL in df_filtered.columns:
            # More accurate calculation based on the 'status' column
            resolved_tasks = df_filtered[df_filtered[STATUS_COL].isin(CLOSED_STATUSES)].shape[0]
            open_tasks = total_tasks - resolved_tasks
        else:
            # Fallback to old logic if status column doesn't exist for some reason
            resolved_tasks = df_filtered[RESOLVED_DATE_COL].notna().sum() if RESOLVED_DATE_COL in df_filtered.columns else 0
            open_tasks = total_tasks - resolved_tasks

        # Display KPIs vertically
        st.metric(label="Total Tasks", value=f"{total_tasks:,}")
        st.metric(label="Open Tasks", value=f"{open_tasks:,}")
        st.metric(label="Resolved Tasks", value=f"{resolved_tasks:,}")

    with status_chart_col:
        if STATUS_COL in df_filtered.columns:
            status_counts = df_filtered[STATUS_COL].value_counts()
            fig_status = px.pie(
                status_counts, names=status_counts.index, values=status_counts.values,
                title="Tasks by Status",
                hole=0.5, 
                color_discrete_sequence=px.colors.sequential.Plasma_r
            )
            # Update layout for a cleaner look in the column
            fig_status.update_layout(margin=dict(l=20, r=20, t=40, b=20), showlegend=False)
            st.plotly_chart(fig_status, use_container_width=True)

    with priority_chart_col:
        if PRIORITY_COL in df_filtered.columns:
            priority_counts = df_filtered[PRIORITY_COL].value_counts()
            fig_priority = px.pie(
                priority_counts,
                names=priority_counts.index,
                values=priority_counts.values,
                title="Tasks by Priority",
                hole=0.5,
                color_discrete_sequence=px.colors.sequential.RdBu
            )
            fig_priority.update_layout(margin=dict(l=20, r=20, t=40, b=20), showlegend=False)
            st.plotly_chart(fig_priority, use_container_width=True)

    st.markdown("---")

    # --- Charts Section ---
    st.subheader("Team Workload Analysis")
    
    chart1, chart2 = st.columns(2)

    with chart1:
        # Chart for tasks RAISED
        if RAISED_BY_COL in df_filtered.columns:
            tasks_raised_count = df_filtered[RAISED_BY_COL].value_counts().reset_index()
            tasks_raised_count.columns = ['person', 'task_count']

            fig_raised = px.bar(tasks_raised_count,
                         x='task_count',
                         y='person',
                         orientation='h',
                         title="Tasks Raised by Team Member",
                         labels={'person': 'Team Member', 'task_count': 'Number of Tasks Raised'},
                         text='task_count')
            # Sort bars and style the text on the bars for clarity
            fig_raised.update_layout(yaxis={'categoryorder':'total ascending'})
            fig_raised.update_traces(texttemplate='<b>%{text}</b>', textposition='outside', textangle=0)
            st.plotly_chart(fig_raised, use_container_width=True)

    with chart2:
        # Chart for tasks RESOLVED
        if RESOLVED_BY_COL in df_filtered.columns:
            # Count tasks, ignoring unresolved tickets (which are NaN)
            tasks_resolved_count = df_filtered[RESOLVED_BY_COL].dropna().value_counts().reset_index()
            tasks_resolved_count.columns = ['person', 'task_count']

            # Clean up names like 'ResolvedByAUT_Scripting_Issue' for better presentation
            if 'person' in tasks_resolved_count.columns:
                tasks_resolved_count['person'] = tasks_resolved_count['person'].str.replace('ResolvedBy', '', regex=False)

            fig_resolved = px.bar(tasks_resolved_count,
                         x='task_count',
                         y='person',
                         orientation='h',
                         title="Task resolved by issue",
                         labels={'person': 'issues', 'task_count': 'No of tasks raised'},
                         text='task_count')
            # Sort bars and style the text on the bars for clarity
            fig_resolved.update_layout(yaxis={'categoryorder':'total ascending'})
            fig_resolved.update_traces(texttemplate='<b>%{text}</b>', textposition='outside', textangle=0)
            st.plotly_chart(fig_resolved, use_container_width=True)

    st.markdown("---")
    st.dataframe(df_filtered)
    