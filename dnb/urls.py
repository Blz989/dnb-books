from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from core.attachment_views import link_page
from core.signin import LimitedAdminAuthenticationForm, LimitedAuthenticationForm
from core.views import brand_icon, favicon_ico, home
from sales.views.settings import logo as sales_logo

admin.site.login_form = LimitedAdminAuthenticationForm

urlpatterns = [
    path("", home, name="home"),
    path("accounts/login/", auth_views.LoginView.as_view(authentication_form=LimitedAuthenticationForm), name="login"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("customers/", include("contacts.urls")),
    path("items/", include("items.urls")),
    path("sales/", include("sales.urls")),
    path("vendors/", include("purchasing.vendor_urls")),
    path("purchasing/", include("purchasing.urls")),
    path("handling/", include("handling.urls")),
    path("banking/", include("banking.urls")),
    path("reports/", include("ledger.urls")),
    path("books/", include("ledger.books_urls")),
    path("settings/", include("core.urls")),
    path("backup/", include("backup.urls")),
    path("attachments/", include("core.attachment_urls")),
    path("attach/<str:token>/", link_page, name="attach-link"),
    path("lists/", include("core.list_urls")),
    path("brand/logo/", sales_logo, name="brand-logo"),
    path("brand/icon-<int:size>.png", brand_icon, name="brand-icon"),
    path("favicon.ico", favicon_ico, name="favicon"),
    path("admin/", admin.site.urls),
]
