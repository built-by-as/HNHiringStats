from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


@st.cache_data
def load_and_process_data(csv_path):
    """Load the CSV data."""
    df = pd.read_csv(csv_path)
    
    # Check if comment columns exist
    if 'who_is_hiring_comments' not in df.columns:
        df['who_is_hiring_comments'] = None
    if 'who_wants_to_be_hired_comments' not in df.columns:
        df['who_wants_to_be_hired_comments'] = None
    
    # Create a month number for proper sorting
    month_map = {
        'January': 1, 'February': 2, 'March': 3, 'April': 4,
        'May': 5, 'June': 6, 'July': 7, 'August': 8,
        'September': 9, 'October': 10, 'November': 11, 'December': 12
    }
    df['month_num'] = df['month'].map(month_map)
    
    # Sort by year and month
    df = df.sort_values(['year', 'month_num']).reset_index(drop=True)
    
    # Create a combined date column for plotting
    df['date'] = df['month'] + ' ' + df['year'].astype(str)
    
    return df


def main():
    st.set_page_config(page_title="HN Hiring Stats", layout="wide")
    
    st.title("HackerNews Hiring Thread Statistics")
    st.markdown("Tracking comment trends in HackerNews 'Who's Hiring' threads over time")
    
    # Get the CSV path
    csv_path = Path(__file__).parent / "data.csv"
    
    if not csv_path.exists():
        st.error(f"CSV file not found at {csv_path}. Please create it with the required columns.")
        return
    
    # Add refresh button
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
    # Load data
    with st.spinner("Loading data..."):
        df = load_and_process_data(str(csv_path))
    
    # Create the line chart (only with non-NaN values)
    st.subheader("Comment Trends Over Time")
    
    # Filter out rows with NaN values for plotting
    df_plot = df.dropna(subset=['who_is_hiring_comments', 'who_wants_to_be_hired_comments'])
    
    if len(df_plot) == 0:
        st.info("No data to plot yet. Add comment counts to the CSV file.")
    else:
        fig = go.Figure()
        
        # Add "Who's Hiring" line
        fig.add_trace(go.Scatter(
            x=df_plot['date'],
            y=df_plot['who_is_hiring_comments'],
            mode='lines+markers',
            name="Who's Hiring",
            line=dict(color='#ff6b6b', width=3),
            marker=dict(size=8)
        ))
        
        # Add "Who Wants to be Hired" line
        fig.add_trace(go.Scatter(
            x=df_plot['date'],
            y=df_plot['who_wants_to_be_hired_comments'],
            mode='lines+markers',
            name="Who Wants to be Hired",
            line=dict(color='#4ecdc4', width=3),
            marker=dict(size=8)
        ))
        
        # Update layout
        fig.update_layout(
            title="HackerNews Hiring Thread Comments Over Time",
            xaxis_title="Month",
            yaxis_title="Number of Comments",
            hovermode='x unified',
            template='plotly_white',
            height=500,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01
            )
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Display some statistics
        col1, col2, col3 = st.columns(3)
        
        with col1:
            avg_hiring = df_plot['who_is_hiring_comments'].mean()
            st.metric(
                "Avg Who's Hiring Comments",
                f"{avg_hiring:.0f}" if not pd.isna(avg_hiring) else "N/A"
            )
        
        with col2:
            avg_wants = df_plot['who_wants_to_be_hired_comments'].mean()
            st.metric(
                "Avg Who Wants to be Hired Comments",
                f"{avg_wants:.0f}" if not pd.isna(avg_wants) else "N/A"
            )
        
        with col3:
            total_comments = df_plot['who_is_hiring_comments'].sum() + df_plot['who_wants_to_be_hired_comments'].sum()
            st.metric(
                "Total Comments Tracked",
                f"{total_comments:,}" if not pd.isna(total_comments) else "N/A"
            )


if __name__ == "__main__":
    main()
