"""
SQLAlchemy ORM models for Openclaw Empresa.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy import Column, String, Float, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, UUIDMixin, TimestampMixin


class ConsultantModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "consultants"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # Relationships
    users: Mapped[List["UserModel"]] = relationship(back_populates="consultant")
    audits: Mapped[List["AuditModel"]] = relationship(back_populates="consultant")
    audit_findings: Mapped[List["AuditFindingModel"]] = relationship(back_populates="consultant")


class UserModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    roles: Mapped[dict] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    consultant_id: Mapped[str] = mapped_column(String(36), ForeignKey("consultants.id"), index=True, nullable=False)

    # Relationship
    consultant: Mapped["ConsultantModel"] = relationship(back_populates="users")


class AuditModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "audits"

    facility_id: Mapped[str] = mapped_column(String(100), index=True)
    facility_name: Mapped[str] = mapped_column(String(255))
    auditor_name: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="pending")
    compliance_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    report_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    consultant_id: Mapped[str] = mapped_column(String(36), ForeignKey("consultants.id"), index=True, nullable=False)

    # Relationships
    findings: Mapped[List["AuditFindingModel"]] = relationship(
        back_populates="audit", cascade="all, delete-orphan"
    )
    consultant: Mapped["ConsultantModel"] = relationship(back_populates="audits")


class AuditFindingModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "audit_findings"

    audit_id: Mapped[str] = mapped_column(String(36), ForeignKey("audits.id"), index=True)
    category: Mapped[str] = mapped_column(String(100))
    severity: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(50), default="open")
    recommendation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consultant_id: Mapped[str] = mapped_column(String(36), ForeignKey("consultants.id"), index=True, nullable=False)

    # Relationships
    audit: Mapped["AuditModel"] = relationship(back_populates="findings")
    corrective_actions: Mapped[List["CorrectiveActionModel"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )
    consultant: Mapped["ConsultantModel"] = relationship(back_populates="audit_findings")


class CorrectiveActionModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "corrective_actions"

    finding_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audit_findings.id"), index=True
    )
    action_description: Mapped[str] = mapped_column(Text)
    assigned_to: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    due_date: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    completion_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    finding: Mapped["AuditFindingModel"] = relationship(back_populates="corrective_actions")
