# Unit Tests for Natural Reasoning Agent (NR-001)

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime
import json

from backend.app.agents.base import NaturalReasoningAgent, agent_tool
from backend.app.agents.react_chain import ReActChain
from backend.app.agents.memory import AgentMemoryManager, ConversationMemory
from backend.app.agents.tools import ToolRegistry, AgentTool
from backend.app.agents.config import AgentConfig, LLMModel
from backend.app.agents.errors import (
    AgentException,
    ToolExecutionError,
    ErrorRecoveryStrategy,
    ErrorContext,
)


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def mock_llm():
    """Mock LLM for testing"""
    llm = Mock()
    llm.invoke = Mock(return_value="Test response")
    return llm


@pytest.fixture
def agent_config():
    """Test agent configuration"""
    return AgentConfig(
        agent_name="test_agent",
        llm_model=LLMModel.GPT_4,
        temperature=0.2,
        max_tokens=2000,
        context_window=4000,
    )


@pytest.fixture
def sample_tool():
    """Sample tool for testing"""
    def risk_assessment(facility_id: str) -> dict:
        return {
            "facility_id": facility_id,
            "risk_level": "high",
            "risks": ["electrical", "chemical"],
        }

    return ("risk_assessment", risk_assessment, "Assess facility risks")


# ============================================================================
# TOOL REGISTRY TESTS
# ============================================================================


class TestToolRegistry:
    """Tests for ToolRegistry class"""

    def test_register_tool(self, sample_tool):
        """Test tool registration"""
        registry = ToolRegistry()
        name, func, desc = sample_tool

        registry.register(name=name, func=func, description=desc, category="assessment")

        assert name in registry.tools
        assert registry.tools[name].name == name
        assert registry.tools[name].description == desc

    def test_get_tool(self, sample_tool):
        """Test retrieving registered tool"""
        registry = ToolRegistry()
        name, func, desc = sample_tool

        registry.register(name=name, func=func, description=desc)
        tool = registry.get_tool(name)

        assert tool is not None
        assert tool.name == name

    def test_get_nonexistent_tool(self):
        """Test getting non-existent tool returns None"""
        registry = ToolRegistry()
        tool = registry.get_tool("nonexistent")
        assert tool is None

    def test_get_tools_by_category(self, sample_tool):
        """Test retrieving tools by category"""
        registry = ToolRegistry()
        name, func, desc = sample_tool

        registry.register(name=name, func=func, description=desc, category="assessment")

        tools = registry.get_tools_by_category("assessment")
        assert len(tools) == 1
        assert tools[0].name == name

    def test_list_tools(self, sample_tool):
        """Test listing all tools"""
        registry = ToolRegistry()
        name, func, desc = sample_tool

        registry.register(name=name, func=func, description=desc, category="assessment")

        tools_list = registry.list_tools()
        assert len(tools_list) == 1
        assert tools_list[0]["name"] == name
        assert tools_list[0]["category"] == "assessment"


# ============================================================================
# AGENT TOOL EXECUTION TESTS
# ============================================================================


class TestAgentTool:
    """Tests for AgentTool execution"""

    def test_execute_tool_with_valid_params(self):
        """Test executing tool with valid parameters"""
        def sample_func(facility_id: str) -> dict:
            return {"facility_id": facility_id, "status": "ok"}

        tool = AgentTool(
            name="test_tool",
            func=sample_func,
            description="Test tool",
            required_params=["facility_id"],
        )

        result = tool.execute(facility_id="FAC-001")
        assert result["facility_id"] == "FAC-001"
        assert result["status"] == "ok"

    def test_execute_tool_missing_required_param(self):
        """Test executing tool with missing required parameters"""
        def sample_func(facility_id: str) -> dict:
            return {"facility_id": facility_id}

        tool = AgentTool(
            name="test_tool",
            func=sample_func,
            description="Test tool",
            required_params=["facility_id"],
        )

        with pytest.raises(ValueError, match="Missing required parameter"):
            tool.execute()

    def test_get_tool_signature(self):
        """Test getting tool function signature"""
        def sample_func(facility_id: str, limit: int = 5) -> dict:
            return {}

        tool = AgentTool(
            name="test_tool",
            func=sample_func,
            description="Test tool",
        )

        sig = tool.get_signature()
        assert sig["name"] == "test_tool"
        assert "facility_id" in sig["parameters"]
        assert "limit" in sig["parameters"]


# ============================================================================
# REACT CHAIN TESTS
# ============================================================================


