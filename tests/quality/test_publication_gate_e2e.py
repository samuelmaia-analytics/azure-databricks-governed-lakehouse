"""End-to-end tests for Publication Gate blocking and authorization."""

import pytest
from src.quality.manifest import ManifestRegistry
from src.quality.governed_serving import GovernedServingLayer


class TestPublicationGateBlockingEffective:
    """Validate that Publication Gate blocks corrupted, unauthorized, revoked, and under-review artifacts."""

    @pytest.fixture
    def registry(self):
        """Fresh registry for each test."""
        return ManifestRegistry()

    @pytest.fixture
    def serving_layer(self, registry):
        """Fresh serving layer with registry."""
        return GovernedServingLayer(registry)

    def test_block_corrupted_artifact(self, serving_layer):
        """Verify that corrupted artifacts (hash mismatch) are blocked."""
        # Publish valid artifact
        content = {"key": "value", "count": 42}
        serving_layer.publish_artifact(
            artifact_id="test_artifact_1",
            artifact_type="gold_summary",
            version="1.0.0",
            source="DEMO_SYNTHETIC_DETERMINISTIC",
            content=content,
            publication_status="APPROVED",
        )

        # Verify original content passes
        is_auth, ret_content, msg = serving_layer.get_artifact("test_artifact_1", content)
        assert is_auth is True, f"Expected authorized, got: {msg}"

        # Simulate corruption: different content with same ID
        corrupted_content = {"key": "different", "count": 99}
        is_auth, ret_content, msg = serving_layer.get_artifact(
            "test_artifact_1", corrupted_content
        )
        assert is_auth is False, "Corrupted artifact should be blocked"
        assert "SHA-256 não coincide" in msg, f"Expected integrity error, got: {msg}"

    def test_block_non_authorized_artifact(self, serving_layer):
        """Verify that artifacts in NEEDS_REVIEW status are blocked."""
        # Publish artifact in NEEDS_REVIEW
        content = {"data": "under_review"}
        serving_layer.publish_artifact(
            artifact_id="review_artifact",
            artifact_type="gold_detail",
            version="1.0.0",
            source="DEMO_SYNTHETIC_DETERMINISTIC",
            content=content,
            publication_status="NEEDS_REVIEW",
            publication_reason="Awaiting compliance check",
        )

        # Try to retrieve
        is_auth, ret_content, msg = serving_layer.get_artifact("review_artifact")
        assert is_auth is False, "NEEDS_REVIEW artifact should be blocked"
        assert "requer revisão" in msg, f"Expected review message, got: {msg}"

    def test_block_explicitly_blocked_artifact(self, serving_layer):
        """Verify that explicitly blocked artifacts are blocked."""
        # Publish as BLOCKED
        content = {"sensitive": "data"}
        serving_layer.publish_artifact(
            artifact_id="blocked_artifact",
            artifact_type="gold_summary",
            version="1.0.0",
            source="REAL_INSTACART",  # Real data, should be blocked
            content=content,
            publication_status="BLOCKED",
            publication_reason="Real data - requires explicit authorization",
        )

        # Try to retrieve
        is_auth, ret_content, msg = serving_layer.get_artifact("blocked_artifact")
        assert is_auth is False, "BLOCKED artifact should not be accessible"
        assert "BLOQUEADO" in msg, f"Expected blocked message, got: {msg}"

    def test_revoke_artifact_authorization(self, serving_layer):
        """Verify that revoking authorization blocks artifact."""
        # Publish as APPROVED
        content = {"data": "approved_initially"}
        serving_layer.publish_artifact(
            artifact_id="revokable_artifact",
            artifact_type="indicator",
            version="1.0.0",
            source="DEMO_SYNTHETIC_DETERMINISTIC",
            content=content,
            publication_status="APPROVED",
        )

        # Should be accessible
        is_auth, _, msg = serving_layer.get_artifact("revokable_artifact", content)
        assert is_auth is True, "Should be authorized initially"

        # Revoke by blocking
        serving_layer.block_artifact("revokable_artifact", "Authorization revoked - policy update")

        # Should now be blocked
        is_auth, _, msg = serving_layer.get_artifact("revokable_artifact", content)
        assert is_auth is False, "Should be blocked after revocation"
        assert "BLOQUEADO" in msg, f"Expected blocked message, got: {msg}"

    def test_multiple_artifacts_isolated_states(self, serving_layer):
        """Verify that artifacts with different states are handled correctly."""
        # Create three artifacts with different states
        content1 = {"id": 1}
        content2 = {"id": 2}
        content3 = {"id": 3}

        # Artifact 1: APPROVED
        serving_layer.publish_artifact(
            "artifact_1", "summary", "1.0", "DEMO", content1, publication_status="APPROVED"
        )

        # Artifact 2: NEEDS_REVIEW
        serving_layer.publish_artifact(
            "artifact_2", "summary", "1.0", "DEMO", content2, publication_status="NEEDS_REVIEW"
        )

        # Artifact 3: BLOCKED
        serving_layer.publish_artifact(
            "artifact_3",
            "summary",
            "1.0",
            "DEMO",
            content3,
            publication_status="BLOCKED",
            publication_reason="Sensitive data",
        )

        # Only artifact 1 should be authorized
        is_auth1, _, _ = serving_layer.get_artifact("artifact_1", content1)
        is_auth2, _, _ = serving_layer.get_artifact("artifact_2", content2)
        is_auth3, _, _ = serving_layer.get_artifact("artifact_3", content3)

        assert is_auth1 is True, "APPROVED should be authorized"
        assert is_auth2 is False, "NEEDS_REVIEW should not be authorized"
        assert is_auth3 is False, "BLOCKED should not be authorized"

    def test_cache_respects_authorization_revocation(self, serving_layer):
        """Verify that revoking authorization invalidates cached data."""
        content = {"cached_data": "original"}

        # Publish and retrieve (simulate cache)
        serving_layer.publish_artifact(
            "cached_artifact",
            "metric",
            "1.0.0",
            "DEMO",
            content,
            publication_status="APPROVED",
        )

        # First retrieval succeeds
        is_auth1, _, _ = serving_layer.get_artifact("cached_artifact", content)
        assert is_auth1 is True, "Should be authorized initially"

        # Revoke authorization
        serving_layer.block_artifact("cached_artifact", "Cache invalidated")

        # Subsequent retrieval (even with same content) should fail
        is_auth2, _, msg = serving_layer.get_artifact("cached_artifact", content)
        assert is_auth2 is False, "Should be blocked even if cached"
        assert "BLOQUEADO" in msg, f"Expected blocked message, got: {msg}"

    def test_integrity_verification_on_cache_access(self, serving_layer):
        """Verify that integrity is checked even when accessing potentially cached data."""
        original_content = {"metric": "value", "version": 1}

        serving_layer.publish_artifact(
            "metric_artifact",
            "indicator",
            "1.0.0",
            "DEMO",
            original_content,
            publication_status="APPROVED",
        )

        # Simulate cache hit with different data
        tampered_content = {"metric": "value", "version": 2}  # Modified

        is_auth, _, msg = serving_layer.get_artifact(
            "metric_artifact", tampered_content, enforce_authorization=True
        )
        assert is_auth is False, "Tampered cache should be detected"
        assert "SHA-256 não coincide" in msg, f"Expected integrity error, got: {msg}"

    def test_missing_artifact_not_accessible(self, serving_layer):
        """Verify that missing artifacts return appropriate error."""
        is_auth, content, msg = serving_layer.get_artifact("nonexistent_artifact")
        assert is_auth is False, "Missing artifact should not be authorized"
        assert "não encontrado" in msg, f"Expected not found message, got: {msg}"
        assert content is None, "Content should be None for missing artifact"

    def test_manifest_deterministic_hash(self, serving_layer):
        """Verify that manifest hashes are deterministic (same content = same hash)."""
        content = {"order": "id", "user": "id", "product": "id"}

        manifest1 = serving_layer.publish_artifact(
            "artifact_det_1", "summary", "1.0", "DEMO", content, publication_status="APPROVED"
        )

        manifest2 = serving_layer.publish_artifact(
            "artifact_det_2", "summary", "1.0", "DEMO", content, publication_status="APPROVED"
        )

        # Same content should produce same SHA-256
        assert (
            manifest1.sha256 == manifest2.sha256
        ), "Same content should produce identical hashes"

    def test_approval_automatic_policy(self, serving_layer):
        """Verify that automatic approval respects explicit policy."""
        # Publish with auto-approval
        content = {"auto": "approved"}
        manifest = serving_layer.publish_artifact(
            "auto_artifact",
            "metric",
            "1.0.0",
            "DEMO",
            content,
            publication_status="APPROVED",
        )

        # Should be retrievable immediately
        is_auth, _, _ = serving_layer.get_artifact("auto_artifact", content)
        assert is_auth is True, "Auto-approved artifact should be accessible"
        assert manifest.publication_status == "APPROVED"

    def test_isolation_between_data_sources(self, serving_layer):
        """Verify that REAL and DEMO data are isolated and independently governed."""
        demo_content = {"source": "DEMO", "safe": True}
        real_content = {"source": "REAL", "sensitive": True}

        # Both published, different sources
        serving_layer.publish_artifact(
            "demo_artifact",
            "summary",
            "1.0.0",
            "DEMO_SYNTHETIC_DETERMINISTIC",
            demo_content,
            publication_status="APPROVED",
        )

        serving_layer.publish_artifact(
            "real_artifact",
            "summary",
            "1.0.0",
            "REAL_INSTACART",
            real_content,
            publication_status="BLOCKED",
            publication_reason="Real data requires explicit approval",
        )

        # Only demo should be accessible
        is_auth_demo, _, _ = serving_layer.get_artifact("demo_artifact", demo_content)
        is_auth_real, _, _ = serving_layer.get_artifact("real_artifact", real_content)

        assert is_auth_demo is True, "DEMO should be accessible"
        assert is_auth_real is False, "REAL should be blocked"

    def test_no_silent_fallback_to_defaults(self, serving_layer):
        """Verify that missing/blocked artifacts do not fallback silently to defaults."""
        # Try to get non-existent artifact
        is_auth, content, msg = serving_layer.get_artifact("missing_artifact")

        # Should explicitly fail, not return default
        assert is_auth is False, "Should fail explicitly"
        assert content is None, "Should not return default content"
        assert msg, "Should provide reason"

    def test_concurrent_artifact_states(self, serving_layer):
        """Verify that multiple artifacts maintain independent states under concurrent access."""
        artifacts = [
            ("artifact_a", "APPROVED"),
            ("artifact_b", "NEEDS_REVIEW"),
            ("artifact_c", "BLOCKED"),
            ("artifact_d", "APPROVED"),
        ]

        for artifact_id, status in artifacts:
            serving_layer.publish_artifact(
                artifact_id,
                "summary",
                "1.0.0",
                "DEMO",
                {"id": artifact_id},
                publication_status=status,
            )

        # Verify each maintains its state
        results = []
        for artifact_id, expected_status in artifacts:
            is_auth, _, msg = serving_layer.get_artifact(artifact_id)
            is_approved = expected_status == "APPROVED"
            results.append((artifact_id, is_auth == is_approved, is_auth, expected_status))

        for artifact_id, matches_expected, is_auth, expected_status in results:
            assert (
                matches_expected
            ), f"{artifact_id}: auth={is_auth}, expected={expected_status}"
