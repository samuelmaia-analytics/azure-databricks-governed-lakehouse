"""Test Publication Gate and Manifest Validation."""

from datetime import datetime, timezone
import pytest

from src.quality.manifest import ArtifactManifest, ManifestValidator, ManifestRegistry
from src.quality.governed_serving import GovernedServingLayer


class TestManifestValidator:
    """Test manifest integrity validation."""

    def test_compute_sha256_dict(self):
        """SHA-256 computation should be deterministic."""
        data = {"name": "test", "value": 42}
        hash1 = ManifestValidator.compute_sha256_dict(data)
        hash2 = ManifestValidator.compute_sha256_dict(data)
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 hex string

    def test_verify_integrity_dict_matches(self):
        """Should verify matching content."""
        data = {"order_id": 1, "user_id": 2, "reordered": True}
        sha256 = ManifestValidator.compute_sha256_dict(data)

        manifest = ArtifactManifest(
            artifact_id="test",
            artifact_type="test",
            version="1.0.0",
            source="TEST",
            created_at=datetime.now(timezone.utc),
            created_by="test",
            sha256=sha256,
            content_size=100,
            publication_status="APPROVED",
            publication_reason="",
        )

        assert ManifestValidator.verify_integrity_dict(manifest, data)

    def test_verify_integrity_dict_mismatch(self):
        """Should fail on tampered content."""
        data = {"order_id": 1, "user_id": 2}
        sha256 = ManifestValidator.compute_sha256_dict(data)

        manifest = ArtifactManifest(
            artifact_id="test",
            artifact_type="test",
            version="1.0.0",
            source="TEST",
            created_at=datetime.now(timezone.utc),
            created_by="test",
            sha256=sha256,
            content_size=100,
            publication_status="APPROVED",
            publication_reason="",
        )

        # Modify data
        tampered_data = {"order_id": 1, "user_id": 999}

        assert not ManifestValidator.verify_integrity_dict(manifest, tampered_data)


class TestManifestRegistry:
    """Test manifest registry."""

    def test_register_and_get(self):
        """Should register and retrieve manifests."""
        registry = ManifestRegistry()

        manifest = ArtifactManifest(
            artifact_id="test1",
            artifact_type="gold_summary",
            version="1.0.0",
            source="TEST",
            created_at=datetime.now(timezone.utc),
            created_by="test",
            sha256="abc123",
            content_size=100,
            publication_status="APPROVED",
            publication_reason="",
        )

        registry.register(manifest)
        retrieved = registry.get("test1")

        assert retrieved is not None
        assert retrieved.artifact_id == "test1"

    def test_duplicate_registration_fails(self):
        """Should prevent duplicate registrations."""
        registry = ManifestRegistry()

        manifest = ArtifactManifest(
            artifact_id="test1",
            artifact_type="gold_summary",
            version="1.0.0",
            source="TEST",
            created_at=datetime.now(timezone.utc),
            created_by="test",
            sha256="abc123",
            content_size=100,
            publication_status="APPROVED",
            publication_reason="",
        )

        registry.register(manifest)

        with pytest.raises(ValueError, match="already registered"):
            registry.register(manifest)

    def test_find_by_source(self):
        """Should filter manifests by source."""
        registry = ManifestRegistry()

        for i in range(3):
            manifest = ArtifactManifest(
                artifact_id=f"test{i}",
                artifact_type="gold_summary",
                version="1.0.0",
                source="DEMO" if i < 2 else "REAL",
                created_at=datetime.now(timezone.utc),
                created_by="test",
                sha256=f"hash{i}",
                content_size=100,
                publication_status="APPROVED",
                publication_reason="",
            )
            registry.register(manifest)

        demo_manifests = registry.find_by_source("DEMO")
        assert len(demo_manifests) == 2

        real_manifests = registry.find_by_source("REAL")
        assert len(real_manifests) == 1


class TestGovernedServingLayer:
    """Test governed serving layer."""

    def test_publish_artifact_approved(self):
        """Should publish approved artifacts."""
        serving = GovernedServingLayer()
        content = {"total_orders": 497, "total_items": 13905}

        manifest = serving.publish_artifact(
            artifact_id="summary1",
            artifact_type="gold_summary",
            version="1.0.0",
            source="DEMO_SYNTHETIC_DETERMINISTIC",
            content=content,
            publication_status="APPROVED",
        )

        assert manifest.is_authorized
        assert not manifest.is_blocked

    def test_get_artifact_authorized(self):
        """Should authorize approved artifacts."""
        serving = GovernedServingLayer()
        content = {"data": "value"}

        serving.publish_artifact(
            artifact_id="auth1",
            artifact_type="test",
            version="1.0.0",
            source="DEMO",
            content=content,
            publication_status="APPROVED",
        )

        is_auth, retrieved, reason = serving.get_artifact("auth1", content)

        assert is_auth
        assert retrieved == content
        assert "Autorizado" in reason

    def test_get_artifact_blocked(self):
        """Should block unauthorized artifacts."""
        serving = GovernedServingLayer()
        content = {"data": "value"}

        serving.publish_artifact(
            artifact_id="blocked1",
            artifact_type="test",
            version="1.0.0",
            source="DEMO",
            content=content,
            publication_status="BLOCKED",
            publication_reason="Corrupted data",
        )

        is_auth, retrieved, reason = serving.get_artifact("blocked1", content)

        assert not is_auth
        assert retrieved is None
        assert "BLOQUEADO" in reason

    def test_block_artifact(self):
        """Should block an artifact."""
        serving = GovernedServingLayer()
        content = {"data": "value"}

        serving.publish_artifact(
            artifact_id="toblock",
            artifact_type="test",
            version="1.0.0",
            source="DEMO",
            content=content,
            publication_status="APPROVED",
        )

        # Verify authorized first
        is_auth, _, _ = serving.get_artifact("toblock", content)
        assert is_auth

        # Block it
        serving.block_artifact("toblock", "Data quality failed")

        # Verify blocked now
        is_auth, _, reason = serving.get_artifact("toblock", content)
        assert not is_auth
        assert "Data quality failed" in reason

    def test_integrity_check_fails_on_tampering(self):
        """Should detect tampered content."""
        serving = GovernedServingLayer()
        content = {"order_id": 1, "amount": 100}

        serving.publish_artifact(
            artifact_id="integrity_test",
            artifact_type="test",
            version="1.0.0",
            source="DEMO",
            content=content,
            publication_status="APPROVED",
        )

        # Try with tampered content
        tampered = {"order_id": 1, "amount": 999}
        is_auth, _, reason = serving.get_artifact("integrity_test", tampered)

        assert not is_auth
        assert "comprometida" in reason.lower()

    def test_list_blocked_artifacts(self):
        """Should list blocked artifacts."""
        serving = GovernedServingLayer()

        for i in range(3):
            status = "BLOCKED" if i % 2 == 0 else "APPROVED"
            serving.publish_artifact(
                artifact_id=f"artifact{i}",
                artifact_type="test",
                version="1.0.0",
                source="DEMO",
                content={"id": i},
                publication_status=status,
                publication_reason="Test blocking" if i % 2 == 0 else "",
            )

        blocked = serving.list_blocked()
        assert len(blocked) == 2
        assert all(m.is_blocked for m in blocked)
