"""Optional read-only private issue observation; never human scope or authority."""

from ._capture import CapturedIssue, IssueCaptureDenied, IssueCaptureTarget, capture_issue

__all__ = ["CapturedIssue", "IssueCaptureDenied", "IssueCaptureTarget", "capture_issue"]
