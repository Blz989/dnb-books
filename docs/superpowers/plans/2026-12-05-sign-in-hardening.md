# Sign-in limits and secure cookies: plan

Spec: `docs/superpowers/specs/2026-12-05-sign-in-hardening-design.md`.
PR title: "Sign-in attempt limits and secure cookies"

## Global Constraints
- No new dependencies.
- Office-network sign-in over plain HTTP keeps working.
- Messages match the spec exactly.

## Review Focus
- The limit check happens before the password check, on both sign-in pages.
- Cookies are Secure only on HTTPS requests; HSTS only on HTTPS responses.

## Task 1: Sign-in attempt limits
Interfaces:
```python
# core/models.py
class SignInFailure(models.Model): username (lowercased), address, at
# core/signin.py
LOCKED = "Too many failed sign-ins. Try again in 15 minutes."
def client_address(request) -> str
def is_locked(username: str, address: str, now=None) -> bool
def record_failure(username: str, address: str) -> None
def clear(username: str) -> None
class LimitedAuthenticationForm(AuthenticationForm)        # app sign-in
class LimitedAdminAuthenticationForm(AdminAuthenticationForm)  # admin sign-in
```
- [x] Failing tests `tests/test_signin_limits.py`: 5 failures lock the username; the right password is refused while locked; the lock lifts after 15 minutes; 30 failures from one address lock it; a success clears; refused tries aren't recorded; CF-Connecting-IP is used; old rows are deleted; the admin sign-in is limited too; the message text.
- [x] Implement.
- [x] Commit: `Limit failed sign-ins`

## Task 2: Secure cookies, HSTS, password reset pages removed
- [x] Failing tests `tests/test_secure_cookies.py`: over HTTPS (X-Forwarded-Proto) the session and CSRF cookies are Secure and HSTS is sent; over HTTP neither; sign-in over HTTP still works; password reset URLs are 404; the sign-in page shows the ask-an-admin line.
- [x] Implement.
- [x] Commit: `Secure cookies and HSTS on HTTPS; remove password reset pages`

## Task 3: Docs
- [ ] README: a short Security section; Status line. CLAUDE.md: the spec and plan.
- [ ] Commit: `Docs: sign-in limits and secure cookies`
