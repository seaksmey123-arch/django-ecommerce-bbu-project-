from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import Category, Product, Order


class EcommerceFlowTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Gear", slug="gear")
        self.product = Product.objects.create(
            category=self.category,
            name="Weatherproof Jacket",
            slug="weatherproof-jacket",
            price=Decimal("40.00"),
            stock=2,
            is_active=True,
        )
        self.sold_out_product = Product.objects.create(
            category=self.category,
            name="Limited Cap",
            slug="limited-cap",
            price=Decimal("15.00"),
            stock=0,
            is_active=True,
        )

    def test_cannot_add_sold_out_product_to_cart(self):
        response = self.client.post(
            reverse("store:cart_add", args=[self.sold_out_product.id]),
            {"quantity": 1},
        )
        self.assertRedirects(response, self.sold_out_product.get_absolute_url())
    def test_cart_caps_quantity_at_available_stock(self):
        self.client.post(
            reverse("store:cart_add", args=[self.product.id]),
            {"quantity": 99},
        )
        cart = self.client.session["cart"]
        self.assertEqual(cart[str(self.product.id)]["quantity"], 2)

    def test_empty_cart_redirects_away_from_checkout(self):
        response = self.client.get(reverse("store:checkout"))
        self.assertRedirects(response, reverse("store:product_list"))

    def test_atomic_checkout_deducts_stock_and_snapshots_price(self):
        # Add 2 units to cart
        self.client.post(
            reverse("store:cart_add", args=[self.product.id]),
            {"quantity": 2},
        )

        # Submit valid checkout form
        response = self.client.post(
            reverse("store:checkout"),
            {
                "full_name": "Jane Doe",
                "email": "jane@example.com",
                "phone": "555-0199",
                "address": "123 Market St",
                "payment_method": Order.PaymentMethod.COD,
            },
        )

        order = Order.objects.get()
        self.assertRedirects(response, reverse("store:order_success", args=[order.id]))

        # Verify stock reached 0 and cart cleared
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(self.client.session.get("cart", {}), {})

        # Verify historical price snapshot holds even if catalog price changes
        self.product.price = Decimal("55.00")
        self.product.save()
        order_item = order.items.first()
        self.assertEqual(order_item.price, Decimal("40.00"))
        self.assertEqual(order.total_cost, Decimal("80.00"))

    def test_checkout_rolls_back_if_stock_depleted_mid_session(self):
        self.client.post(
            reverse("store:cart_add", args=[self.product.id]),
            {"quantity": 2},
        )

        # Simulate another buyer buying 1 unit before checkout submits
        self.product.stock = 1
        self.product.save()

        response = self.client.post(
            reverse("store:checkout"),
            {
                "full_name": "Late Buyer",
                "email": "late@example.com",
                "phone": "555-0100",
                
                "address": "456 Side Ave",
                "payment_method": Order.PaymentMethod.COD,
            },
        )

        # Transaction must roll back: 0 orders created, stock remains 1
        self.assertRedirects(response, reverse("store:cart_detail"))
        self.assertEqual(Order.objects.count(), 0)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 1)
    


