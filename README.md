# Blinkit Share of Voice (SOV) Ad-Spend Auditor

**Analyze sponsored vs organic product placements across different dark store catchments on Blinkit**

**Uses Web/Logged-Out Flow - No Authentication Required!** ✨

## 🎯 What This Does

This tool helps brands and advertisers:
- **Track Share of Voice (SOV)** - See what % of top slots your brand occupies for key search terms
- **Compare Across Locations** - Analyze performance in different cities/pincodes
- **Identify Ad Spend Effectiveness** - Are you getting the sponsored slots you paid for?
- **Competitive Intelligence** - See which brands dominate specific keywords and locations

### Example Output
```
Brand X occupies 40% of the first fold for 'shampoo' in South Delhi
Brand X occupies only 10% in Bangalore for the same keyword
```

## 🏗️ Technical Approach

### How It Works
1. **Location Spoofing**: Uses `lat`/`lon` headers to simulate requests from different dark store catchments
2. **Web/Public API**: Uses Blinkit's logged-out web endpoints - no authentication needed!
3. **Sponsored Detection**: Identifies sponsored products via the `badge: "ad"` or `is_ad` attribute
4. **Ranking Analysis**: Tracks both organic and sponsored rankings
5. **SOV Calculation**: Measures share of voice as: `(appearances in top 12) / 12 * 100`

### Key APIs Used
- **Base URL**: `https://blinkit.com` (web endpoints)
- **Search Endpoint**: `/v2/search?q={keyword}`
- **Headers**: `lat`, `lon`, `user-agent`, `app_client: consumer_web`
- **No Auth Required**: Uses public logged-out flow

## 📦 Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Analysis (No Credentials Needed!)

Since we're using the **web/logged-out flow**, you don't need to extract any API credentials!

Edit `config.json`:
```json
{
  "auth_key": "",
  "proxy_url": null,
  "max_pages": 3,
  "keywords": ["protein bars", "shampoo"],
  "locations": [
    {
      "name": "South Delhi - Hauz Khas",
      "lat": 28.5494,
      "lon": 77.2001
    }
  ]
}
```

