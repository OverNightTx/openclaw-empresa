# Tool Registry and Management
# Central registry for agent tools

from typing import Dict, Callable, Any, List
from abc import ABC, abstractmethod
import inspect


class ToolRegistry:
    """Centralized registry for agent tools"""

    def __init__(self):
        self.tools: Dict[str, "AgentTool"] = {}
        self.categories: Dict[str, List[str]] = {}

    def register(
        self,
        name: str,
        func: Callable,
        description: str,
        category: str = "general",
        required_params: List[str] = None,
    ):
        """Register a tool"""
        tool = AgentTool(
            name=name,
            func=func,
            description=description,
            category=category,
            required_params=required_params or [],
        )

        self.tools[name] = tool

        # Add to category
        if category not in self.categories:
            self.categories[category] = []
        self.categories[category].append(name)

    def get_tool(self, name: str) -> "AgentTool":
        """Get tool by name"""
        return self.tools.get(name)

    def get_tools_by_category(self, category: str) -> List["AgentTool"]:
        """Get all tools in category"""
        tool_names = self.categories.get(category, [])
        return [self.tools[name] for name in tool_names]

    def list_tools(self) -> List[Dict[str, str]]:
        """List all tools with descriptions"""
        return [
            {
                "name": name,
                "description": tool.description,
                "category": tool.category,
            }
            for name, tool in self.tools.items()
        ]


class AgentTool(ABC):
    """Base class for agent tools"""

    def __init__(
        self,
        name: str,
        func: Callable,
        description: str,
        category: str = "general",
        required_params: List[str] = None,
    ):
        self.name = name
        self.func = func
        self.description = description
        self.category = category
        self.required_params = required_params or []

    def execute(self, **kwargs) -> Any:
        """Execute tool with validation"""
        # Validate required params
        for param in self.required_params:
            if param not in kwargs:
                raise ValueError(f"Missing required parameter: {param}")

        return self.func(**kwargs)

    def get_signature(self) -> Dict[str, Any]:
        """Get tool function signature"""
        sig = inspect.signature(self.func)
        return {
            "name": self.name,
            "parameters": list(sig.parameters.keys()),
            "description": self.description,
        }


# ============================================================================
# BUILT-IN TOOLS
# ============================================================================

# Global tool registry
TOOL_REGISTRY = ToolRegistry()


def facility_risk_assessment(facility_id: str) -> Dict[str, Any]:
    """Assess risks for a specific facility"""
    return {
        "facility_id": facility_id,
        "risk_level": "high",
        "risks": [
            {
                "category": "electrical",
                "severity": "high",
                "description": "Outdated wiring in warehouse",
            },
            {
                "category": "chemical",
                "severity": "medium",
                "description": "Improper storage of hazardous materials",
            },
        ],
    }


def get_audit_history(facility_id: str, limit: int = 5) -> List[Dict]:
    """Get audit history for facility"""
    return [
        {
            "date": "2026-02-15",
            "status": "passed",
            "findings": 2,
            "compliance_score": 0.95,
        },
        {
            "date": "2026-01-15",
            "status": "passed_with_observations",
            "findings": 5,
            "compliance_score": 0.88,
        },
    ]


def get_safety_metrics(facility_id: str) -> Dict[str, Any]:
    """Get current safety metrics"""
    return {
        "facility_id": facility_id,
        "overall_score": 0.92,
        "compliance_score": 0.94,
        "incident_rate": 0.1,
        "training_completion": 0.97,
    }


def recommend_improvements(
    facility_id: str, risk_category: str
) -> List[Dict[str, str]]:
    """Get improvement recommendations"""
    return [
        {
            "priority": "high",
            "action": "Update electrical systems",
            "timeline": "1-3 months",
            "estimated_cost": "$50,000",
        },
        {
            "priority": "medium",
            "action": "Implement chemical storage procedures",
            "timeline": "1 month",
            "estimated_cost": "$5,000",
        },
    ]


# Register built-in tools
TOOL_REGISTRY.register(
    name="risk_assessment",
    func=facility_risk_assessment,
    description="Assess safety risks for a facility",
    category="assessment",
)

TOOL_REGISTRY.register(
    name="audit_history",
    func=get_audit_history,
    description="Get audit history for a facility",
    category="audit",
)

TOOL_REGISTRY.register(
    name="safety_metrics",
    func=get_safety_metrics,
    description="Get current safety metrics",
    category="metrics",
)

TOOL_REGISTRY.register(
    name="recommendations",
    func=recommend_improvements,
    description="Get improvement recommendations",
    category="recommendations",
)
