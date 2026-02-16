# Natural Reasoning Agent - Base Class
# LangChain-based reasoning agent for safety consulting

from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod
from langchain_core.tools import tool, StructuredTool
from langchain_community.llms import OpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Alias for compatibility
agent_tool = tool


class NaturalReasoningAgent(ABC):
    """Base class for AI agents using LangChain's ReAct pattern"""

    def __init__(
        self,
        agent_name: str,
        llm_model: str = "gpt-4",
        temperature: float = 0.2,
        max_tokens: int = 2000,
        memory_backend: str = "memory",
        context_window: int = 4000,
    ):
        """Initialize the reasoning agent"""
        self.agent_name = agent_name
        self.llm_model = llm_model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.memory_backend = memory_backend
        self.context_window = context_window

        # Initialize LLM
        self.llm = OpenAI(
            model_name=llm_model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # Initialize memory as message list
        self.message_history: List[BaseMessage] = []
        self.max_context_window = context_window

        # Tool registry
        self.tools: Dict[str, StructuredTool] = {}
        self.tool_descriptions: Dict[str, str] = {}

    def register_tool(self, name: str, func: callable, description: str):
        """Register a tool that the agent can use"""
        self.tools[name] = StructuredTool.from_func(
            func=func,
            name=name,
            description=description,
        )
        self.tool_descriptions[name] = description
        logger.info(f"Tool registered: {name}")

    def get_tools_list(self) -> List[StructuredTool]:
        """Get list of available tools"""
        return list(self.tools.values())

    def run(
        self,
        input_text: str,
        session_id: str,
        max_iterations: int = 10,
        verbose: bool = False,
    ) -> Dict[str, Any]:
        """Run the agent with input and return reasoning trace"""
        try:
            # Log input
            logger.info(f"Agent {self.agent_name} input: {input_text[:100]}...")

            # Add session context to memory
            self.message_history.append(HumanMessage(content=input_text))

            # Create reasoning chain
            chain = self._create_reasoning_chain(max_iterations, verbose)

            # Run agent
            result = chain.run(input_text=input_text)

            # Prepare response
            response = {
                "agent": self.agent_name,
                "input": input_text,
                "output": result,
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "tools_used": self._extract_tools_used(result),
                "reasoning_trace": self._extract_reasoning_trace(result),
                "success": True,
            }

            # Add to memory
            self.message_history.append(AIMessage(content=result))

            logger.info(f"Agent {self.agent_name} completed successfully")
            return response

        except Exception as e:
            logger.error(f"Agent {self.agent_name} error: {str(e)}")
            return {
                "agent": self.agent_name,
                "input": input_text,
                "output": None,
                "error": str(e),
                "success": False,
                "timestamp": datetime.utcnow().isoformat(),
            }

    @abstractmethod
    def _create_reasoning_chain(self, max_iterations: int, verbose: bool):
        """Create the reasoning chain (implemented by subclasses)"""
        pass

    def _extract_tools_used(self, result: str) -> List[str]:
        """Extract tool names from reasoning trace"""
        tools_used = []
        for tool_name in self.tools.keys():
            if tool_name in result:
                tools_used.append(tool_name)
        return tools_used

    def _extract_reasoning_trace(self, result: str) -> List[str]:
        """Extract reasoning steps from result"""
        # Parse ReAct chain output for thinking, acting, observing steps
        trace = []
        lines = result.split("\n")
        for line in lines:
            if any(
                marker in line
                for marker in ["Thought:", "Action:", "Observation:", "Final Answer:"]
            ):
                trace.append(line.strip())
        return trace

    def get_memory_summary(self) -> Dict[str, Any]:
        """Get memory usage summary"""
        return {
            "total_messages": len(self.message_history),
            "user_messages": sum(1 for m in self.message_history if m.type == "human"),
            "assistant_messages": sum(1 for m in self.message_history if m.type == "ai"),
            "memory_backend": self.memory_backend,
        }

    def clear_memory(self):
        """Clear conversation memory (use with caution)"""
        self.message_history.clear()
        logger.info(f"Memory cleared for agent {self.agent_name}")


# ============================================================================
# TOOL DECORATORS FOR EASY REGISTRATION
# ============================================================================


def agent_tool(description: str):
    """Decorator to create agent tools"""

    def decorator(func):
        func._agent_tool = True
        func._tool_description = description
        return func

    return decorator


# ============================================================================
# EXAMPLE TOOLS
# ============================================================================


@agent_tool("Get risk assessment for a facility")
def risk_assessment(facility_id: str, facility_type: str) -> Dict[str, Any]:
    """Example tool: Risk assessment"""
    return {
        "facility_id": facility_id,
        "type": facility_type,
        "risks": [
            {"category": "electrical", "severity": "high"},
            {"category": "chemical", "severity": "medium"},
            {"category": "mechanical", "severity": "low"},
        ],
    }


@agent_tool("Query audit history for a facility")
def audit_history(facility_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Example tool: Audit history"""
    return [
        {
            "date": "2026-02-10",
            "status": "passed",
            "findings": 2,
        },
        {
            "date": "2026-01-15",
            "status": "passed_with_observations",
            "findings": 5,
        },
    ]


@agent_tool("Get current safety metrics")
def safety_metrics(facility_id: str) -> Dict[str, Any]:
    """Example tool: Safety metrics"""
    return {
        "facility_id": facility_id,
        "compliance_score": 0.92,
        "incident_rate": 0.1,
        "training_coverage": 0.95,
    }
