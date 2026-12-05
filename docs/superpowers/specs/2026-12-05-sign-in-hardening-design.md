# Sign-in limits and secure cookies: design

Status: in review.

## 1. Why
DNB Books is reached two ways: plain HTTP on the office network (`http://<server>:8000`) and HTTPS through the Cloudflare tunnel (books.lopezhome.casa, behind Cloudflare Access). The owner chose: no two-factor sign-in and no new library (Access already stands in front of the tunnel); add sign-in attempt limits and secure cookies with HSTS.

The Claude Security plugin's scan could not run in the session (no Workflow tool). A manual review was done instead (section 5); it found nothing that needs a fix beyond this spec.

## 2. Sign-in attempt limits
- Applies to the app's sign-in page (`/accounts/login/`) and the Django admin's (`/admin/login/`).
- A failed sign-in is recorded with the username typed (case-insensitive, trimmed), the client address, and the time. The client address is Cloudflare's `CF-Connecting-IP` when present, else the connection's address.
- **Username limit:** 5 failures for one username within 15 minutes. That username is refused until 15 minutes after its latest failure.
- **Address limit:** 30 failures from one address within 15 minutes. That address is refused until 15 minutes after its latest failure.
- While refused, the password is not checked at all, so a right password doesn't get in either. The page says: "Too many failed sign-ins. Try again in 15 minutes."
- A refused try is not recorded as another failure (the wait doesn't grow while someone keeps trying).
- A successful sign-in clears that username's failures.
- Records older than a day are deleted when a new failure is recorded.
- Wrong passwords below the limit keep today's message: "Wrong username or password."
- An admin who needs someone in sooner deletes that person's rows under Admin, Sign-in failures (read-only otherwise).

## 3. Secure cookies and HSTS
- Django trusts `X-Forwarded-Proto: https` from the tunnel (`SECURE_PROXY_SSL_HEADER`), so a request through the tunnel counts as HTTPS.
- The session and CSRF cookies are marked Secure on HTTPS requests only. A global `SESSION_COOKIE_SECURE` would stop sign-in over plain HTTP on the office network.
- HTTPS responses carry `Strict-Transport-Security: max-age=31536000`. No `includeSubDomains` (other home services may share the domain) and no preload. Plain HTTP responses don't carry it (browsers ignore it there anyway).
- No HTTPS redirect: the office network has no certificate.
- A forged `X-Forwarded-Proto` on the office network only marks that person's own cookies Secure, which their browser then won't send over HTTP. It gives no access.

## 4. Password reset pages removed
`/accounts/password_reset/` and the pages after it send email, which the app has no setup for (emailing is out of scope). They are taken out of the URLs; the sign-in page gains the line "Forgot your password? Ask an admin to reset it."

## 5. Manual review (no change needed)
- Signed out, every URL redirects to sign-in except the sign-in, password reset (removed by section 4), and favicon pages.
- Voids, deletes, month close and reopen, settings, and check layouts check for an admin inside the posting services, not only in views. Standard users can enter journal entries and accounts, as the system spec allows.
- Attachments: type checked by content (PDF, PNG, JPEG only), 10 MB limit, served with `nosniff`, removal admin-only.
- Claude service: Cloudflare Access token checked for signature (RS256 only), audience, issuer, and expiry, then mapped to an enabled DNB user.
- Restore is command-line only. Raw SQL is parameterized. Chart text is escaped; scripts never insert HTML from data.

## 6. Out of scope
Two-factor sign-in, new libraries, an HTTPS redirect, emailing.
