# HackerNews Hiring Statistics

A comprehensive data visualization tool that tracks and analyzes HackerNews "Who's Hiring" thread trends from 2011 to present, with optional S&P 500 comparison.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/streamlit-1.51.0+-red.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Overview

This project visualizes long-term trends in the tech job market by analyzing comment activity in HackerNews' monthly "Who's Hiring" and "Who Wants to be Hired" threads. The interactive dashboard allows you to explore hiring trends over time and optionally compare them with S&P 500 stock performance.

### Key Features

- **Interactive Visualizations**: Smooth, responsive charts with dual y-axes
- **Data Smoothing**: Optional 3-month rolling average to reduce noise
- **Logarithmic Scale**: Toggle between linear and log scale for better trend analysis
- **Mobile-Optimized**: Responsive design that works beautifully on all devices
- **Automated Data Collection**: Fetch and process HN threads automatically via API
- **Stock Market Comparison**: Overlay S&P 500 data to see correlations
- **Complete Dataset**: 174 months of data from April 2011 to November 2025

## Quick Start

### Prerequisites

- Python 3.10 or higher
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip

### Installation

1. **Clone the repository**

```bash
git clone https://github.com/yourusername/HNHiringStats.git
cd HNHiringStats/HNHiringStats
```

2. **Install dependencies**

```bash
# Using uv (recommended)
uv sync

# Or using pip
pip install -r requirements.txt
```

3. **Install Playwright browsers** (for data fetching)

```bash
uv run playwright install chromium
# Or: playwright install chromium
```

### Running the Application

**Launch the Streamlit dashboard:**

```bash
streamlit run main.py
# Or with uv: uv run streamlit run main.py
```

The app will open in your browser at `http://localhost:8501`

## Data Collection

### Fetching HackerNews Data

The project includes an automated data fetcher that collects HN thread data:

```bash
uv run python fetch_threads.py
```

This script will:

1. Search HackerNews Algolia API for hiring threads (2010-2025)
2. Filter for official threads by user "whoishiring"
3. Extract comment counts and URLs
4. Fill in missing months (second pass)
5. Generate/update `data.csv`

**Features of the data fetcher:**

- Filters out remote-specific and freelancer threads
- Two-pass system to find missing data
- Chronologically sorted output
- Handles missing months gracefully
- Proper date formatting

### Data Format

The `data.csv` contains:

- `year`: Year of the thread
- `month`: Month name (January, February, etc.)
- `hackernews_who_is_hiring_url`: URL to "Who's Hiring" thread
- `hackernews_who_wants_to_be_hired_url`: URL to "Who Wants to be Hired" thread
- `who_is_hiring_comments`: Number of comments on hiring thread
- `who_wants_to_be_hired_comments`: Number of comments on wants-to-be-hired thread

### S&P 500 Data

The `stock_data.csv` contains monthly S&P 500 data (2014-2025) with:

- Date, Open, High, Low, Close, Adj Close, Volume

## Features & Usage

### Interactive Controls

1. **Refresh**: Clear cache and reload data
2. **Smooth data**: Apply 3-month rolling average (recommended for mobile)
3. **Log scale**: Switch to logarithmic scale for percentage-based comparison

### Chart Features

- **Dual Y-Axes**: Comments on left, stock prices on right
- **Three Data Series**:
  - Red: "Who's Hiring" comments
  - Cyan: "Who Wants to be Hired" comments
  - Gold: S&P 500 High prices
- **Hover Details**: View exact values on hover
- **Pan & Zoom**: Touch-friendly navigation
- **Responsive**: Optimized for mobile and desktop

### Summary Statistics

The dashboard displays:

- Average hiring comments per thread
- Average wants-to-be-hired comments per thread
- Total comments tracked across all threads

## Project Structure

```
HNHiringStats/
├── main.py              # Streamlit dashboard application
├── fetch_threads.py     # Data collection script
├── data.csv             # HackerNews hiring thread data
├── stock_data.csv       # S&P 500 historical data
├── pyproject.toml       # Python dependencies
├── uv.lock              # Locked dependency versions
└── README.md            # This file
```

## Technical Details

### Dependencies

- **streamlit**: Web application framework
- **pandas**: Data manipulation and analysis
- **plotly**: Interactive visualization library
- **playwright**: Browser automation for web scraping
- **requests**: HTTP library for API calls

### Data Sources

1. **HackerNews Data**

   - Source: [HackerNews Algolia API](https://hn.algolia.com/api)
   - Updates: Monthly (first of each month)
   - Collection: Automated via `fetch_threads.py`

2. **Stock Data**
   - Source: S&P 500 historical data
   - Format: Monthly OHLCV data
   - File: `stock_data.csv`

## Data Analysis Insights

The visualization helps identify:

- **Hiring trends**: Peaks and valleys in tech hiring activity
- **Economic correlations**: Relationship between stock market and job market
- **Seasonal patterns**: Monthly variations in hiring activity
- **Long-term trends**: Growth or decline over years
- **Market sentiment**: "Who wants to be hired" as a proxy for job seeker activity

## Contributing

Contributions are welcome! Here are some ways to contribute:

- Report bugs or issues
- Suggest new features or improvements
- Improve documentation
- Submit pull requests

## License

This project is open source and available under the MIT License.

## Acknowledgments

- HackerNews community for the hiring threads
- HackerNews Algolia API for data access
- Streamlit for the amazing framework
- Plotly for beautiful visualizations

## Contact

For questions or suggestions, please open an issue on GitHub.

---

Built with Streamlit and Python
