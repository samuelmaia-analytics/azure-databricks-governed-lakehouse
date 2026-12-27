"""Governed Serving Layer - integra Publication Gate + Manifest Validation."""

from datetime import datetime, timezone
from typing import Optional

from src.quality.manifest import ArtifactManifest, ManifestRegistry, ManifestValidator


class GovernedServingLayer:
    """Serving layer with governed access control."""

    def __init__(self, registry: Optional[ManifestRegistry] = None):
        """Initialize governed serving layer."""
        self.registry = registry or ManifestRegistry()
        self.manifests = self.registry  # Compatibilidade

    def publish_artifact(
        self,
        artifact_id: str,
        artifact_type: str,
        version: str,
        source: str,
        content: dict,
        created_by: str = "demo_generator",
        publication_status: str = "APPROVED",
        publication_reason: str = "",
        dataset_summary: Optional[dict] = None,
    ) -> ArtifactManifest:
        """Publish an artifact with manifest and governance metadata.

        Args:
            artifact_id: Unique identifier for the artifact
            artifact_type: Type of artifact (e.g., "gold_summary")
            version: Semantic version (e.g., "1.0.0")
            source: Data source (e.g., "DEMO_SYNTHETIC_DETERMINISTIC")
            content: Dictionary content to publish
            created_by: Creating service/process
            publication_status: APPROVED, NEEDS_REVIEW, or BLOCKED
            publication_reason: Reason if not approved
            dataset_summary: Optional quality/validation summary

        Returns:
            ArtifactManifest with governance metadata
        """
        # Compute SHA-256 of content
        sha256 = ManifestValidator.compute_sha256_dict(content)
        content_size = len(str(content).encode("utf-8"))

        # Create manifest
        manifest = ArtifactManifest(
            artifact_id=artifact_id,
            artifact_type=artifact_type,
            version=version,
            source=source,
            created_at=datetime.now(timezone.utc),
            created_by=created_by,
            sha256=sha256,
            content_size=content_size,
            publication_status=publication_status,
            publication_reason=publication_reason,
            dataset_summary=dataset_summary or {},
        )

        # Register manifest
        self.manifests.register(manifest)

        return manifest

    def get_artifact(
        self, artifact_id: str, content: Optional[dict] = None, enforce_authorization: bool = True
    ) -> tuple[bool, Optional[dict], str]:
        """Get artifact with authorization check.

        Args:
            artifact_id: Artifact to retrieve
            content: Optional content to verify against manifest
            enforce_authorization: If True, block unauthorized artifacts

        Returns:
            (is_authorized, content_or_none, reason_message)
        """
        manifest = self.manifests.get(artifact_id)

        if not manifest:
            return False, None, f"Artefato '{artifact_id}' não encontrado no manifesto"

        if manifest.is_blocked:
            return (
                False,
                None,
                f"Artefato '{artifact_id}' está BLOQUEADO: {manifest.publication_reason}",
            )

        if enforce_authorization and manifest.publication_status != "APPROVED":
            return (
                False,
                None,
                f"Artefato '{artifact_id}' requer revisão: {manifest.publication_reason}",
            )

        # Optionally verify content integrity if provided
        if content is not None:
            if not ManifestValidator.verify_integrity_dict(manifest, content):
                return False, None, f"Integridade do artefato '{artifact_id}' comprometida (SHA-256 não coincide)"

        return True, content, "Autorizado"

    def block_artifact(self, artifact_id: str, reason: str) -> None:
        """Block an artifact from consumption.

        Args:
            artifact_id: Artifact to block
            reason: Reason for blocking
        """
        self.manifests.update_publication_status(artifact_id, "BLOCKED", reason)

    def approve_artifact(self, artifact_id: str) -> None:
        """Approve an artifact for consumption.

        Args:
            artifact_id: Artifact to approve
        """
        self.manifests.update_publication_status(artifact_id, "APPROVED", "")

    def get_manifest(self, artifact_id: str) -> Optional[ArtifactManifest]:
        """Get manifest for an artifact.

        Args:
            artifact_id: Artifact ID

        Returns:
            ArtifactManifest or None if not found
        """
        return self.manifests.get(artifact_id)

    def list_manifests(self, source: Optional[str] = None) -> list[ArtifactManifest]:
        """List manifests, optionally filtered by source.

        Args:
            source: Filter by data source (optional)

        Returns:
            List of ArtifactManifest
        """
        if source:
            return self.manifests.find_by_source(source)
        return self.manifests.list_all()

    def list_blocked(self) -> list[ArtifactManifest]:
        """List all blocked artifacts.

        Returns:
            List of blocked ArtifactManifest
        """
        return self.manifests.find_blocked()
