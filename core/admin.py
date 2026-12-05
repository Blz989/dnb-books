from django.contrib import admin


class ReadOnlyAdmin(admin.ModelAdmin):
    """Visible in the admin, never editable: documents change only through their own screens so the ledger stays in step."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


from .models import SignInFailure  # noqa: E402


@admin.register(SignInFailure)
class SignInFailureAdmin(ReadOnlyAdmin):
    """Read-only, but an admin may delete rows to let someone sign in before the 15 minutes are up."""

    list_display = ("username", "address", "at")
    search_fields = ("username", "address")

    # Admins by group, like the rest of the app (core isn't in setup_roles' admin apps).
    def _admin(self, request) -> bool:
        from .roles import is_admin

        return is_admin(request.user)

    def has_module_permission(self, request):
        return self._admin(request)

    def has_view_permission(self, request, obj=None):
        return self._admin(request)

    def has_delete_permission(self, request, obj=None):
        return self._admin(request)
