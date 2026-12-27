"""Manifest validation and integrity verification for governed artifacts."""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class ArtifactManifest:
    """Immutable manifest for governed artifacts."""

    artifact_id: str
    artifact_type: str  # "gold_summary", "gold_detail", "indicator", etc.
    version: str  # Semantic versioning
    source: str  # "DEMO_SYNTHETIC_DETERMINISTIC", "REAL_INSTACART", etc.
    created_at: datetime
    created_by: str  # Service or process identifier
    sha256: str  # Hexadecimal hash of content
    content_size: int  # Bytes
    publication_status: str  # "APPROVED", "NEEDS_REVIEW", "BLOCKED"
    publication_reason: str  # Empty if approved, reason if blocked
    dataset_summary: dict = field(default_factory=dict)  # Validation results

    @property
    def is_authorized(self) -> bool:
        """Artifact may be consumed if authorized."""
        return self.publication_status == "APPROVED"

    @property
    def is_blocked(self) -> bool:
        """Artifact is blocked from consumption."""
        return self.publication_status == "BLOCKED"

    def to_dict(self) -> dict:
        """Serialize to dict for JSON storage."""
        return {
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "version": self.version,
            "source": self.source,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "sha256": self.sha256,
            "content_size": self.content_size,
            "publication_status": self.publication_status,
            "publication_reason": self.publication_reason,
            "dataset_summary": self.dataset_summary,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ArtifactManifest":
        """Deserialize from dict."""
        data = data.copy()
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        return cls(**data)


class ManifestValidator:
    """Validate artifacts against their manifests."""

    @staticmethod
    def compute_sha256(content: bytes) -> str:
        """Compute SHA-256 hash of content."""
        return hashlib.sha256(content).hexdigest()

    @staticmethod
    def compute_sha256_dict(data: dict) -> str:
        """Compute SHA-256 hash of dictionary (JSON canonical form)."""
        json_str = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return ManifestValidator.compute_sha256(json_str.encode("utf-8"))

    @staticmethod
    def verify_integrity(manifest: ArtifactManifest, content: bytes) -> bool:
        """Verify that content matches manifest hash."""
        computed = ManifestValidator.compute_sha256(content)
        return computed == manifest.sha256

    @staticmethod
    def verify_integrity_dict(manifest: ArtifactManifest, data: dict) -> bool:
        """Verify that data matches manifest hash."""
        computed = ManifestValidator.compute_sha256_dict(data)
        return computed == manifest.sha256


class ManifestRegistry:
    """In-memory registry of artifact manifests."""

    def __init__(self):
        self._manifests: dict[str, ArtifactManifest] = {}

    def register(self, manifest: ArtifactManifest) -> None:
        """Register a new artifact manifest."""
        if manifest.artifact_id in self._manifests:
            raise ValueError(f"Artifact {manifest.artifact_id} already registered")
        self._manifests[manifest.artifact_id] = manifest

    def get(self, artifact_id: str) -> Optional[ArtifactManifest]:
        """Get manifest by artifact ID."""
        return self._manifests.get(artifact_id)

    def update_publication_status(
        self, artifact_id: str, status: str, reason: str = ""
    ) -> None:
        """Update publication status of existing manifest."""
        manifest = self._manifests.get(artifact_id)
        if not manifest:
            raise ValueError(f"Artifact {artifact_id} not found")

        # Create updated manifest
        updated = ArtifactManifest(
            artifact_id=manifest.artifact_id,
            artifact_type=manifest.artifact_type,
            version=manifest.version,
            source=manifest.source,
            created_at=manifest.created_at,
            created_by=manifest.created_by,
            sha256=manifest.sha256,
            content_size=manifest.content_size,
            publication_status=status,
            publication_reason=reason,
            dataset_summary=manifest.dataset_summary,
        )
        self._manifests[artifact_id] = updated

    def list_all(self) -> list[ArtifactManifest]:
        """List all registered manifests."""
        return list(self._manifests.values())

    def find_by_source(self, source: str) -> list[ArtifactManifest]:
        """Find all manifests from a given source."""
        return [m for m in self._manifests.values() if m.source == source]

    def find_blocked(self) -> list[ArtifactManifest]:
        """Find all blocked manifests."""
        return [m for m in self._manifests.values() if m.is_blocked]

    def to_dict(self) -> dict:
        """Serialize all manifests."""
        return {
            artifact_id: manifest.to_dict()
            for artifact_id, manifest in self._manifests.items()
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ManifestRegistry":
        """Deserialize from dict."""
        registry = cls()
        for manifest_data in data.values():
            registry.register(ArtifactManifest.from_dict(manifest_data))
        return registry
