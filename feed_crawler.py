"""
Blinkit Homepage Feed Crawler
Analyzes homepage visibility, featured products, and banner placements
"""

import json
import time
from curl_cffi import requests
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import csv
import os
from urllib.parse import urlparse, parse_qs


@dataclass
class FeedItem:
    """Represents an item in the homepage feed"""
    item_type: str  # product, category, banner, etc.
    position: int  # Overall position in feed
    widget_type: str
    product_id: Optional[str] = None
    product_name: Optional[str] = None
    brand: Optional[str] = None
    price: Optional[float] = None
    is_sponsored: bool = False
    image_url: Optional[str] = None
    location: str = ""
    section_title: Optional[str] = None
    category_name: Optional[str] = None
    deeplink_url: Optional[str] = None
    collection_uuid: Optional[str] = None


class BlinkitFeedCrawler:
    """Crawls Blinkit homepage feed to analyze featured products and placements"""

    BASE_URL = "https://blinkit.com"
    FEED_API = f"{BASE_URL}/v1/layout/feed"

    # Headers from your curl
    HEADERS_TEMPLATE = {
        "accept": "*/*",
        "accept-language": "en-US,en;q=0.9,hi;q=0.8,ko;q=0.7,de-AT;q=0.6,de;q=0.5",
        "access_token": "null",
        "app_client": "consumer_web",
        "app_version": "1010101010",
        "content-type": "application/json",
        "dnt": "1",
        "origin": "https://blinkit.com",
        "platform": "mobile_web",
        "priority": "u=1, i",
        "referer": "https://blinkit.com/",
        "sec-ch-ua": '"Google Chrome";v="147", "Not.A/Brand";v="8", "Chromium";v="147"',
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-platform": '"macOS"',
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-origin",
        "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/147.0.0.0 Safari/537.36",
        "web_app_version": "1008010016",
        "rn_bundle_version": "1009003012",
        "x-age-consent-granted": "false",
    }

    DEFAULT_AUTH_KEY = "c761ec3633c22afad934fb17a66385c1c06c5472b4898b866b7306186d0bb477"

    def __init__(self, auth_key: Optional[str] = None, proxy_url: Optional[str] = None, follow_deeplinks: bool = True):
        """Initialize Feed Crawler

        Args:
            auth_key: Blinkit auth key
            proxy_url: Proxy URL
            follow_deeplinks: If True, fetches products from category deeplinks
        """
        import uuid
        self.auth_key = auth_key or self.DEFAULT_AUTH_KEY
        self.proxy_url = proxy_url
        self.follow_deeplinks = follow_deeplinks
        self.session = requests.Session()
        self.session_uuid = str(uuid.uuid4())
        self.device_id = "cb5e196eeb146e81"
        self.impersonate = "chrome120"

    def _get_headers(self, lat: float, lon: float) -> Dict:
        """Generate headers with location"""
        headers = self.HEADERS_TEMPLATE.copy()
        headers.update({
            "lat": str(lat),
            "lon": str(lon),
            "auth_key": self.auth_key,
            "device_id": self.device_id,
            "session_uuid": self.session_uuid,
        })
        return headers

    def _set_cookies(self, lat: float, lon: float):
        """Set location cookies"""
        import uuid

        cookies = {
            "gr_1_deviceId": str(uuid.uuid4()),
            "gr_1_locality": "Custom Location",
            "gr_1_lat": str(lat),
            "gr_1_lon": str(lon),
            "gr_1_landmark": "undefined",
            "_ga": f"GA1.2.{int(time.time())}",
            "_gid": f"GA1.2.{int(time.time())}",
        }

        for key, value in cookies.items():
            self.session.cookies.set(key, value, domain=".blinkit.com")

    def _initialize_session(self, lat: float, lon: float):
        """Initialize session by visiting homepage"""
        try:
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

    def _fetch_category_products(
        self,
        collection_uuid: str,
        category_name: str,
        lat: float,
        lon: float,
        location_name: str,
        base_position: int
    ) -> List[FeedItem]:
        """Fetch products from a category/collection deeplink"""
        products = []

        try:
            headers = self._get_headers(lat, lon)

            # Build listing URL
            url = f"{self.BASE_URL}/v1/layout/listing_widgets"
            params = {"collection_uuid": collection_uuid}

            print(f"    Fetching products from: {category_name}")

            response = self.session.post(
                url,
                params=params,
                headers=headers,
                data="",
                timeout=30,
                impersonate=self.impersonate
            )

            if response.status_code != 200:
                print(f"    Warning: Got status {response.status_code}")
                return products

            data = response.json()
            response_data = data.get("response", {})
            snippets = response_data.get("snippets", [])

            position = base_position
            for snippet in snippets:
                widget_type = snippet.get("widget_type", "")

                if widget_type != "product_card_snippet_type_2":
                    continue

                snippet_data = snippet.get("data", {})
                tracking = snippet.get("tracking", {})

                # Handle variants
                variants = snippet_data.get("variant_list", [])
                if not variants:
                    variants = [{"data": snippet_data, "tracking": tracking}]

                for variant_item in variants[:5]:  # Limit to first 5 products per category
                    variant = variant_item.get("data", variant_item)
                    variant_tracking = variant_item.get("tracking", tracking)

                    product = self._extract_product(
                        variant, variant_tracking, position,
                        widget_type, location_name, category_name
                    )

                    if product:
                        products.append(product)
                        position += 1

            print(f"      Found {len(products)} products")

        except Exception as e:
            print(f"    Error fetching category products: {e}")

        return products

    def crawl_feed(
        self,
        lat: float,
        lon: float,
        location_name: str,
        max_pages: int = 10
    ) -> List[FeedItem]:
        """
        Crawl homepage feed

        Args:
            lat: Latitude
            lon: Longitude
            location_name: Human-readable location name
            max_pages: Maximum pages to scrape

        Returns:
            List of FeedItem objects
        """
        items = []

        # Initialize session
        self._initialize_session(lat, lon)
        self._set_cookies(lat, lon)

        headers = self._get_headers(lat, lon)

        offset = 0
        limit = 12
        page = 0
        position = 1

        last_snippet_type = None
        last_widget_type = None
        total_entities_processed = 0

        proxies = {"http": self.proxy_url, "https": self.proxy_url} if self.proxy_url else None

        print(f"\n📡 Crawling homepage feed for {location_name}")
        print(f"  Endpoint: {self.FEED_API}")

        while page < max_pages:
            try:
                # Build params
                params = {
                    "limit": limit
                }

                if offset > 0:
                    params["offset"] = offset
                if last_snippet_type:
                    params["last_snippet_type"] = last_snippet_type
                if last_widget_type:
                    params["last_widget_type"] = last_widget_type
                if total_entities_processed > 0:
                    params["total_entities_processed"] = total_entities_processed

                print(f"  Page {page + 1} (offset={offset})...")

                response = self.session.post(
                    self.FEED_API,
                    params=params,
                    headers=headers,
                    data="",
                    proxies=proxies,
                    timeout=30,
                    impersonate=self.impersonate
                )

                if response.status_code != 200:
                    print(f"  Warning: Got status {response.status_code}")
                    break

                data = response.json()

                # Extract snippets
                response_data = data.get("response", {})
                snippets = response_data.get("snippets", [])

                if not snippets:
                    print(f"  No more items found")
                    break

                items_found = 0

                # Process each snippet
                for snippet in snippets:
                    widget_type = snippet.get("widget_type", "")
                    snippet_data = snippet.get("data", {})
                    tracking = snippet.get("tracking", {})

                    # Update pagination tracking
                    last_snippet_type = widget_type
                    last_widget_type = widget_type

                    # Handle different widget types
                    if widget_type == "product_card_snippet_type_2":
                        # Single product card
                        item = self._extract_product(snippet_data, tracking, position, widget_type, location_name)
                        if item:
                            items.append(item)
                            position += 1
                            items_found += 1

                    elif widget_type in ["grid_container_vr", "listing_container"]:
                        # Container with multiple items (categories or products)
                        container_items = snippet_data.get("items", [])
                        section_title = None

                        # Try to get section title
                        if snippet_data.get("title"):
                            title_data = snippet_data["title"]
                            if isinstance(title_data, dict):
                                section_title = title_data.get("text")

                        for container_item in container_items:
                            item_data = container_item.get("data", {})
                            item_tracking = container_item.get("tracking", {})

                            # Check if it's a category tile with deeplink or actual product
                            click_action = item_data.get("click_action", {})
                            deeplink_data = click_action.get("blinkit_deeplink", {})
                            deeplink_url = deeplink_data.get("url", "")

                            if deeplink_url and "grofers://listing" in deeplink_url:
                                # It's a category tile - extract category info
                                item = self._extract_category_tile(
                                    item_data, item_tracking, position,
                                    widget_type, location_name, section_title
                                )
                                if item:
                                    items.append(item)
                                    position += 1
                                    items_found += 1

                                    # Follow deeplink to fetch products if enabled
                                    if self.follow_deeplinks and item.collection_uuid:
                                        category_products = self._fetch_category_products(
                                            item.collection_uuid,
                                            item.category_name,
                                            lat, lon, location_name,
                                            position
                                        )
                                        items.extend(category_products)
                                        position += len(category_products)
                            elif deeplink_url and "grofers://pdp" in deeplink_url:
                                # It's a product deeplink - extract product
                                item = self._extract_product(
                                    item_data, item_tracking, position,
                                    widget_type, location_name, section_title
                                )
                                if item:
                                    items.append(item)
                                    position += 1
                                    items_found += 1
                            else:
                                # Try to extract as product anyway
                                item = self._extract_product(
                                    item_data, item_tracking, position,
                                    widget_type, location_name, section_title
                                )
                                if item:
                                    items.append(item)
                                    position += 1
                                    items_found += 1

                    elif widget_type in ["carousal_list_vr", "image_grid_v2"]:
                        # Carousel/Banner
                        banner_items = snippet_data.get("itemList", []) or snippet_data.get("items", [])
                        for banner_item in banner_items:
                            banner_data = banner_item.get("data", {})
                            banner_tracking = banner_item.get("tracking", {})

                            # Extract banner/image info
                            item = FeedItem(
                                item_type="banner",
                                position=position,
                                widget_type=widget_type,
                                image_url=banner_data.get("image", {}).get("url") if banner_data.get("image") else None,
                                location=location_name,
                                is_sponsored=self._check_sponsored(banner_tracking)
                            )
                            items.append(item)
                            position += 1
                            items_found += 1

                    total_entities_processed += 1

                print(f"    Found {items_found} items")

                if items_found == 0:
                    break

                # Check for next page
                pagination = response_data.get("pagination", {})
                next_url = pagination.get("next_url")

                if not next_url:
                    print(f"  No more pages")
                    break

                offset += limit
                page += 1
                time.sleep(1)

            except Exception as e:
                print(f"  Error on page {page + 1}: {e}")
                break

        print(f"\n✅ Crawled {len(items)} items from homepage feed")
        return items

    def _extract_product(
        self,
        data: Dict,
        tracking: Dict,
        position: int,
        widget_type: str,
        location: str,
        section_title: Optional[str] = None
    ) -> Optional[FeedItem]:
        """Extract product info from feed item"""
        try:
            # Product ID
            identity = data.get("identity", {})
            product_id = str(identity.get("id", "")) if identity else ""

            if not product_id:
                return None

            # Product name
            name_data = data.get("name", {})
            product_name = name_data.get("text", "Unknown") if isinstance(name_data, dict) else "Unknown"

            # Brand
            brand_data = data.get("brand", {})
            if isinstance(brand_data, dict) and brand_data.get("text"):
                brand_name = brand_data.get("text")
            else:
                brand_name = product_name.split()[0] if product_name != "Unknown" else "Unknown"

            # Price
            price = None
            normal_price_data = data.get("normal_price", {})
            if normal_price_data and isinstance(normal_price_data, dict):
                price_text = normal_price_data.get("text", "")
                if price_text:
                    try:
                        price = float(price_text.replace("₹", "").strip())
                    except (ValueError, TypeError):
                        pass

            # Image
            image_data = data.get("image", {})
            image_url = image_data.get("url") if image_data else None

            # Check if sponsored
            is_sponsored = self._check_sponsored(tracking)

            return FeedItem(
                item_type="product",
                position=position,
                widget_type=widget_type,
                product_id=product_id,
                product_name=product_name,
                brand=brand_name,
                price=price,
                is_sponsored=is_sponsored,
                image_url=image_url,
                location=location,
                section_title=section_title
            )

        except Exception as e:
            print(f"  Error extracting product: {e}")
            return None

    def _extract_category_tile(
        self,
        data: Dict,
        tracking: Dict,
        position: int,
        widget_type: str,
        location: str,
        section_title: Optional[str] = None
    ) -> Optional[FeedItem]:
        """Extract category/collection tile info"""
        try:
            # Category name from title
            title_data = data.get("title", {})
            category_name = title_data.get("text", "Unknown") if isinstance(title_data, dict) else "Unknown"

            # Deeplink
            click_action = data.get("click_action", {})
            deeplink_data = click_action.get("blinkit_deeplink", {})
            deeplink_url = deeplink_data.get("url", "")

            # Parse deeplink to get collection_uuid
            collection_uuid = None
            if deeplink_url:
                try:
                    # Parse URL like: grofers://listing?collection_uuid=...&cat=28...
                    parsed = urlparse(deeplink_url)
                    params = parse_qs(parsed.query)
                    collection_uuid = params.get("collection_uuid", [None])[0]
                except:
                    pass

            # Image
            image_data = data.get("image", {})
            image_url = image_data.get("url") if image_data else None

            # Check if sponsored
            is_sponsored = self._check_sponsored(tracking)

            return FeedItem(
                item_type="category",
                position=position,
                widget_type=widget_type,
                category_name=category_name,
                deeplink_url=deeplink_url,
                collection_uuid=collection_uuid,
                image_url=image_url,
                is_sponsored=is_sponsored,
                location=location,
                section_title=section_title
            )

        except Exception as e:
            print(f"  Error extracting category tile: {e}")
            return None

    def _check_sponsored(self, tracking: Dict) -> bool:
        """Check if item is sponsored"""
        common_attrs = tracking.get("common_attributes", {})
        badge = common_attrs.get("badge", "")
        return badge.lower() == "ad" if badge else False

    def save_results(self, items: List[FeedItem], output_dir: str = "./reports"):
        """Save crawl results"""
        os.makedirs(output_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save CSV
        csv_file = f"{output_dir}/homepage_feed_{timestamp}.csv"
        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            if items:
                writer = csv.DictWriter(f, fieldnames=asdict(items[0]).keys())
                writer.writeheader()
                for item in items:
                    writer.writerow(asdict(item))

        print(f"\n✓ Saved feed data to: {csv_file}")

        # Save JSON summary
        summary = {
            "timestamp": timestamp,
            "total_items": len(items),
            "products": len([i for i in items if i.item_type == "product"]),
            "banners": len([i for i in items if i.item_type == "banner"]),
            "sponsored": len([i for i in items if i.is_sponsored]),
            "top_10_products": [
                {
                    "position": i.position,
                    "name": i.product_name,
                    "brand": i.brand,
                    "sponsored": i.is_sponsored,
                    "section": i.section_title
                }
                for i in items[:10] if i.item_type == "product"
            ]
        }

        json_file = f"{output_dir}/homepage_feed_summary_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2)

        print(f"✓ Saved summary to: {json_file}")

        # Print summary
        self._print_summary(items)

    def _print_summary(self, items: List[FeedItem]):
        """Print summary to console"""
        products = [i for i in items if i.item_type == "product"]
        categories = [i for i in items if i.item_type == "category"]
        banners = [i for i in items if i.item_type == "banner"]
        sponsored = [i for i in items if i.is_sponsored]

        print("\n" + "="*80)
        print("HOMEPAGE FEED SUMMARY")
        print("="*80)
        print(f"\n📊 Total Items: {len(items)}")
        print(f"   Products: {len(products)}")
        print(f"   Categories: {len(categories)}")
        print(f"   Banners: {len(banners)}")
        print(f"   Sponsored: {len(sponsored)} ({len(sponsored)/len(items)*100:.1f}% if len(items) > 0 else 0)")

        if categories:
            print(f"\n📁 Top Category Tiles:")
            print("-" * 80)
            for i, item in enumerate(categories[:10], 1):
                sponsor_tag = "🎯" if item.is_sponsored else "📦"
                section = f" [{item.section_title}]" if item.section_title else ""
                print(f"{i}. {sponsor_tag} {item.category_name}{section}")

        if products:
            print(f"\n🏆 Top Featured Products:")
            print("-" * 80)
            for i, item in enumerate(products[:10], 1):
                sponsor_tag = "🎯" if item.is_sponsored else "📦"
                section = f" [{item.section_title}]" if item.section_title else ""
                print(f"{i}. {sponsor_tag} {item.brand} - {item.product_name[:50]}{section}")
        print("="*80)


def run_feed_crawler(config_file: str = "config.json", follow_deeplinks: bool = True):
    """Run homepage feed crawler from config

    Args:
        config_file: Path to config JSON
        follow_deeplinks: If True, fetches products from category links (default: True)
    """
    print("🚀 Blinkit Homepage Feed Crawler")
    print("="*80)
    if follow_deeplinks:
        print("📌 Following deeplinks to fetch category products")
    else:
        print("📌 Only fetching homepage tiles (not following deeplinks)")
    print("="*80)

    # Load config
    with open(config_file, 'r') as f:
        config = json.load(f)

    # Initialize crawler
    crawler = BlinkitFeedCrawler(
        auth_key=config.get("auth_key"),
        proxy_url=config.get("proxy_url"),
        follow_deeplinks=follow_deeplinks
    )

    # Crawl each location
    all_items = []
    locations = config["locations"]

    for location in locations:
        location_name = location["name"]
        lat = location["lat"]
        lon = location["lon"]

        items = crawler.crawl_feed(
            lat=lat,
            lon=lon,
            location_name=location_name,
            max_pages=config.get("max_feed_pages", 5)
        )

        all_items.extend(items)
        time.sleep(2)

    # Save results
    crawler.save_results(all_items)

    print("\n✅ Homepage feed crawl complete!")


if __name__ == "__main__":
    run_feed_crawler()
