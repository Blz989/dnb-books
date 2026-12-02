from django.urls import path

from . import list_views

app_name = "lists"
urlpatterns = [path("<str:key>/columns/", list_views.save_columns, name="columns")]