**Configuration Options:**
- `auth_key`: Leave empty (optional, web flow doesn't require it)
- `proxy_url`: Optional proxy URL (for avoiding rate limits)
- `max_pages`: Number of pages to scrape per keyword/location (default: 3)
- `keywords`: List of search terms to analyze
- `locations`: List of lat/lon coordinates with names

## 🚀 Usage

### Basic Run
```bash
python sov_analyzer.py
```

This will:
1. Search for each keyword at each location
2. Identify sponsored vs organic placements
3. Calculate SOV metrics
4. Generate reports in `./reports/` directory

### Output Files

**1. Placements CSV** (`placements_TIMESTAMP.csv`)
- Every product found, with:
  - Product ID, name, brand
  - Rank (overall), organic_rank, sponsored_rank
  - Is sponsored? (True/False)
  - Location, keyword, price

**2. SOV Metrics CSV** (`sov_metrics_TIMESTAMP.csv`)
- Per-brand metrics:
  - Total appearances
  - Sponsored vs organic count
  - Average ranks
  - First fold count (top 12)
  - SOV percentage

**3. Summary JSON** (`sov_summary_TIMESTAMP.json`)
- Complete analysis with nested structure
- Summary grouped by keyword
- Top brands per location

### Console Output Example
```
🚀 Blinkit SOV Ad-Spend Auditor (Web/Logged-Out Flow)
================================================================================

📊 Analyzing 2 keywords across 2 locations

🔍 Searching for: protein bars
📍 Location: South Delhi - Hauz Khas (28.5494, 77.2001)
  Searching with URL: https://blinkit.com/v2/search?q=protein bars
  Fetching page 1 for 'protein bars' at South Delhi - Hauz Khas...
  Found 24 products

📈 Calculating SOV metrics...

================================================================================
SHARE OF VOICE SUMMARY
================================================================================

📍 Keyword: protein bars
--------------------------------------------------------------------------------

  Location: South Delhi - Hauz Khas | Brand: Yoga Bar
  SOV: 33.33% | First Fold: 4/12
  Total: 8 (Sponsored: 3, Organic: 5)
  Avg Sponsored Rank: 2.67
  Avg Organic Rank: 15.2

  Location: Bangalore - Koramangala | Brand: Yoga Bar
  SOV: 8.33% | First Fold: 1/12
  Total: 5 (Sponsored: 1, Organic: 4)
  Avg Sponsored Rank: 5.0
  Avg Organic Rank: 18.5
```

## 📊 Understanding SOV Metrics

### Share of Voice (SOV) Percentage
- **Formula**: `(First Fold Count / 12) * 100`
- **First Fold** = Top 12 positions (typical mobile screen)
- **Example**: If Brand X appears 4 times in top 12 → SOV = 33.33%

### Why This Matters
1. **Ad Effectiveness**: Are your sponsored slots appearing in high-value pincodes?
2. **Geographic Variations**: Performance varies dramatically by location
3. **Competitive Landscape**: See which brands dominate each market
4. **Budget Optimization**: Reallocate spend from low-SOV to high-SOV areas

## 🎓 For dclutrr Interviews

### What This Demonstrates

**1. Technical Skills**
- ✅ Header spoofing for location simulation (lat/lon)
- ✅ Web API analysis (logged-out flow)
- ✅ Data extraction and transformation
- ✅ Metric calculation and reporting
- ✅ No authentication needed - clean public API approach

**2. Business Understanding**
- ✅ Share of Voice concept
- ✅ Ad spend optimization
- ✅ Geographic market analysis
- ✅ Competitive intelligence

**3. Quick Commerce Domain Knowledge**
- ✅ Dark store catchment areas
- ✅ Pincode-level targeting
- ✅ Sponsored vs organic dynamics
- ✅ Platform-specific ad formats

### Talking Points
- "I built a SOV calculator that simulates requests from different dark stores to measure ad effectiveness"
- "The tool identifies geographic disparities - e.g., a brand paying for sponsored slots but only getting 10% SOV in certain areas"
- "This provides actionable insights for ad budget reallocation across pincodes"

## 🔧 Advanced Usage

### Adding More Locations
Get coordinates from [latlong.net](https://www.latlong.net/):
```json
{
  "name": "Custom Location Name",
  "lat": 28.1234,
  "lon": 77.5678
}
```

### Using a Proxy
To avoid rate limits, use BrightData or similar:
```json
{
  "proxy_url": "http://username:password@proxy-server:port"
}
```

### Modifying Max Pages
- Each page typically has ~12 products
- `max_pages: 3` = ~36 products analyzed
- More pages = better data but slower execution

## 🐛 Troubleshooting

### "No products found"
- The search endpoint URL may have changed
- Check response structure: add print statements to see JSON response
- Try a different keyword

### "403 Forbidden"
- You're being rate limited
- Add a proxy URL in config.json
- Increase sleep time between requests (edit `time.sleep()` in code)

### "No products found"
- Location might not have Blinkit service
- Try a different lat/lon
- Verify the location is within a Blinkit serviceable area

## 📝 Notes

- API credentials may expire periodically
- Blinkit may update their API - monitor for changes
- Respect rate limits to avoid blocking
- This is for research/analysis purposes only

## 🚀 Next Steps

**Enhancements You Could Add:**
1. **Time-based Analysis**: Track SOV changes over time
2. **Price Monitoring**: Correlate SOV with pricing strategies
3. **Category Analysis**: Extend to PLP (category pages)
4. **Visualization**: Add charts/graphs for reports
5. **Database Integration**: Store historical data for trend analysis
6. **Alerts**: Notify when SOV drops below threshold

## 📄 License

For educational and research purposes. Use responsibly.
