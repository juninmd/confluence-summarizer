"""Records describing a backed-up Confluence page and its attachments."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, cast


def _dict(value: Any) -> Dict[str, Any]:
    return cast(Dict[str, Any], value) if isinstance(value, dict) else {}


def _labels(item: Dict[str, Any]) -> List[str]:
    metadata = _dict(item.get("metadata"))
    labels = _dict(metadata.get("labels"))
    results = cast(List[Dict[str, Any]], labels.get("results") or [])
    return [
        str(label.get("name"))
        for label in results
        if label.get("name")
    ]


@dataclass
class AttachmentRecord:
    """A file stored next to the page: content-addressed under ``assets/``."""

    filename: str
    sha256: str
    media_type: str = ""
    size_bytes: int = 0
    version: int = 1
    path: str = ""


@dataclass
class PageRecord:
    """A Confluence page (or blogpost) plus the metadata the backup needs."""

    id: str
    title: str
    space_key: str
    version: int = 1
    content_type: str = "page"
    body_storage: str = ""
    url: str = ""
    parent_id: Optional[str] = None
    ancestors: List[Dict[str, str]] = field(default_factory=list[Dict[str, str]])
    labels: List[str] = field(default_factory=list[str])
    author: str = ""
    updated_at: str = ""

    @classmethod
    def from_api(
        cls, item: Dict[str, Any], space_key: str, base_url: str = ""
    ) -> "PageRecord":
        """Build a record from a ``rest/api/content`` item (missing fields tolerated)."""
        raw_ancestors = cast(List[Dict[str, Any]], item.get("ancestors") or [])
        ancestors: List[Dict[str, str]] = [
            {"id": str(a.get("id", "")), "title": str(a.get("title", ""))}
            for a in raw_ancestors
        ]
        version = _dict(item.get("version"))
        links = _dict(item.get("_links"))
        webui = str(links.get("webui") or "")
        body = _dict(item.get("body"))
        storage = _dict(body.get("storage"))
        history = _dict(item.get("history"))
        created_by = _dict(history.get("createdBy"))
        return cls(
            id=str(item.get("id", "")),
            title=str(item.get("title", "") or ""),
            space_key=space_key,
            version=int(version.get("number", 1) or 1),
            content_type=str(item.get("type") or "page"),
            body_storage=str(storage.get("value") or ""),
            url=f"{base_url.rstrip('/')}{webui}" if webui else "",
            parent_id=str(ancestors[-1]["id"]) if ancestors else None,
            ancestors=ancestors,
            labels=_labels(item),
            author=str(created_by.get("displayName", "") or ""),
            updated_at=str(version.get("when", "") or ""),
        )