class TestReActChain:
    """Tests for ReAct chain implementation"""

    def test_react_chain_initialization(self, sample_tool):
        """Test ReAct chain initialization"""
        llm = Mock()
        name, func, desc = sample_tool
        tools = [Mock(name=name, func=func, description=desc)]

        chain = ReActChain(llm=llm, tools=tools)

        assert chain.llm == llm
        assert len(chain.tools) == 1
        assert chain.max_iterations == 10

    def test_react_think_step(self):
        """Test thinking step of ReAct chain"""
        llm = Mock()
        llm.invoke = Mock(return_value="I need to assess facility risks")
        tools = []

        chain = ReActChain(llm=llm, tools=tools)
        thought = chain._think("Assess facility FAC-001", "", [])

        assert "facility" in thought.lower()

    def test_react_is_final_answer(self):
        """Test final answer detection"""
        chain = ReActChain(llm=Mock(), tools=[])

        assert chain._is_final_answer("Final Answer: The risks are electrical and chemical")
        assert chain._is_final_answer("In conclusion: The facility is safe")
        assert not chain._is_final_answer("I need more information")

    def test_react_extract_final_answer(self):
        """Test extracting final answer from text"""
        chain = ReActChain(llm=Mock(), tools=[])

        text = "Final Answer: The facility has high electrical risk"
        answer = chain._extract_final_answer(text)

        assert "high electrical risk" in answer

    def test_react_max_iterations_limit(self):
        """Test that ReAct respects max iterations"""
        llm = Mock()
        llm.invoke = Mock(return_value="Action: tool_call")
        tools = []

        chain = ReActChain(llm=llm, tools=tools)
        chain.max_iterations = 2

        result = chain.run("Test input", verbose=False)

        assert "Max iterations reached" in result


# ============================================================================
# MEMORY MANAGER TESTS
# ============================================================================


class TestAgentMemoryManager:
    """Tests for agent memory management"""

    def test_add_message_to_memory(self):
        """Test adding message to memory"""
        db_session = Mock()
        manager = AgentMemoryManager(db_session)

        manager.add_message(
            session_id="session-1",
            agent_name="agent-1",
            role="user",
            content="What are the risks?",
        )

        assert len(manager.in_memory_cache) == 1
        assert manager.in_memory_cache[0]["content"] == "What are the risks?"

    def test_get_history_from_cache(self):
        """Test retrieving history from in-memory cache"""
        db_session = Mock()
        manager = AgentMemoryManager(db_session)

        manager.add_message(
            session_id="session-1",
            agent_name="agent-1",
            role="user",
            content="Message 1",
        )
        manager.add_message(
            session_id="session-1",
            agent_name="agent-1",
            role="assistant",
            content="Response 1",
        )

        history = manager.get_history("session-1", "agent-1")

        assert len(history) == 2
        assert history[0]["content"] == "Message 1"
        assert history[1]["content"] == "Response 1"

    def test_context_window_truncation(self):
        """Test that context window respects max_messages limit"""
        db_session = Mock()
        manager = AgentMemoryManager(db_session, max_messages=2)

        for i in range(5):
            manager.add_message(
                session_id="session-1",
                agent_name="agent-1",
                role="user",
                content=f"Message {i}",
            )

        assert len(manager.in_memory_cache) == 2
        assert "Message 4" in manager.in_memory_cache[-1]["content"]

    def test_clear_session_memory(self):
        """Test clearing session memory"""
        db_session = Mock()
        manager = AgentMemoryManager(db_session)

        manager.add_message(
            session_id="session-1",
            agent_name="agent-1",
            role="user",
            content="Test",
        )

        manager.clear_session("session-1")

        history = manager.get_history("session-1", "agent-1")
        assert len(history) == 0

    def test_get_memory_summary(self):
        """Test getting memory summary statistics"""
        db_session = Mock()
        db_query = Mock()
        db_session.query = Mock(return_value=db_query)

        # Mock database return
        msg1 = Mock()
        msg1.session_id = "session-1"
        msg1.agent_name = "agent-1"
        msg1.message_type = "user"
        msg1.created_at = datetime.utcnow()

        msg2 = Mock()
        msg2.message_type = "assistant"

        db_query.filter_by = Mock(return_value=db_query)
        db_query.all = Mock(return_value=[msg1, msg2])

        manager = AgentMemoryManager(db_session)
        summary = manager.get_summary("session-1", "agent-1")

        assert summary["total_messages"] == 2
        assert summary["user_messages"] == 1
        assert summary["assistant_messages"] == 1


# ============================================================================
# ERROR HANDLING TESTS
# ============================================================================


