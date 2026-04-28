"""
Blinkit Share of Voice (SOV) Ad-Spend Auditor - Web/Logged-Out Flow
Analyzes sponsored vs organic product rankings across different locations
Uses public web APIs - no authentication required
"""

import json
import time
from curl_cffi import requests
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict
import csv
import os


@dataclass
class ProductPlacement:
    """Represents a product's placement in search results"""
    product_id: str
    product_name: str
    brand: str
    rank: int
    is_sponsored: bool
    organic_rank: Optional[int]
    sponsored_rank: Optional[int]
    price: Optional[float]
    widget_type: str
    location: str
    keyword: str


@dataclass
class SOVMetrics:
    """Share of Voice metrics for a brand"""
    brand: str
    keyword: str
    location: str
    total_appearances: int
    sponsored_appearances: int
    organic_appearances: int
    avg_sponsored_rank: Optional[float]
    avg_organic_rank: Optional[float]
    first_fold_count: int  # Appearances in top 12 positions
    sov_percentage: float  # Share of voice as percentage


class BlinkitSOVAnalyzer:
    """Analyzes Share of Voice for Blinkit search results using web APIs"""

    BASE_URL = "https://blinkit.com"
    SEARCH_API = f"{BASE_URL}/v1/layout/search"

    # Exact headers from your curl request (without content-length - let it be auto-calculated)
    HEADERS_TEMPLATE = {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9,hi;q=0.8,ko;q=0.7,de-AT;q=0.6,de;q=0.5",
        "access_token": "null",
        "app_client": "consumer_web",
        "app_version": "1010101010",
        "content-type": "application/json",
        "dnt": "1",
        "origin": "https://blinkit.com",
        "priority": "u=1, i",
        "sec-ch-ua": '"Google Chrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36",
        "web_app_version": "1008010016",
        "rn_bundle_version": "1009003012",
    }

    # Auth key from your curl
    DEFAULT_AUTH_KEY = "c761ec3633c22afad934fb17a66385c1c06c5472b4898b866b7306186d0bb477"

    def __init__(self, auth_key: Optional[str] = None, proxy_url: Optional[str] = None):
        """
        Initialize SOV Analyzer

        Args:
            auth_key: Optional Blinkit web auth key (uses default if not provided)
            proxy_url: Optional proxy URL
        """
        import uuid
        self.auth_key = auth_key or self.DEFAULT_AUTH_KEY
        self.proxy_url = proxy_url
        # Use curl-cffi session with Chrome impersonation
        self.session = requests.Session()
        self.session_uuid = str(uuid.uuid4())
        self.device_id = "cb5e196eeb146e81"
        self.impersonate = "chrome120"  # Impersonate Chrome 120

    def _get_headers(self, lat: float, lon: float, keyword: str = "") -> Dict:
        """Generate headers with location spoofing"""
        headers = self.HEADERS_TEMPLATE.copy()
        headers.update({
            "lat": str(lat),
            "lon": str(lon),
            "auth_key": self.auth_key,
            "device_id": self.device_id,
            "session_uuid": self.session_uuid,
        })

        # Update referer for search
        if keyword:
            from urllib.parse import quote
            headers["referer"] = f"https://blinkit.com/s/?q={quote(keyword)}"

        return headers

    def _initialize_session(self, lat: float, lon: float):
        """Initialize session by visiting homepage first (mimics browser behavior)"""
        try:
            # Visit homepage to get initial cookies with browser impersonation
            headers = {
                "user-agent": self.HEADERS_TEMPLATE["user-agent"],
                "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            }
            response = self.session.get(
                "https://blinkit.com",
                headers=headers,
                timeout=10,
                impersonate=self.impersonate
            )
            print(f"  Initialized session (status: {response.status_code})")
        except Exception as e:
            print(f"  Warning: Could not initialize session: {e}")

    def _set_cookies(self, lat: float, lon: float):
        """Set cookies including location cookies"""
        import uuid

        cookies = {
            "gr_1_deviceId": str(uuid.uuid4()),
            "gr_1_locality": "Custom Location",
            "gr_1_lat": str(lat),
            "gr_1_lon": str(lon),
            "_ga": f"GA1.2.{int(time.time())}",
            "_gid": f"GA1.2.{int(time.time())}",
        }

        for key, value in cookies.items():
            self.session.cookies.set(key, value, domain=".blinkit.com")

    def search_products(
        self,
        keyword: str,
        lat: float,
        lon: float,
        location_name: str,
        max_pages: int = 5
    ) -> List[ProductPlacement]:
        """
        Search for products using web API and extract placements

        Args:
            keyword: Search keyword
            lat: Latitude
            lon: Longitude
            location_name: Human-readable location name
            max_pages: Maximum pages to scrape (default 5)

        Returns:
            List of ProductPlacement objects
        """
        placements = []

        # Initialize session (visit homepage first)
        self._initialize_session(lat, lon)

        # Set location cookies
        self._set_cookies(lat, lon)

        headers = self._get_headers(lat, lon, keyword)

        rank = 1
        organic_rank = 1
        sponsored_rank = 1
        page_index = 0
        offset = 0
        limit = 12

        # Initial search parameters (matching the curl format)
        params = {
            "q": keyword,
            "actual_query": keyword,
            "search_type": "type_to_search",
            "search_method": "basic",
            "limit": limit,
        }

        proxies = {"http": self.proxy_url, "https": self.proxy_url} if self.proxy_url else None

        print(f"  Searching: {self.SEARCH_API}")
        print(f"  Cookies set with lat={lat}, lon={lon}")

        while page_index < max_pages:
            try:
                # Update pagination params
                if page_index > 0:
                    params.update({
                        "offset": offset,
                        "page_index": page_index,
                        "last_snippet_type": "product_card_snippet_type_2",
                        "last_widget_type": "listing_container",
                    })

                print(f"  Page {page_index + 1} (offset={offset}) for '{keyword}' at {location_name}...")

                # Use data="" instead of json={} to send truly empty body
                response = self.session.post(
                    self.SEARCH_API,
                    params=params,
                    headers=headers,
                    data="",  # Empty body (not JSON)
                    proxies=proxies,
                    timeout=30,
                    impersonate=self.impersonate  # Impersonate Chrome browser
                )

                if response.status_code != 200:
                    print(f"  Warning: Got status {response.status_code}")
                    print(f"  Response preview: {response.text[:300]}")
                    break

                data = response.json()

                # Extract product snippets
                response_data = data.get("response", {})
                snippets = response_data.get("snippets", [])

                if not snippets:
                    print(f"  No more products found")
                    break

                products_found = False

                # Process each snippet
                for snippet in snippets:
                    widget_type = snippet.get("widget_type", "")

                    # Focus on product cards
                    if widget_type not in ["product_card_snippet_type_2", "listing_container"]:
                        continue

                    products_found = True
                    snippet_data = snippet.get("data", {})
                    tracking = snippet.get("tracking", {})

                    # Handle variants
                    variants = snippet_data.get("variant_list", [])
                    if not variants:
                        # Single product
                        variants = [{"data": snippet_data, "tracking": tracking}]

                    for variant_item in variants:
                        variant = variant_item.get("data", variant_item)
                        variant_tracking = variant_item.get("tracking", tracking)

                        # Extract product info based on actual API structure
                        # Product ID from identity.id
                        identity = variant.get("identity", {})
                        product_id = str(identity.get("id", "")) if identity else ""

                        # Product name from name.text
                        name_data = variant.get("name", {})
                        product_name = name_data.get("text", "Unknown") if isinstance(name_data, dict) else "Unknown"

                        # Brand - extract from product name or brand field if exists
                        brand_data = variant.get("brand", {})
                        if isinstance(brand_data, dict) and brand_data.get("text"):
                            brand_name = brand_data.get("text")
                        else:
                            # Extract brand from product name (first word/brand typically)
                            brand_name = product_name.split()[0] if product_name != "Unknown" else "Unknown"

                        # Check if sponsored
                        common_attrs = variant_tracking.get("common_attributes", {})
                        badge = common_attrs.get("badge", "")
                        is_sponsored = badge.lower() == "ad" if badge else False

                        # Price from normal_price.text (remove ₹ symbol)
                        price = None
                        normal_price_data = variant.get("normal_price", {})
                        if normal_price_data and isinstance(normal_price_data, dict):
                            price_text = normal_price_data.get("text", "")
                            if price_text:
                                # Remove ₹ symbol and convert to float
                                try:
                                    price = float(price_text.replace("₹", "").strip())
                                except (ValueError, TypeError):
                                    price = None

                        placement = ProductPlacement(
                            product_id=str(product_id),
                            product_name=product_name,
                            brand=brand_name,
                            rank=rank,
                            is_sponsored=is_sponsored,
                            organic_rank=None if is_sponsored else organic_rank,
                            sponsored_rank=sponsored_rank if is_sponsored else None,
                            price=price,
                            widget_type=widget_type,
                            location=location_name,
                            keyword=keyword
                        )

                        placements.append(placement)

                        rank += 1
                        if is_sponsored:
                            sponsored_rank += 1
                        else:
                            organic_rank += 1

                if not products_found:
                    print(f"  No product cards found")
                    break

                # Check for next page
                pagination = response_data.get("pagination", {})
                next_url = pagination.get("next_url")

                if not next_url:
                    print(f"  No more pages available")
                    break

                # Update offset for next page
                offset += limit
                page_index += 1
                time.sleep(1)  # Rate limiting

            except Exception as e:
                print(f"  Error fetching page {page_index + 1}: {e}")
                import traceback
                traceback.print_exc()
                break

        print(f"  Found {len(placements)} products")
        return placements

    def calculate_sov(self, placements: List[ProductPlacement]) -> List[SOVMetrics]:
        """
        Calculate Share of Voice metrics from placements

        Args:
            placements: List of ProductPlacement objects

        Returns:
            List of SOVMetrics per brand/keyword/location
        """
        # Group by brand, keyword, location
        groups = defaultdict(list)
        for p in placements:
            key = (p.brand, p.keyword, p.location)
            groups[key].append(p)

        metrics = []

        for (brand, keyword, location), items in groups.items():
            sponsored = [p for p in items if p.is_sponsored]
            organic = [p for p in items if not p.is_sponsored]

            # First fold = top 12 positions
            first_fold = [p for p in items if p.rank <= 12]

            # Calculate averages
            avg_sponsored_rank = sum(p.rank for p in sponsored) / len(sponsored) if sponsored else None
            avg_organic_rank = sum(p.rank for p in organic) / len(organic) if organic else None

            # SOV = appearances in first fold / total first fold slots
            sov_percentage = (len(first_fold) / 12) * 100 if first_fold else 0

            metric = SOVMetrics(
                brand=brand,
                keyword=keyword,
                location=location,
                total_appearances=len(items),
                sponsored_appearances=len(sponsored),
                organic_appearances=len(organic),
                avg_sponsored_rank=round(avg_sponsored_rank, 2) if avg_sponsored_rank else None,
                avg_organic_rank=round(avg_organic_rank, 2) if avg_organic_rank else None,
                first_fold_count=len(first_fold),
                sov_percentage=round(sov_percentage, 2)
            )

            metrics.append(metric)

        return sorted(metrics, key=lambda x: (x.keyword, x.location, -x.sov_percentage))

    def generate_report(
        self,
        placements: List[ProductPlacement],
        metrics: List[SOVMetrics],
        output_dir: str = "./reports"
    ):
        """
        Generate CSV and JSON reports

        Args:
            placements: All product placements
            metrics: Calculated SOV metrics
            output_dir: Directory to save reports
        """
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save placements
        placements_file = f"{output_dir}/placements_{timestamp}.csv"
        with open(placements_file, 'w', newline='', encoding='utf-8') as f:
            if placements:
                writer = csv.DictWriter(f, fieldnames=asdict(placements[0]).keys())
                writer.writeheader()
                for p in placements:
                    writer.writerow(asdict(p))

        print(f"\n✓ Saved placements to: {placements_file}")

        # Save metrics
        metrics_file = f"{output_dir}/sov_metrics_{timestamp}.csv"
        with open(metrics_file, 'w', newline='', encoding='utf-8') as f:
            if metrics:
                writer = csv.DictWriter(f, fieldnames=asdict(metrics[0]).keys())
                writer.writeheader()
                for m in metrics:
                    writer.writerow(asdict(m))

        print(f"✓ Saved SOV metrics to: {metrics_file}")

        # Save JSON summary
        summary = {
            "timestamp": timestamp,
            "total_placements": len(placements),
            "metrics": [asdict(m) for m in metrics],
            "summary_by_keyword": self._summarize_by_keyword(metrics)
        }

        summary_file = f"{output_dir}/sov_summary_{timestamp}.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2)

        print(f"✓ Saved summary to: {summary_file}")

        # Print console summary
        self._print_summary(metrics)

    def _summarize_by_keyword(self, metrics: List[SOVMetrics]) -> Dict:
        """Create summary grouped by keyword"""
        summary = defaultdict(lambda: {"locations": {}, "total_brands": set()})

        for m in metrics:
            summary[m.keyword]["locations"][m.location] = {
                "top_brand": m.brand,
                "sov": m.sov_percentage
            }
            summary[m.keyword]["total_brands"].add(m.brand)

        # Convert sets to counts
        for keyword in summary:
            summary[keyword]["total_brands"] = len(summary[keyword]["total_brands"])

        return dict(summary)

    def _print_summary(self, metrics: List[SOVMetrics]):
        """Print formatted summary to console"""
        print("\n" + "="*80)
        print("SHARE OF VOICE SUMMARY")
        print("="*80)

        current_keyword = None
        for m in metrics:
            if m.keyword != current_keyword:
                current_keyword = m.keyword
                print(f"\n📍 Keyword: {m.keyword}")
                print("-" * 80)

            print(f"\n  Location: {m.location} | Brand: {m.brand}")
            print(f"  SOV: {m.sov_percentage}% | First Fold: {m.first_fold_count}/12")
            print(f"  Total: {m.total_appearances} (Sponsored: {m.sponsored_appearances}, Organic: {m.organic_appearances})")
            if m.avg_sponsored_rank:
                print(f"  Avg Sponsored Rank: {m.avg_sponsored_rank}")
            if m.avg_organic_rank:
                print(f"  Avg Organic Rank: {m.avg_organic_rank}")

        print("\n" + "="*80)


def run_sov_analysis(config_file: str = "config.json"):
    """
    Run SOV analysis from config file

    Args:
        config_file: Path to JSON config file
    """
    print("🚀 Blinkit SOV Ad-Spend Auditor (Web/Logged-Out Flow)")
    print("="*80)

    # Load config
    with open(config_file, 'r') as f:
        config = json.load(f)

    # Initialize analyzer
    analyzer = BlinkitSOVAnalyzer(
        auth_key=config.get("auth_key"),  # Optional for web
        proxy_url=config.get("proxy_url")
    )

    # Run analysis
    all_placements = []

    keywords = config["keywords"]
    locations = config["locations"]

    print(f"\n📊 Analyzing {len(keywords)} keywords across {len(locations)} locations\n")

    for keyword in keywords:
        print(f"\n🔍 Searching for: {keyword}")

        for location in locations:
            location_name = location["name"]
            lat = location["lat"]
            lon = location["lon"]

            print(f"📍 Location: {location_name} ({lat}, {lon})")

            placements = analyzer.search_products(
                keyword=keyword,
                lat=lat,
                lon=lon,
                location_name=location_name,
                max_pages=config.get("max_pages", 3)
            )

            all_placements.extend(placements)
            time.sleep(2)  # Rate limiting between locations

    # Calculate metrics
    print("\n📈 Calculating SOV metrics...")
    metrics = analyzer.calculate_sov(all_placements)

    # Generate reports
    print("\n📄 Generating reports...")
    analyzer.generate_report(all_placements, metrics)

    print("\n✅ Analysis complete!")


if __name__ == "__main__":
    run_sov_analysis()
