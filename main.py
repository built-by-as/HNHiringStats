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


@st.cache_data
def load_stock_data(csv_path):
    """Load and process stock data."""
    try:
        df_stock = pd.read_csv(csv_path)
        
        # Parse dates - format is like "Nov 1 2025"
        df_stock['date_parsed'] = pd.to_datetime(df_stock['Date'], format='%b %d %Y')
        df_stock['year'] = df_stock['date_parsed'].dt.year
        df_stock['month'] = df_stock['date_parsed'].dt.month_name()
        df_stock['date'] = df_stock['month'] + ' ' + df_stock['year'].astype(str)
        
        # Sort by date
        df_stock = df_stock.sort_values('date_parsed').reset_index(drop=True)
        
        return df_stock
    except FileNotFoundError:
        return None


def main():
    st.set_page_config(
        page_title="HN Hiring Stats",
        layout="wide",
        initial_sidebar_state="collapsed"  # Better for mobile
    )
    
    st.title("📊 HN Hiring Stats")
    st.markdown("Tracking comment trends in HackerNews 'Who's Hiring' threads over time")
    
    # Add mobile-friendly styling
    st.markdown("""
    <style>
    /* Better mobile spacing */
    @media (max-width: 768px) {
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
            padding-top: 1rem;
        }
        h1 {
            font-size: 1.8rem !important;
        }
        h2 {
            font-size: 1.3rem !important;
        }
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Get the CSV path
    csv_path = Path(__file__).parent / "data.csv"
    
    if not csv_path.exists():
        st.error(f"CSV file not found at {csv_path}. Please create it with the required columns.")
        return
    
    # Add controls
    col1, col2, col3 = st.columns([1, 2, 2])
    with col1:
        if st.button("🔄 Refresh"):
            st.cache_data.clear()
            st.rerun()
    with col2:
        smooth_data = st.checkbox("Smooth data (recommended for mobile)", value=True, 
                                   help="Applies 3-month rolling average to reduce noise")
    with col3:
        log_scale = st.checkbox("Logarithmic scale", value=False,
                               help="Use log scale to better compare percentage changes")
    
    # Load data
    with st.spinner("Loading data..."):
        df = load_and_process_data(str(csv_path))
        
        # Load stock data
        stock_path = Path(__file__).parent / "stock_data.csv"
        df_stock = load_stock_data(str(stock_path))
    
    # Create the line chart (only with non-NaN values)
    st.subheader("Comment Trends Over Time")
    
    # Filter out rows with NaN values for plotting
    df_plot = df.dropna(subset=['who_is_hiring_comments', 'who_wants_to_be_hired_comments']).copy()
    
    if len(df_plot) == 0:
        st.info("No data to plot yet. Add comment counts to the CSV file.")
    else:
        # Conditionally apply smoothing based on checkbox
        if smooth_data:
            # Apply 3-month rolling average for smoother trends
            window_size = 3
            df_plot['hiring_display'] = df_plot['who_is_hiring_comments'].rolling(window=window_size, center=True).mean()
            df_plot['wants_display'] = df_plot['who_wants_to_be_hired_comments'].rolling(window=window_size, center=True).mean()
            
            # Fill NaN values at the edges with original values
            df_plot['hiring_display'].fillna(df_plot['who_is_hiring_comments'], inplace=True)
            df_plot['wants_display'].fillna(df_plot['who_wants_to_be_hired_comments'], inplace=True)
        else:
            # Use original data
            df_plot['hiring_display'] = df_plot['who_is_hiring_comments']
            df_plot['wants_display'] = df_plot['who_wants_to_be_hired_comments']
        
        fig = go.Figure()
        
        # Add "Who's Hiring" line
        fig.add_trace(go.Scatter(
            x=df_plot['date'],
            y=df_plot['hiring_display'],
            mode='lines',
            name="Who's Hiring",
            line=dict(color='#ff6b6b', width=3),
            hovertemplate='<b>%{x}</b><br>Comments: %{y:,.0f}<extra></extra>'
        ))
        
        # Add "Who Wants to be Hired" line
        fig.add_trace(go.Scatter(
            x=df_plot['date'],
            y=df_plot['wants_display'],
            mode='lines',
            name="Who Wants to be Hired",
            line=dict(color='#4ecdc4', width=3),
            hovertemplate='<b>%{x}</b><br>Comments: %{y:,.0f}<extra></extra>'
        ))
        
        # Add stock data if available
        if df_stock is not None:
            # Filter stock data to only dates that exist in HN data
            stock_filtered = df_stock[df_stock['date'].isin(df_plot['date'])].copy()
            
            if len(stock_filtered) > 0:
                if smooth_data:
                    # Apply smoothing to stock data as well
                    stock_filtered['high_smoothed'] = stock_filtered['High'].rolling(window=3, center=True).mean()
                    stock_filtered['high_smoothed'].fillna(stock_filtered['High'], inplace=True)
                    y_data = stock_filtered['high_smoothed']
                else:
                    y_data = stock_filtered['High']
                
                fig.add_trace(go.Scatter(
                    x=stock_filtered['date'],
                    y=y_data,
                    mode='lines',
                    name="Stock High",
                    line=dict(color='#ffd700', width=2.5),
                    yaxis='y2',
                    hovertemplate='<b>%{x}</b><br>Price: $%{y:.2f}<extra></extra>'
                ))
        
        # Update layout with mobile-friendly settings
        fig.update_layout(
            title=dict(
                text="HackerNews Hiring Thread Comments Over Time",
                font=dict(size=16)
            ),
            xaxis=dict(
                title="Month",
                showgrid=True,
                gridcolor='lightgray',
                # Show fewer tick labels on x-axis for better mobile experience
                nticks=10
            ),
            yaxis=dict(
                title="Number of Comments",
                showgrid=True,
                gridcolor='lightgray',
                side='left',
                type='log' if log_scale else 'linear'
            ),
            yaxis2=dict(
                title="Stock Price ($)",
                overlaying='y',
                side='right',
                showgrid=False,
                type='log' if log_scale else 'linear'
            ) if df_stock is not None else {},
            hovermode='x unified',
            template='plotly_white',
            height=600,  # Taller chart for better visibility
            legend=dict(
                orientation="h",  # Horizontal legend works better on mobile
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5
            ),
            margin=dict(l=10, r=50, t=80, b=10),  # More space on right for secondary axis
            # Enable touch interactions
            dragmode='pan'
        )
        
        # Update x-axis to show dates at an angle for better readability
        fig.update_xaxes(tickangle=-45)
        
        st.plotly_chart(fig, use_container_width=True, config={
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToRemove': ['select2d', 'lasso2d'],
            'scrollZoom': True
        })
        
        # Display some statistics (better mobile layout)
        st.markdown("---")
        st.subheader("Summary Statistics")
        
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            avg_hiring = df_plot['who_is_hiring_comments'].mean()
            st.metric(
                "Avg Hiring",
                f"{avg_hiring:.0f}" if not pd.isna(avg_hiring) else "N/A",
                help="Average comments on 'Who's Hiring' threads"
            )
        
        with col2:
            avg_wants = df_plot['who_wants_to_be_hired_comments'].mean()
            st.metric(
                "Avg Wants Hired",
                f"{avg_wants:.0f}" if not pd.isna(avg_wants) else "N/A",
                help="Average comments on 'Who Wants to be Hired' threads"
            )
        
        with col3:
            total_comments = df_plot['who_is_hiring_comments'].sum() + df_plot['who_wants_to_be_hired_comments'].sum()
            st.metric(
                "Total Comments",
                f"{total_comments:,}" if not pd.isna(total_comments) else "N/A",
                help="Total comments tracked across all threads"
            )


if __name__ == "__main__":
    main()
