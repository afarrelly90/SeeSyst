import io
import json
import urllib.error
from types import SimpleNamespace

import pytest

from app.services import hardware_prices as prices


def test_retailer_search_encodes_model_names_and_uses_selected_country():
    url = prices.search_url("GPU & test #1", "Ireland", retailer=True)
    assert "gl=ie" in url and "GPU+%26+test+%231" in url
    assert "ebay.co.uk" in prices.search_url("GPU", "United Kingdom")
    with pytest.raises(ValueError):
        prices.search_url("", "Ireland")


def test_price_api_uses_session_auth_and_shows_missing_shipping_without_inventing_totals(monkeypatch):
    captured = []
    response = {"itemSummaries": [
        {"title": "Test GPU", "price": {"value": "450", "currency": "EUR"}, "condition": "New",
         "itemWebUrl": "https://www.ebay.ie/itm/123", "shippingOptions": []},
        {"title": "Unsafe link", "price": {"value": "1", "currency": "EUR"}, "itemWebUrl": "https://ebay.ie.evil.example/itm/123"},
    ]}
    def open_request(request, timeout):
        captured.append(request)
        return io.BytesIO(json.dumps(response).encode())
    monkeypatch.setattr(prices.urllib.request, "build_opener", lambda *_handlers: SimpleNamespace(open=open_request))
    result = prices.fetch("Test GPU", "Ireland", "private-price-token")
    assert captured[0].headers["Authorization"] == "Bearer private-price-token"
    assert captured[0].headers["X-ebay-c-marketplace-id"] == "EBAY_IE"
    assert "private-price-token" not in captured[0].full_url
    assert "deliveryCountry%3AIE" in captured[0].full_url
    assert len(result["offers"]) == 1
    assert result["offers"][0]["shipping"] is None
    assert result["offers"][0]["price"]["amount"] == "450.00"
    assert "not a whole-market" in result["note"]
    assert "private-price-token" not in json.dumps(result)


@pytest.mark.parametrize("code", [401, 403, 429, 500])
def test_price_errors_and_redirects_never_expose_tokens(monkeypatch, code):
    body = io.BytesIO(b"private-price-token")
    def fail(_request, timeout):
        raise urllib.error.HTTPError("https://api.ebay.com/private-price-token", code, "private-price-token", {}, body)
    monkeypatch.setattr(prices.urllib.request, "build_opener", lambda *_handlers: SimpleNamespace(open=fail))
    with pytest.raises(RuntimeError) as error:
        prices.fetch("GPU", "Ireland", "private-price-token")
    assert "private-price-token" not in str(error.value)
    assert body.closed
    with pytest.raises(RuntimeError, match="No token was forwarded"):
        prices.NoRedirects().redirect_request(None, None)


def test_unsafe_links_invalid_prices_and_oversized_responses_are_rejected(monkeypatch):
    for url in ("file:///private", "https://user:secret@ebay.com/itm/1", "https://ebay.com:999/itm/1", "https://evil.example/itm/1"):
        assert prices.offer_url(url) == ""
    for amount in ("NaN", "Infinity", "-1"):
        assert prices.money({"value": amount, "currency": "EUR"}) is None
    monkeypatch.setattr(prices.urllib.request, "build_opener", lambda *_: SimpleNamespace(open=lambda *_a, **_kw: io.BytesIO(b"x" * (1024 * 1024 + 1))))
    with pytest.raises(RuntimeError, match="too large"):
        prices.fetch("GPU", "Ireland", "test-token")
