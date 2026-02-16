"""
Openclaw Empresa - FastAPI Application Entrypoint

Production-ready API server with:
- Health check endpoint
- Audit system API routes
- Coordination system API routes
- CORS middleware
- Structured logging
- Graceful startup/shutdown
"""

from contextlib import asynccontextmanager
from datetime import datetime
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, HTTPException, Depends, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import logging
import time

from .audit.integration import AuditSystemIntegration
from .coordination.coordination_integration import CoordinationSystem
from .coordination.session_manager import UserContext
from .coordination.api_gateway import HttpMethod, AuthScheme
from .coordination.monitoring import LogLevel
from .auth.models import TokenPayload, TokenResponse, User
from .auth.password import verify_password
from .auth.jwt import create_access_token, create_refresh_token, verify_token
from .auth.dependencies import get_current_user, require_roles
from .auth.in_memory_store import USER_STORE

logger = logging.getLogger(__name__)

# ========== Global instances ==========

audit_system: Optional[AuditSystemIntegration] = None
coordination_system: Optional[CoordinationSystem] = None
start_time: float = 0.0


# ========== Lifespan ==========

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown lifecycle."""
    global audit_system, coordination_system, start_time

    logger.info("Starting Openclaw Empresa API...")
    start_time = time.time()

    audit_system = AuditSystemIntegration()
    coordination_system = CoordinationSystem()

    logger.info("All systems initialized")
    yield

    logger.info("Shutting down Openclaw Empresa API...")
    audit_system = None
    coordination_system = None


# ========== App ==========

app = FastAPI(
    title="Openclaw Empresa API",
    description="Compliance audit and coordination platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== Pydantic Models ==========

class AuditWorkflowRequest(BaseModel):
    facility_id: str
    facility_name: str
    auditor_name: str
    findings_data: List[Dict[str, Any]] = []
    compliance_percentage: float = 0.0
    generate_report: bool = True


class BatchAuditRequest(BaseModel):
    facilities: List[Dict[str, Any]]


class CoordinationWorkflowRequest(BaseModel):
    workflow_name: str
    facility_id: str
    task_data: Dict[str, Any] = {}
    user_id: str = "system"
    username: str = "system"
    roles: List[str] = ["auditor"]


class MultiFacilityRequest(BaseModel):
    workflow_name: str
    facilities: List[Dict[str, Any]]
    user_id: str = "system"
    username: str = "system"
    roles: List[str] = ["auditor"]


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


# ========== Health & Info ==========

@app.get("/health")
async def health_check():
    """Health check endpoint (used by Docker HEALTHCHECK)."""
    uptime = time.time() - start_time if start_time else 0
    return {
        "status": "healthy",
        "uptime_seconds": round(uptime, 1),
        "timestamp": datetime.now().isoformat(),
        "services": {
            "audit_system": "up" if audit_system else "down",
            "coordination_system": "up" if coordination_system else "down",
        },
    }


@app.get("/")
async def root():
    """API root with info."""
    return {
        "name": "Openclaw Empresa API",
        "version": "1.0.0",
        "docs": "/docs",
    }


# ========== Auth Routes ==========

@app.post("/api/v1/auth/login")
async def login(request: LoginRequest):
    """Authenticate user and return JWT tokens."""
    user = USER_STORE.get_by_username(request.username)
    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is disabled")

    payload = TokenPayload(
        sub=user.user_id,
        username=user.username,
        roles=[r.value for r in user.roles],
    )
    response = TokenResponse(
        access_token=create_access_token(payload),
        refresh_token=create_refresh_token(payload),
    )
    return response.to_dict()


@app.post("/api/v1/auth/refresh")
async def refresh_token(request: RefreshRequest):
    """Refresh an access token using a valid refresh token."""
    payload = verify_token(request.refresh_token, expected_type="refresh")
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = USER_STORE.get_by_id(payload.sub)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    new_payload = TokenPayload(
        sub=user.user_id,
        username=user.username,
        roles=[r.value for r in user.roles],
    )
    return {
        "access_token": create_access_token(new_payload),
        "token_type": "bearer",
    }


@app.get("/api/v1/auth/me")
async def get_me(current_user: User = Depends(get_current_user)):
    """Get authenticated user info."""
    return current_user.to_dict()


# ========== Audit Routes ==========

@app.post("/api/v1/audits/workflow")
async def execute_audit_workflow(request: AuditWorkflowRequest):
    """Execute a complete audit workflow for a facility."""
    if not audit_system:
        raise HTTPException(status_code=503, detail="Audit system not initialized")

    result = audit_system.execute_audit_workflow(
        facility_id=request.facility_id,
        facility_name=request.facility_name,
        auditor_name=request.auditor_name,
        findings_data=request.findings_data,
        compliance_percentage=request.compliance_percentage,
        generate_report=request.generate_report,
    )
    return result.to_dict()


@app.post("/api/v1/audits/batch")
async def execute_batch_audit(request: BatchAuditRequest):
    """Execute audit workflows for multiple facilities."""
    if not audit_system:
        raise HTTPException(status_code=503, detail="Audit system not initialized")

    result = audit_system.execute_batch_audit(request.facilities)
    return result.to_dict()


@app.get("/api/v1/audits/health")
async def audit_system_health():
    """Get audit system health status."""
    if not audit_system:
        raise HTTPException(status_code=503, detail="Audit system not initialized")

    return audit_system.get_system_health().to_dict()


@app.get("/api/v1/audits/dashboard")
async def audit_dashboard():
    """Get comprehensive audit dashboard."""
    if not audit_system:
        raise HTTPException(status_code=503, detail="Audit system not initialized")

    return audit_system.get_full_dashboard()


# ========== Coordination Routes ==========

@app.post("/api/v1/coordination/workflow")
async def execute_coordination_workflow(request: CoordinationWorkflowRequest):
    """Execute a coordination workflow."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    user_context = UserContext(
        user_id=request.user_id,
        username=request.username,
        email=f"{request.username}@openclaw.com",
        roles=request.roles,
    )

    result = coordination_system.execute_coordination_workflow(
        workflow_name=request.workflow_name,
        facility_id=request.facility_id,
        user_context=user_context,
        task_data=request.task_data,
    )
    return result.to_dict()


