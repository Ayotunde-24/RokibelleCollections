from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0006_order_paystack_authorization_url"),
    ]

    operations = [
        migrations.AddField(
            model_name="order",
            name="paystack_refund_reference",
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name="order",
            name="cancellation_reason",
            field=models.TextField(blank=True),
        ),
    ]
