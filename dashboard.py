"""
Blinkit SOV Dashboard - Trend Visualization & Product Listing
Run with: streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
from datetime import datetime

# Page config
st.set_page_config(
    page_title="Blinkit SOV Dashboard",
    page_icon="📊",
    layout="wide"
)

# Title
st.title("📊 Blinkit Share of Voice Dashboard")
st.markdown("---")

# Load data function
@st.cache_data
def load_latest_data():
    """Load the most recent SOV data"""
    reports_dir = Path("./reports")

    if not reports_dir.exists():
        return None, None, None, None

    # Find latest files
    placement_files = sorted(reports_dir.glob("placements_*.csv"), reverse=True)
    metrics_files = sorted(reports_dir.glob("sov_metrics_*.csv"), reverse=True)
    summary_files = sorted(reports_dir.glob("sov_summary_*.json"), reverse=True)
    feed_files = sorted(reports_dir.glob("homepage_feed_*.csv"), reverse=True)

    if not placement_files or not metrics_files:
        return None, None, None, None

    # Load data
    placements_df = pd.read_csv(placement_files[0])
    metrics_df = pd.read_csv(metrics_files[0])

    summary = None
    if summary_files:
        with open(summary_files[0], 'r') as f:
            summary = json.load(f)

    # Load homepage feed data if available
    feed_df = None
    if feed_files:
        feed_df = pd.read_csv(feed_files[0])

    return placements_df, metrics_df, summary, feed_df

# Load data
placements_df, metrics_df, summary, feed_df = load_latest_data()

if placements_df is None:
    st.error("⚠️ No search data found! Please run `python sov_analyzer.py` first to generate reports.")
    st.stop()

# Check if feed data is available
has_feed_data = feed_df is not None and len(feed_df) > 0

# Sidebar - Data Source Selection
st.sidebar.header("📊 Data Source")
data_source = st.sidebar.radio(
    "View",
    ["Search SOV", "Homepage Feed", "Combined View"] if has_feed_data else ["Search SOV"],
    help="Search SOV analyzes search results. Homepage Feed shows homepage placements."
)

# Sidebar filters
st.sidebar.header("🔍 Filters")

# Keyword filter
keywords = ["All"] + sorted(placements_df['keyword'].unique().tolist())
selected_keyword = st.sidebar.selectbox("Keyword", keywords)

# Location filter
locations = ["All"] + sorted(placements_df['location'].unique().tolist())
selected_location = st.sidebar.selectbox("Location", locations)

# Sponsored/Organic filter
ad_type = st.sidebar.radio("Ad Type", ["All", "Sponsored", "Organic"])

# Brand filter
brands = ["All"] + sorted(placements_df['brand'].unique().tolist())
selected_brand = st.sidebar.selectbox("Brand", brands)

# Apply filters
filtered_df = placements_df.copy()
if selected_keyword != "All":
    filtered_df = filtered_df[filtered_df['keyword'] == selected_keyword]
if selected_location != "All":
    filtered_df = filtered_df[filtered_df['location'] == selected_location]
if ad_type == "Sponsored":
    filtered_df = filtered_df[filtered_df['is_sponsored'] == True]
elif ad_type == "Organic":
    filtered_df = filtered_df[filtered_df['is_sponsored'] == False]
if selected_brand != "All":
    filtered_df = filtered_df[filtered_df['brand'] == selected_brand]

# Filter metrics similarly
filtered_metrics = metrics_df.copy()
if selected_keyword != "All":
    filtered_metrics = filtered_metrics[filtered_metrics['keyword'] == selected_keyword]
if selected_location != "All":
    filtered_metrics = filtered_metrics[filtered_metrics['location'] == selected_location]
if selected_brand != "All":
    filtered_metrics = filtered_metrics[filtered_metrics['brand'] == selected_brand]

# === TOP METRICS ===
st.header("📈 Key Metrics")
col1, col2, col3, col4 = st.columns(4)

with col1:
    total_products = len(filtered_df)
    st.metric("Total Products", f"{total_products:,}")

with col2:
    sponsored_count = len(filtered_df[filtered_df['is_sponsored'] == True])
    sponsored_pct = (sponsored_count / total_products * 100) if total_products > 0 else 0
    st.metric("Sponsored", f"{sponsored_count}", f"{sponsored_pct:.1f}%")

with col3:
    organic_count = len(filtered_df[filtered_df['is_sponsored'] == False])
    organic_pct = (organic_count / total_products * 100) if total_products > 0 else 0
    st.metric("Organic", f"{organic_count}", f"{organic_pct:.1f}%")

with col4:
    avg_sov = filtered_metrics['sov_percentage'].mean() if len(filtered_metrics) > 0 else 0
    st.metric("Avg SOV", f"{avg_sov:.1f}%")

st.markdown("---")

# === VISUALIZATIONS ===
st.header("📊 Visualizations")

# Two columns for charts
viz_col1, viz_col2 = st.columns(2)

with viz_col1:
    st.subheader("🎯 Share of Voice by Location")

    # Group by location and calculate SOV
    sov_by_location = filtered_metrics.groupby('location').agg({
        'sov_percentage': 'mean',
        'total_appearances': 'sum'
    }).reset_index()
    sov_by_location = sov_by_location.sort_values('sov_percentage', ascending=False)

    if len(sov_by_location) > 0:
        fig = px.bar(
            sov_by_location,
            x='location',
            y='sov_percentage',
            color='sov_percentage',
            color_continuous_scale='Blues',
            labels={'sov_percentage': 'SOV %', 'location': 'Location'},
            text='sov_percentage'
        )
        fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig.update_layout(showlegend=False, height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data to display")

with viz_col2:
    st.subheader("🏷️ Sponsored vs Organic Distribution")

    ad_dist = filtered_df.groupby('is_sponsored').size().reset_index(name='count')
    ad_dist['type'] = ad_dist['is_sponsored'].map({True: 'Sponsored', False: 'Organic'})

    if len(ad_dist) > 0:
        fig = px.pie(
            ad_dist,
            values='count',
            names='type',
            color='type',
            color_discrete_map={'Sponsored': '#FF6B6B', 'Organic': '#4ECDC4'},
            hole=0.4
        )
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data to display")

# Second row of visualizations
viz_col3, viz_col4 = st.columns(2)

with viz_col3:
    st.subheader("🎯 Top Brands by SOV")

    top_brands = filtered_metrics.nlargest(10, 'sov_percentage')[['brand', 'sov_percentage', 'location']]

    if len(top_brands) > 0:
        fig = px.bar(
            top_brands,
            x='sov_percentage',
            y='brand',
            color='location',
            orientation='h',
            labels={'sov_percentage': 'SOV %', 'brand': 'Brand'},
            text='sov_percentage'
        )
        fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig.update_layout(height=400, showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data to display")

with viz_col4:
    st.subheader("📍 SOV by Keyword")

    sov_by_keyword = filtered_metrics.groupby('keyword').agg({
        'sov_percentage': 'mean',
        'total_appearances': 'sum'
    }).reset_index()
    sov_by_keyword = sov_by_keyword.sort_values('sov_percentage', ascending=False)

    if len(sov_by_keyword) > 0:
        fig = go.Figure()
        fig.add_trace(go.Bar(
            x=sov_by_keyword['keyword'],
            y=sov_by_keyword['sov_percentage'],
            text=sov_by_keyword['sov_percentage'].round(1),
            texttemplate='%{text}%',
            textposition='outside',
            marker_color='lightseagreen'
        ))
        fig.update_layout(
            xaxis_title='Keyword',
            yaxis_title='Average SOV %',
            height=400
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data to display")

st.markdown("---")

# === HEATMAP ===
st.header("🔥 SOV Heatmap: Location × Keyword")

if len(filtered_metrics) > 0:
    # Create pivot table for heatmap
    heatmap_data = filtered_metrics.pivot_table(
        values='sov_percentage',
        index='location',
        columns='keyword',
        aggfunc='mean'
    )

    if not heatmap_data.empty:
        fig = px.imshow(
            heatmap_data,
            labels=dict(x="Keyword", y="Location", color="SOV %"),
            color_continuous_scale="RdYlGn",
            aspect="auto",
            text_auto='.1f'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Not enough data for heatmap")
else:
    st.info("No data to display")

st.markdown("---")

# === PRODUCT LISTING TABLE ===
st.header("📋 Product Listing")

# Add rank filter
rank_range = st.slider("Filter by Rank", 1, int(filtered_df['rank'].max()), (1, 50))
table_df = filtered_df[
    (filtered_df['rank'] >= rank_range[0]) &
    (filtered_df['rank'] <= rank_range[1])
].copy()

# Format for display
table_df['sponsored'] = table_df['is_sponsored'].map({True: '🎯 Sponsored', False: '📦 Organic'})
table_df['price_display'] = table_df['price'].apply(lambda x: f"₹{x:.0f}" if pd.notna(x) else "N/A")

# Display table
display_columns = ['rank', 'sponsored', 'product_name', 'brand', 'price_display', 'location', 'keyword']
column_config = {
    'rank': st.column_config.NumberColumn('Rank', format="%d"),
    'sponsored': st.column_config.TextColumn('Type'),
    'product_name': st.column_config.TextColumn('Product Name', width='large'),
    'brand': st.column_config.TextColumn('Brand'),
    'price_display': st.column_config.TextColumn('Price'),
    'location': st.column_config.TextColumn('Location'),
    'keyword': st.column_config.TextColumn('Keyword')
}

st.dataframe(
    table_df[display_columns],
    column_config=column_config,
    hide_index=True,
    use_container_width=True,
    height=400
)

# Download button
csv = table_df.to_csv(index=False)
st.download_button(
    label="📥 Download Filtered Data (CSV)",
    data=csv,
    file_name=f"blinkit_sov_filtered_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
    mime="text/csv"
)

st.markdown("---")

# === DETAILED METRICS TABLE ===
st.header("📊 SOV Metrics by Brand")

metrics_display = filtered_metrics[[
    'brand', 'keyword', 'location', 'sov_percentage',
    'total_appearances', 'sponsored_appearances', 'organic_appearances',
    'first_fold_count', 'avg_sponsored_rank', 'avg_organic_rank'
]].sort_values('sov_percentage', ascending=False)

st.dataframe(
    metrics_display,
    column_config={
        'brand': 'Brand',
        'keyword': 'Keyword',
        'location': 'Location',
        'sov_percentage': st.column_config.NumberColumn('SOV %', format="%.2f"),
        'total_appearances': st.column_config.NumberColumn('Total', format="%d"),
        'sponsored_appearances': st.column_config.NumberColumn('Sponsored', format="%d"),
        'organic_appearances': st.column_config.NumberColumn('Organic', format="%d"),
        'first_fold_count': st.column_config.NumberColumn('First Fold', format="%d"),
        'avg_sponsored_rank': st.column_config.NumberColumn('Avg Sponsor Rank', format="%.1f"),
        'avg_organic_rank': st.column_config.NumberColumn('Avg Organic Rank', format="%.1f")
    },
    hide_index=True,
    use_container_width=True,
    height=400
)

# === HOMEPAGE FEED ANALYSIS ===
if has_feed_data and data_source in ["Homepage Feed", "Combined View"]:
    st.markdown("---")
    st.header("🏠 Homepage Feed Analysis")

    # Filter feed data
    filtered_feed = feed_df.copy()
    if selected_location != "All":
        filtered_feed = filtered_feed[filtered_feed['location'] == selected_location]
    if ad_type == "Sponsored":
        filtered_feed = filtered_feed[filtered_feed['is_sponsored'] == True]
    elif ad_type == "Organic":
        filtered_feed = filtered_feed[filtered_feed['is_sponsored'] == False]
    if selected_brand != "All":
        filtered_feed = filtered_feed[filtered_feed['brand'] == selected_brand]

    # Homepage metrics
    feed_col1, feed_col2, feed_col3, feed_col4 = st.columns(4)

    with feed_col1:
        total_feed_items = len(filtered_feed)
        st.metric("Homepage Items", f"{total_feed_items:,}")

    with feed_col2:
        products_on_homepage = len(filtered_feed[filtered_feed['item_type'] == 'product'])
        st.metric("Products", f"{products_on_homepage}")

    with feed_col3:
        banners_on_homepage = len(filtered_feed[filtered_feed['item_type'] == 'banner'])
        st.metric("Banners", f"{banners_on_homepage}")

    with feed_col4:
        homepage_sponsored = len(filtered_feed[filtered_feed['is_sponsored'] == True])
        homepage_sponsored_pct = (homepage_sponsored / total_feed_items * 100) if total_feed_items > 0 else 0
        st.metric("Sponsored", f"{homepage_sponsored}", f"{homepage_sponsored_pct:.1f}%")

    # Homepage visualizations
    feed_viz_col1, feed_viz_col2 = st.columns(2)

    with feed_viz_col1:
        st.subheader("🏆 Top 10 Homepage Positions")

        top_homepage = filtered_feed[filtered_feed['item_type'] == 'product'].nsmallest(10, 'position')

        if len(top_homepage) > 0:
            top_homepage['display_name'] = top_homepage['brand'] + ' - ' + top_homepage['product_name'].str[:30]
            top_homepage['sponsored_label'] = top_homepage['is_sponsored'].map({True: '🎯 Sponsored', False: '📦 Organic'})

            fig = px.bar(
                top_homepage,
                x='position',
                y='display_name',
                color='sponsored_label',
                orientation='h',
                labels={'position': 'Position', 'display_name': 'Product'},
                color_discrete_map={'🎯 Sponsored': '#FF6B6B', '📦 Organic': '#4ECDC4'}
            )
            fig.update_layout(height=400, yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No homepage data")

    with feed_viz_col2:
        st.subheader("📍 Homepage by Location")

        feed_by_location = filtered_feed[filtered_feed['item_type'] == 'product'].groupby('location').agg({
            'product_id': 'count',
            'is_sponsored': 'sum'
        }).reset_index()
        feed_by_location.columns = ['location', 'total_products', 'sponsored_count']
        feed_by_location['organic_count'] = feed_by_location['total_products'] - feed_by_location['sponsored_count']

        if len(feed_by_location) > 0:
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name='Sponsored',
                x=feed_by_location['location'],
                y=feed_by_location['sponsored_count'],
                marker_color='#FF6B6B'
            ))
            fig.add_trace(go.Bar(
                name='Organic',
                x=feed_by_location['location'],
                y=feed_by_location['organic_count'],
                marker_color='#4ECDC4'
            ))
            fig.update_layout(barmode='stack', height=400, xaxis_title='Location', yaxis_title='Products on Homepage')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data")

    # Homepage product table
    st.subheader("📋 Homepage Product Listing")

    homepage_products = filtered_feed[filtered_feed['item_type'] == 'product'].copy()
    homepage_products['sponsored'] = homepage_products['is_sponsored'].map({True: '🎯 Sponsored', False: '📦 Organic'})
    homepage_products['price_display'] = homepage_products['price'].apply(lambda x: f"₹{x:.0f}" if pd.notna(x) else "N/A")

    display_cols = ['position', 'sponsored', 'product_name', 'brand', 'price_display', 'section_title', 'location']

    st.dataframe(
        homepage_products[display_cols].head(50),
        column_config={
            'position': st.column_config.NumberColumn('Position', format="%d"),
            'sponsored': 'Type',
            'product_name': st.column_config.TextColumn('Product', width='large'),
            'brand': 'Brand',
            'price_display': 'Price',
            'section_title': 'Section',
            'location': 'Location'
        },
        hide_index=True,
        use_container_width=True,
        height=400
    )

# === COMBINED VIEW ===
if has_feed_data and data_source == "Combined View":
    st.markdown("---")
    st.header("🔀 Search vs Homepage Comparison")

    comp_col1, comp_col2 = st.columns(2)

    with comp_col1:
        st.subheader("📊 Brand Presence: Search vs Homepage")

        # Get top brands from search
        search_brands = placements_df.groupby('brand').size().nlargest(10).reset_index(name='search_count')

        # Get homepage counts
        homepage_brand_counts = feed_df[feed_df['item_type'] == 'product'].groupby('brand').size().reset_index(name='homepage_count')

        # Merge
        comparison = search_brands.merge(homepage_brand_counts, on='brand', how='left').fillna(0)

        fig = go.Figure()
        fig.add_trace(go.Bar(name='Search', x=comparison['brand'], y=comparison['search_count'], marker_color='lightblue'))
        fig.add_trace(go.Bar(name='Homepage', x=comparison['brand'], y=comparison['homepage_count'], marker_color='coral'))
        fig.update_layout(barmode='group', height=400, xaxis_title='Brand', yaxis_title='Appearances')
        st.plotly_chart(fig, use_container_width=True)

    with comp_col2:
        st.subheader("🎯 Sponsored Rate: Search vs Homepage")

        search_sponsored_rate = (placements_df['is_sponsored'].sum() / len(placements_df) * 100) if len(placements_df) > 0 else 0
        homepage_sponsored_rate = (feed_df['is_sponsored'].sum() / len(feed_df) * 100) if len(feed_df) > 0 else 0

        comparison_data = pd.DataFrame({
            'Source': ['Search Results', 'Homepage Feed'],
            'Sponsored %': [search_sponsored_rate, homepage_sponsored_rate]
        })

        fig = px.bar(
            comparison_data,
            x='Source',
            y='Sponsored %',
            text='Sponsored %',
            color='Source',
            color_discrete_map={'Search Results': '#4ECDC4', 'Homepage Feed': '#FF6B6B'}
        )
        fig.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

# Footer
st.markdown("---")
caption_text = f"📅 Data generated: {summary['timestamp'] if summary else 'Unknown'} | Search placements: {len(placements_df):,}"
if has_feed_data:
    caption_text += f" | Homepage items: {len(feed_df):,}"
st.caption(caption_text)
