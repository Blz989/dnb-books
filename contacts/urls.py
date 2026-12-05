from django.urls import path

from . import views

app_name = "contacts"

urlpatterns = [
    path("", views.customer_list, name="list"),
    path("new/", views.customer_new, name="new"),
    path("quick-new/", views.customer_quick_new, name="quick-new"),
    path("<int:pk>/", views.customer_detail, name="detail"),
    path("<int:pk>/edit/", views.customer_edit, name="edit"),
    path("<int:pk>/deactivate/", views.customer_deactivate, name="deactivate"),
]
