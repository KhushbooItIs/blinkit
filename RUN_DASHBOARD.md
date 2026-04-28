# 🚀 Running the SOV Dashboard

## Quick Start

### 1. First, generate data by running the analyzer:
```bash
python sov_analyzer.py
```

This will create reports in the `./reports/` folder.

### 2. Install dashboard dependencies:
```bash
pip install streamlit pandas plotly
```

### 3. Launch the dashboard:
```bash
streamlit run dashboard.py
```

The dashboard will open in your browser at `http://localhost:8501`

---

## Dashboard Features

### 📈 Key Metrics
- Total products analyzed
- Sponsored vs Organic counts
- Average Share of Voice

### 📊 Visualizations
1. **SOV by Location** - Bar chart showing which locations have highest SOV
2. **Sponsored vs Organic Distribution** - Pie chart of ad types
3. **Top Brands by SOV** - Horizontal bar chart of leading brands
4. **SOV by Keyword** - Bar chart showing performance by search term
5. **Heatmap** - Location × Keyword SOV matrix

### 📋 Product Listing
- Filterable table of all products found
- Shows rank, sponsored/organic, name, brand, price, location
- Download filtered data as CSV

### 📊 SOV Metrics Table
- Detailed metrics per brand/keyword/location
- Shows first fold count, average ranks
- Sortable and filterable

### 🔍 Filters (Sidebar)
- **Keyword** - Filter by search term
- **Location** - Filter by city/area
- **Ad Type** - Show all, sponsored only, or organic only
- **Brand** - Filter by specific brand
- **Rank Range** - Slider to filter by product position

---

## Tips

1. **Run analysis multiple times** to see trends over time
2. **Use filters** to drill down into specific markets
3. **Export filtered data** for presentations using the download button
4. **Compare locations** using the heatmap to see geographic variations
5. **Identify gaps** - If a brand has low SOV in valuable areas, reallocate ad spend

---

## Example Use Cases

### For dclutrr Interview:
1. Show the dashboard
2. Explain: "This visualizes SOV across pincodes - you can see Brand X dominates South Delhi but is weak in Bangalore"
3. Point to heatmap: "The heatmap shows geographic SOV patterns at a glance"
4. Filter to sponsored only: "Here's where ad spend is actually appearing"

### For Brand Analysis:
1. Filter by brand name
2. Check SOV percentage across locations
3. Compare sponsored vs organic presence
4. Download data for client reports

---

## Keyboard Shortcuts

- `R` - Rerun the app
- `C` - Clear cache and reload data
- `Ctrl+Shift+R` - Force refresh

---

## Troubleshooting

### "No data found" error
- Run `python sov_analyzer.py` first to generate data
- Check that `./reports/` folder exists with CSV files

### Dashboard not updating
- Press `R` to rerun
- Or press `C` to clear cache

### Port already in use
```bash
streamlit run dashboard.py --server.port 8502
```

---

## Customization

Edit `dashboard.py` to:
- Change color schemes (line with `color_discrete_map`)
- Add more visualizations
- Modify filters
- Adjust chart types

Example - Change pie chart colors:
```python
color_discrete_map={'Sponsored': '#YOUR_COLOR', 'Organic': '#YOUR_COLOR'}
```
