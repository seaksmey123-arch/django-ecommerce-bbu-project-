from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, F, DecimalField, Count
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST

from store.models import Product, Order, OrderItem, Category
from .forms import ProductForm, CategoryForm


@staff_member_required(login_url="/django-admin/login/")
def home(request):
    revenue = OrderItem.objects.aggregate(
        total=Sum(F("price") * F("quantity"), output_field=DecimalField())
    )["total"] or 0
    context = {
        "product_count": Product.objects.count(),
        "order_count": Order.objects.count(),
        "pending_count": Order.objects.filter(status="PENDING").count(),
        "revenue": revenue,
        "recent_orders": Order.objects.all()[:5],
    }
    return render(request, "dashboard/home.html", context)


@staff_member_required(login_url="/django-admin/login/")
def product_list(request):
    products = Product.objects.select_related("category")
    return render(request, "dashboard/product_list.html", {"products": products})


@staff_member_required(login_url="/django-admin/login/")
def product_form(request, pk=None):
    product = get_object_or_404(Product, pk=pk) if pk else None
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Saved successfully.")
        return redirect("dashboard:product_list")
    return render(request, "dashboard/product_form.html", {"form": form, "product": product})


@staff_member_required(login_url="/django-admin/login/")
@require_POST
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    try:
        product.delete()
        messages.info(request, "Product deleted.")
    except Exception:
        product.is_active = False
        product.save(update_fields=["is_active"])
        messages.info(request, "Product is in an order, so it was hidden instead of deleted.")
    return redirect("dashboard:product_list")


@staff_member_required(login_url="/django-admin/login/")
def category_list(request):
    categories = Category.objects.annotate(product_count=Count("products"))
    return render(request, "dashboard/category_list.html", {"categories": categories})


@staff_member_required(login_url="/django-admin/login/")
def category_form(request, pk=None):
    category = get_object_or_404(Category, pk=pk) if pk else None
    form = CategoryForm(request.POST or None, instance=category)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category saved.")
        return redirect("dashboard:category_list")
    return render(request, "dashboard/category_form.html", {"form": form, "category": category})


@staff_member_required(login_url="/django-admin/login/")
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if category.products.exists():
        messages.error(request, "Cannot delete: this category still has products.")
    else:
        category.delete()
        messages.info(request, "Category deleted.")
    return redirect("dashboard:category_list")


@staff_member_required(login_url="/django-admin/login/")
def order_list(request):
    orders = Order.objects.prefetch_related("items")
    return render(request, "dashboard/order_list.html",
                  {"orders": orders, "statuses": Order.Status.choices})


@staff_member_required(login_url="/django-admin/login/")
@require_POST
def order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get("status")
    if new_status in Order.Status.values:
        order.status = new_status
        order.save(update_fields=["status"])
    return redirect("dashboard:order_list")