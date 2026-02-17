"""
Tests for 002_multi_tenant_schema.sql migration
Tests: ConsultantModel ORM validation and migration structure verification
"""

import pytest


class TestConsultantModel:
    """Test the ConsultantModel ORM class"""

    def test_consultant_model_exists(self):
        """Verify ConsultantModel is properly defined"""
        from backend.app.db.models import ConsultantModel

        assert hasattr(ConsultantModel, '__tablename__')
        assert ConsultantModel.__tablename__ == 'consultants'

        # Check required fields exist
        assert hasattr(ConsultantModel, 'id')
        assert hasattr(ConsultantModel, 'name')
        assert hasattr(ConsultantModel, 'slug')
        assert hasattr(ConsultantModel, 'logo_url')
        assert hasattr(ConsultantModel, 'created_at')
        assert hasattr(ConsultantModel, 'updated_at')

    def test_consultant_relationships(self):
        """Verify ConsultantModel has correct relationships"""
        from backend.app.db.models import ConsultantModel

        # Check relationships
        assert hasattr(ConsultantModel, 'users')
        assert hasattr(ConsultantModel, 'audits')
        assert hasattr(ConsultantModel, 'audit_findings')


class TestUserModelMultiTenant:
    """Test that UserModel has been updated for multi-tenancy"""

    def test_user_has_consultant_id(self):
        """Verify UserModel has consultant_id field"""
        from backend.app.db.models import UserModel

        assert hasattr(UserModel, 'consultant_id')
        assert hasattr(UserModel, 'consultant')

    def test_user_consultant_relationship(self):
        """Verify UserModel has relationship to ConsultantModel"""
        from backend.app.db.models import UserModel, ConsultantModel

        # Check that relationship mapping is correct
        assert hasattr(UserModel, 'consultant')


class TestAuditModelMultiTenant:
    """Test that AuditModel has been updated for multi-tenancy"""

    def test_audit_has_consultant_id(self):
        """Verify AuditModel has consultant_id field"""
        from backend.app.db.models import AuditModel

        assert hasattr(AuditModel, 'consultant_id')
        assert hasattr(AuditModel, 'consultant')

    def test_audit_consultant_relationship(self):
        """Verify AuditModel has relationship to ConsultantModel"""
        from backend.app.db.models import AuditModel, ConsultantModel

        # Check that relationship exists
        assert hasattr(AuditModel, 'consultant')


class TestAuditFindingModelMultiTenant:
    """Test that AuditFindingModel has been updated for multi-tenancy"""

    def test_audit_finding_has_consultant_id(self):
        """Verify AuditFindingModel has consultant_id field"""
        from backend.app.db.models import AuditFindingModel

        assert hasattr(AuditFindingModel, 'consultant_id')
        assert hasattr(AuditFindingModel, 'consultant')


class TestMigrationFiles:
    """Test that migration files exist and are properly structured"""

    def test_migration_up_exists(self):
        """Verify 002_multi_tenant_schema.sql migration file exists"""
        import os
        migration_path = 'C:\\Users\\Victor\\Claude Code\\Openclaw Empresa\\backend\\migrations\\002_multi_tenant_schema.sql'
        assert os.path.exists(migration_path), f"Migration file {migration_path} should exist"

    def test_migration_down_exists(self):
        """Verify 002_multi_tenant_rollback.sql migration file exists"""
        import os
        rollback_path = 'C:\\Users\\Victor\\Claude Code\\Openclaw Empresa\\backend\\migrations\\002_multi_tenant_rollback.sql'
        assert os.path.exists(rollback_path), f"Rollback file {rollback_path} should exist"

    def test_migration_contains_consultants_creation(self):
        """Verify migration creates consultants table"""
        migration_path = 'C:\\Users\\Victor\\Claude Code\\Openclaw Empresa\\backend\\migrations\\002_multi_tenant_schema.sql'
        with open(migration_path, 'r') as f:
            content = f.read()
            assert 'CREATE TABLE IF NOT EXISTS consultants' in content
            assert 'name VARCHAR(255) NOT NULL' in content
            assert 'slug VARCHAR(100) NOT NULL UNIQUE' in content

    def test_migration_contains_backfill(self):
        """Verify migration backfills consultant_id columns"""
        migration_path = 'C:\\Users\\Victor\\Claude Code\\Openclaw Empresa\\backend\\migrations\\002_multi_tenant_schema.sql'
        with open(migration_path, 'r') as f:
            content = f.read()
            assert 'UPDATE users' in content and 'consultant_id' in content
            assert "consultant_id IS NULL" in content

    def test_rollback_drops_consultants_table(self):
        """Verify rollback removes consultants table"""
        rollback_path = 'C:\\Users\\Victor\\Claude Code\\Openclaw Empresa\\backend\\migrations\\002_multi_tenant_rollback.sql'
        with open(rollback_path, 'r') as f:
            content = f.read()
            assert 'DROP TABLE IF EXISTS consultants' in content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
