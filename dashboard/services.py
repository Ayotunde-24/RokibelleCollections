from django.core.exceptions import ValidationError

from .models import DeliveryZone, StoreContent


def delivery_quote(state, subtotal):
    normalized_state = state.strip() if isinstance(state, str) else ""
    if not normalized_state:
        raise ValidationError("Select a delivery state.")

    zone = DeliveryZone.objects.filter(
        state__iexact=normalized_state,
        is_enabled=True,
    ).first()
    if zone is None:
        raise ValidationError("Delivery is not currently available to that state.")

    try:
        settings = StoreContent.objects.get(pk=1)
    except StoreContent.DoesNotExist as error:
        raise ValidationError("Delivery settings are not configured.") from error

    fee = (
        0
        if subtotal >= settings.free_delivery_threshold
        else zone.fee
    )
    return zone.state, fee