@app.post("/api/v1/coordination/multi-facility")
async def execute_multi_facility(request: MultiFacilityRequest):
    """Execute coordination workflows across multiple facilities."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    user_context = UserContext(
        user_id=request.user_id,
        username=request.username,
        email=f"{request.username}@openclaw.com",
        roles=request.roles,
    )

    result = coordination_system.execute_multi_facility(
        workflow_name=request.workflow_name,
        facilities=request.facilities,
        user_context=user_context,
    )
    return result.to_dict()


@app.get("/api/v1/coordination/health")
async def coordination_system_health():
    """Get coordination system health status."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    return coordination_system.get_system_health()


@app.get("/api/v1/coordination/agents")
async def list_agents():
    """List all registered agents."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    return {"agents": coordination_system.orchestrator.get_all_agents()}


@app.get("/api/v1/coordination/monitoring")
async def monitoring_overview():
    """Get monitoring system overview."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    return coordination_system.monitoring.get_system_overview()


@app.get("/api/v1/coordination/alerts")
async def get_firing_alerts():
    """Get currently firing alerts."""
    if not coordination_system:
        raise HTTPException(status_code=503, detail="Coordination system not initialized")

    alerts = coordination_system.monitoring.get_firing_alerts()
    return {"alerts": [a.to_dict() for a in alerts]}


# ========== System Routes ==========

@app.get("/api/v1/system/overview")
async def system_overview():
    """Get complete system overview."""
    audit_health = (audit_system.get_system_health().to_dict()
                    if audit_system else {"status": "unavailable"})
    coord_health = (coordination_system.get_system_health()
                    if coordination_system else {"status": "unavailable"})

    return {
        "timestamp": datetime.now().isoformat(),
        "uptime_seconds": round(time.time() - start_time, 1) if start_time else 0,
        "audit_system": audit_health,
        "coordination_system": coord_health,
    }
