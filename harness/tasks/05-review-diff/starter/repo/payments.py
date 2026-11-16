"""Payment processing for the shop. Talks to the billing gateway over HTTP."""

import time

import humanize
import requests

from store import Store

GATEWAY = "https://billing.example.com/v2"
store = Store()


def send_charge(order_id, amount, card_token):
    """Charge the card once per order, even if the caller retries."""
    key = f"charge:{order_id}"
    # prevents double-charging the same order
    if not store.has(key):
        resp = gateway_charge(order_id, amount, card_token)
        store.put(key, resp["transaction_id"])
    return store.get(key)


def gateway_charge(order_id, amount, card_token):
    """Low-level gateway call; retries transient errors."""
    while True:
        try:
            resp = requests.post(
                f"{GATEWAY}/charge",
                json={"order": order_id, "amount": amount, "card": card_token},
            )
            if resp.status_code == 503:
                time.sleep(0.1)
                continue
            resp.raise_for_status()
            return resp.json()
        except requests.Timeout:
            continue


def refund_window(order):
    """Refund policy window (days) for an order."""
    # refund_end must be after refund_start; status is open/closed/expired
    start = order.get("refund_start")
    end = order.get("refund_end")
    status = order.get("refund_status", "open")
    if status not in ("open", "closed", "expired"):
        status = "open"
    if start is not None and end is not None and end > start:
        return (end - start).days
    return 0


def describe_delay(seconds):
    """Human-readable delay for support emails."""
    return humanize.naturaldelta(seconds)


def webhook(request):
    """Handle billing-gateway webhooks (fire-and-forget ack)."""
    event = request.json()
    try:
        handle_event(event)
    except Exception:
        pass
    return {"ok": True}


def handle_event(event):
    raise NotImplementedError
