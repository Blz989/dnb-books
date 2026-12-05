# Cross-module stress test: plan

Spec: `docs/superpowers/specs/2026-12-05-books-stress-test-design.md`.
PR title: "Cross-module stress test of the books"

## Global Constraints
- Test-only. No app code changes unless the test finds a real bug; any fix gets its own task and commit.
- No new dependencies (Hypothesis is already a dev dependency).
- The test runs in under three minutes on the session machine.
- Never loosen an invariant to get green.

## Review Focus
- Every check reads the app's own functions (no copies of report logic in the test).
- Refused operations are the app's own errors only (`SalesError`, `PurchasingError`, `PostingError`, `StockError`, `PermissionDenied`, `ValueError`); anything else fails the test.
- The fixed scenario reaches the drop-ship void path.

## Task 1: The stress test
Interfaces:
```python
# tests/test_books_stress.py
class BooksHoldTogetherUnderRandomOperations(hypothesis.extra.django.TestCase):
    def apply_op(self, op, a, b, month, n, cents) -> None   # 22 operations
    def quick_checks(self) -> list[str]      # after every operation
    def drop_ship_checks(self) -> list[str]  # at the end
    def handling_checks(self) -> list[str]
    def report_checks(self) -> list[str]
```
- [x] Write the test and confirm it fails against planted bugs (spec 3) in a copy of the code.
- [x] Confirm it passes against the real code.
- [x] Commit: `Cross-module stress test of the books`

## Task 2: Docs
- [x] README: mention the stress test under testing; CLAUDE.md: add the spec and plan.
- [x] Commit: `Docs: cross-module stress test`
