from django.urls import path

from . import views

# Included from ledger/books_urls.py, so the names live in the "books" namespace (the Accountant group).
urlpatterns = [
    path("parallel/", views.parallel_list, name="parallel"),
    path("parallel/new/", views.parallel_new, name="parallel-new"),
    path("parallel/<int:pk>/", views.parallel_detail, name="parallel-detail"),
    path("cutover/", views.cutover_page, name="cutover"),
    path("cutover/<slug:key>/untick/", views.cutover_untick, name="cutover-untick"),
]
