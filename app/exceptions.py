"""Errors that carry the HTTP status the contract promises.

The spec fixes the statuses: a missing group is 404, and a bad amount, an
unknown person, or an empty name is 400 or 422, never 500. Raising these from
anywhere in the app keeps that promise without a swallowing decorator.
"""


class SplitBillError(Exception):
    """A request the contract says to refuse. Defaults to 400."""

    status_code = 400

    def __init__(self, detail: str = "invalid request"):
        super().__init__(detail)
        self.detail = detail


class NotFound(SplitBillError):
    """A group the contract says is missing."""

    status_code = 404
