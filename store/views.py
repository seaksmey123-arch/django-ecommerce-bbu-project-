from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Category, Product


def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(is_active=True).select_related("category")

    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    return render(
        request,
        "store/product_list.html",
        {
            "category": category,
            "categories": categories,
            "products": products,
            "query": query,
        },
    )
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    return render(request, "store/product_detail.html", {"product": product})
from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from .cart import Cart


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_active=True)

    if product.stock < 1:
        messages.error(request, f"Sorry, {product.name} is out of stock.")
        return redirect(product.get_absolute_url())

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    override = request.POST.get("override") == "True"
    cart.add(product=product, quantity=quantity, override_quantity=override)
    messages.success(request, f"Updated {product.name} in your cart.")
    return redirect("store:cart_detail")


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"Removed {product.name} from your cart.")
    return redirect("store:cart_detail")

def cart_detail(request):
    cart = Cart(request)
    return render(request, "store/cart_detail.html", {"cart": cart})
from django.db import transaction
from .forms import OrderCreateForm
from .models import Order, OrderItem
def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.warning(request, "Your cart is empty.")
        return redirect("store:product_list")

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    if request.user.is_authenticated:
                        order.user = request.user
                    order.save()

                    for item in cart:
                        # Lock product row until transaction finishes
                        product = Product.objects.select_for_update().get(id=item["product"].id)
                        if product.stock < item["quantity"]:
                            raise ValueError(
                                f"Insufficient stock for {product.name}. Only {product.stock} left."
                            )
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            price=product.price,  # Price snapshot
                            quantity=item["quantity"],
                        )
                        product.stock -= item["quantity"]
                        product.save(update_fields=["stock"])
                    cart.clear()
                    return redirect("store:order_success", order_id=order.id)

            except ValueError as err:
                messages.error(request, str(err))
                return redirect("store:cart_detail")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {
                "full_name": request.user.get_full_name() or request.user.username,
                "email": request.user.email,
            }
        form = OrderCreateForm(initial=initial)

    return render(request, "store/checkout.html", {"cart": cart, "form": form})


def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, "store/order_success.html", {"order": order})
