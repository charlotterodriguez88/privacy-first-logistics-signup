from .logistics_signup import ShipmentEvent, ShipmentException, should_alert


def test_unresolved_delay_for_same_shipment_needs_alert():
    event = ShipmentEvent("S-42", "delayed", "2026-10-24T09:00:00Z")
    exception = ShipmentException("S-42", "CUSTOMS_HOLD", "Documents pending")
    assert should_alert(event, exception) is True
    assert should_alert(event, ShipmentException("S-42", "CUSTOMS_HOLD", "Cleared", True)) is False
    assert should_alert(ShipmentEvent("S-42", "delivered", event.occurred_at), exception) is False