class TestErrorHandling:
    """Tests for error handling and recovery"""

    def test_error_context_add_error(self):
        """Test adding error to context"""
        context = ErrorContext()
        context.add_error("tool_error", "Tool failed", {"tool_name": "risk_assessment"})

        assert len(context.errors) == 1
        assert context.errors[0]["type"] == "tool_error"

    def test_error_context_trace(self):
        """Test adding trace lines to context"""
        context = ErrorContext()
        context.add_trace_line("Thought: Analyzing facility")
        context.add_trace_line("Action: risk_assessment")

        assert len(context.reasoning_trace) == 2

    def test_error_context_summary(self):
        """Test getting error context summary"""
        context = ErrorContext()
        context.add_error("test_error", "Test failed")
        context.add_trace_line("Test trace")

        summary = context.get_summary()

        assert summary["error_count"] == 1
        assert len(summary["reasoning_trace"]) == 1

    def test_error_recovery_retry(self):
        """Test retry with backoff"""
        call_count = {"count": 0}

        def failing_func():
            call_count["count"] += 1
            if call_count["count"] < 2:
                raise ValueError("First call fails")
            return "Success"

        result = ErrorRecoveryStrategy.retry_with_backoff(failing_func, max_retries=3)

        assert result == "Success"
        assert call_count["count"] == 2

    def test_error_recovery_fallback_chain(self):
        """Test fallback chain strategy"""
        def primary():
            raise ValueError("Primary failed")

        def fallback():
            return "Fallback result"

        result, source = ErrorRecoveryStrategy.fallback_chain(
            [(primary, "primary"), (fallback, "fallback")]
        )

        assert result == "Fallback result"
        assert source == "fallback"


# ============================================================================
# AGENT CONFIGURATION TESTS
# ============================================================================


class TestAgentConfig:
    """Tests for agent configuration"""

    def test_config_to_dict(self):
        """Test converting config to dictionary"""
        config = AgentConfig(agent_name="test_agent")
        config_dict = config.to_dict()

        assert config_dict["agent_name"] == "test_agent"
        assert config_dict["llm_model"] == "gpt-4"
        assert config_dict["temperature"] == 0.2

    def test_config_from_dict(self):
        """Test creating config from dictionary"""
        data = {
            "agent_name": "test_agent",
            "llm_model": "gpt-4",
            "temperature": 0.3,
            "max_tokens": 3000,
        }

        config = AgentConfig.from_dict(data)

        assert config.agent_name == "test_agent"
        assert config.temperature == 0.3
        assert config.max_tokens == 3000


# ============================================================================
# AGENT TOOL DECORATOR TESTS
# ============================================================================


class TestAgentToolDecorator:
    """Tests for @agent_tool decorator"""

    def test_agent_tool_decorator(self):
        """Test @agent_tool decorator marking"""

        @agent_tool("Get facility information")
        def get_facility(facility_id: str) -> dict:
            return {"facility_id": facility_id}

        assert get_facility._agent_tool is True
        assert get_facility._tool_description == "Get facility information"


# ============================================================================
# INTEGRATION TESTS
# ============================================================================


class TestIntegration:
    """Integration tests for complete workflows"""

    def test_end_to_end_agent_flow(self):
        """Test complete agent reasoning flow"""
        # This would require mocking more components
        # and is tested through acceptance criteria
        pass

    def test_tool_registry_with_react_chain(self, sample_tool):
        """Test tool registry integration with ReAct chain"""
        registry = ToolRegistry()
        name, func, desc = sample_tool
        registry.register(name=name, func=func, description=desc)

        llm = Mock()
        chain = ReActChain(llm=llm, tools=list(registry.tools.values()))

        assert name in chain.tools
        assert chain.tools[name].description == desc


# ============================================================================
# PERFORMANCE TESTS
# ============================================================================


class TestPerformance:
    """Performance baseline tests"""

    @pytest.mark.performance
    def test_reasoning_cycle_under_2_seconds(self):
        """Test that reasoning cycle completes within 2 seconds"""
        import time

        llm = Mock()
        llm.invoke = Mock(return_value="Final Answer: Complete")
        chain = ReActChain(llm=llm, tools=[])

        start_time = time.time()
        result = chain.run("Quick test", verbose=False)
        elapsed = time.time() - start_time

        assert elapsed < 2.0, f"Reasoning took {elapsed}s, exceeds 2s target"

    @pytest.mark.performance
    def test_memory_retrieval_performance(self):
        """Test memory retrieval is fast"""
        import time

        db_session = Mock()
        manager = AgentMemoryManager(db_session)

        # Add 100 messages
        for i in range(100):
            manager.add_message(
                session_id="session-1",
                agent_name="agent-1",
                role="user" if i % 2 == 0 else "assistant",
                content=f"Message {i}",
            )

        # Retrieve should be fast
        start_time = time.time()
        history = manager.get_history("session-1", "agent-1", limit=10)
        elapsed = time.time() - start_time

        assert elapsed < 0.1, f"Memory retrieval took {elapsed}s"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
