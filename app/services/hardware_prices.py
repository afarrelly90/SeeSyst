"""Optional public eBay Browse API search; no embedded application credentials.

An application access token needs eBay developer/production access. It is held
only for the request/session. Retailer searches work without API credentials.
"""
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode, urlsplit

from app.services.hardware_inventory import text
from app.services.update_service import https_context

COUNTRIES = {
    "Ireland": ("IE", "EUR", "EBAY_IE", "www.ebay.ie"),
    "United Kingdom": ("GB", "GBP", "EBAY_GB", "www.ebay.co.uk"),
    "Germany": ("DE", "EUR", "EBAY_DE", "www.ebay.de"),
    "France": ("FR", "EUR", "EBAY_FR", "www.ebay.fr"),
    "United States": ("US", "USD", "EBAY_US", "www.ebay.com"),
    "Canada": ("CA", "CAD", "EBAY_CA", "www.ebay.ca"),
    "Australia": ("AU", "AUD", "EBAY_AU", "www.ebay.com.au"),
}
API_HELP = "https://developer.ebay.com/api-docs/buy/buy-requirements.html"
DOMAINS = {"ebay.ie", "ebay.co.uk", "ebay.de", "ebay.fr", "ebay.com", "ebay.ca", "ebay.com.au"}


def offer_url(value):
    try:
        parts = urlsplit(value)
        host = (parts.hostname or "").lower()
        return value if (parts.scheme == "https" and not parts.username and not parts.password
                         and parts.port in (None, 443)
                         and any(host == domain or host.endswith("." + domain) for domain in DOMAINS)) else ""
    except (ValueError, TypeError):
        return ""


def search_url(query, country="Ireland", retailer=False):
    code, _currency, _market, host = COUNTRIES[country]
    query = text(query)
    if not query:
        raise ValueError("Enter an exact part/model to search for.")
    if retailer:
        return "https://www.google.com/search?" + urlencode({"tbm": "shop", "q": query, "gl": code.lower()})
    return "https://" + host + "/sch/i.html?" + urlencode({"_nkw": query, "LH_BIN": "1"})


def money(value):
    if not isinstance(value, dict):
        return None
    try:
        amount = Decimal(str(value["value"]))
        currency = str(value["currency"])
        if not amount.is_finite() or amount < 0 or len(currency) != 3 or not currency.isalpha():
            return None
        return {"amount": str(amount.quantize(Decimal("0.01"))), "currency": currency.upper()}
    except (KeyError, InvalidOperation, ValueError):
        return None


class NoRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args, **_kwargs):
        raise RuntimeError("The price API redirected the request. No token was forwarded.")


def fetch(query, country, token, timeout=20):
    query = text(query)
    if not query:
        raise ValueError("Enter an exact part/model to search for.")
    if not token or len(token) > 8192 or not token.isascii() or any(char.isspace() for char in token):
        raise ValueError("Enter an eBay application access token, or use retailer searches without a token.")
    code, _currency, market, _host = COUNTRIES[country]
    parameters = {"q": query, "limit": "5", "sort": "price", "filter": f"buyingOptions:{{FIXED_PRICE}},deliveryCountry:{code}"}
    request = urllib.request.Request("https://api.ebay.com/buy/browse/v1/item_summary/search?" + urlencode(parameters),
        headers={"Authorization": "Bearer " + token, "X-EBAY-C-MARKETPLACE-ID": market,
                 "Accept": "application/json", "User-Agent": "SeeSyst/hardware-prices"})
    try:
        opener = urllib.request.build_opener(NoRedirects(), urllib.request.HTTPSHandler(context=https_context()))
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise RuntimeError("The price API response was too large.")
        data = json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        messages = {401: "The eBay application token was rejected or expired. Generate a new application token.",
                    403: "eBay denied Browse API access. Your developer application may need production approval.",
                    429: "The eBay API rate limit was reached. Try later or use retailer searches."}
        raise RuntimeError(messages.get(code, f"Price API request failed (HTTP {code}). Use retailer searches or try later.")) from None
    except (urllib.error.URLError, OSError):
        raise RuntimeError("Could not securely reach the price API. Check the connection; retailer searches remain available.") from None
    except (ValueError, UnicodeError):
        raise RuntimeError("The price API returned an invalid response.") from None
    if not isinstance(data, dict) or data.get("errors"):
        raise RuntimeError("The price API could not complete this search. Check marketplace access or use retailer searches.")
    if not isinstance(data.get("itemSummaries", []), list):
        raise RuntimeError("The price API returned an unexpected listing format.")
    offers = []
    for item in data.get("itemSummaries", [])[:5]:
        if not isinstance(item, dict):
            continue
        price = money(item.get("price"))
        url = offer_url(item.get("itemWebUrl", ""))
        if not price or not url:
            continue
        shipping = next((money(row.get("shippingCost")) for row in item.get("shippingOptions", [])
                         if isinstance(row, dict) and money(row.get("shippingCost"))), None)
        offers.append({"title": text(item.get("title"), 160), "price": price, "shipping": shipping,
                       "condition": text(item.get("condition"), 45), "url": url})
    return {"query": query, "country": country, "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "offers": offers, "note": "eBay results sorted by item price, not a whole-market best-price comparison. Shipping, VAT/import charges, seller details and exact model/condition need checking. Search matches are not compatibility checks."}
