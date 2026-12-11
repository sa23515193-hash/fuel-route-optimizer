from django.contrib import admin
from django.urls import path
from optimizer import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
    path("api/health/", views.health, name="health"),
    path("api/optimize/", views.optimize_route, name="optimize"),
    path("api/fuel-prices/", views.fuel_prices, name="fuel-prices"),
]
