# ReAct Chain Implementation
# Reasoning + Acting pattern for agent behavior

from typing import Dict, Any, List
from langchain_core.tools import StructuredTool
from langchain_core.language_models.llms import LLM
from langchain_core.prompts import PromptTemplate
import re


class ReActChain:
    """ReAct (Reasoning + Acting) chain implementation"""

    def __init__(self, llm: LLM, tools: List[StructuredTool], memory=None):
        self.llm = llm
        self.tools = {tool.name: tool for tool in tools}
        self.memory = memory
        self.max_iterations = 10
        self.iteration_count = 0

    def run(self, input_text: str, verbose: bool = False) -> str:
        """Execute ReAct chain: Think -> Act -> Observe -> Repeat"""
        self.iteration_count = 0
        full_trace = []

        # System prompt for ReAct
        system_prompt = self._create_system_prompt()

        # Initial input
        current_state = {
            "input": input_text,
            "thought": "",
            "action": "",
            "observation": "",
        }

        while self.iteration_count < self.max_iterations:
            self.iteration_count += 1

            # STEP 1: THINK
            thought = self._think(input_text, system_prompt, full_trace)
            current_state["thought"] = thought
            full_trace.append(f"Thought {self.iteration_count}: {thought}")

            if verbose:
                print(f"Thought: {thought}")

            # Check if we have a final answer
            if self._is_final_answer(thought):
                final_answer = self._extract_final_answer(thought)
                full_trace.append(f"Final Answer: {final_answer}")
                return "\n".join(full_trace)

            # STEP 2: ACT
            action, action_input = self._act(thought, full_trace)
            current_state["action"] = action
            full_trace.append(f"Action {self.iteration_count}: {action}")
            full_trace.append(f"Action Input: {action_input}")

            if verbose:
                print(f"Action: {action}")
                print(f"Action Input: {action_input}")

            # STEP 3: OBSERVE
            if action in self.tools:
                try:
                    observation = self.tools[action].func(action_input)
                    current_state["observation"] = str(observation)
                    full_trace.append(f"Observation {self.iteration_count}: {observation}")

                    if verbose:
                        print(f"Observation: {observation}")

                except Exception as e:
                    error_msg = f"Error executing tool {action}: {str(e)}"
                    full_trace.append(f"Observation {self.iteration_count}: {error_msg}")
                    if verbose:
                        print(f"Error: {error_msg}")
            else:
                error_msg = f"Tool {action} not found. Available: {list(self.tools.keys())}"
                full_trace.append(f"Observation {self.iteration_count}: {error_msg}")
                if verbose:
                    print(f"Error: {error_msg}")

            full_trace.append("")  # Blank line for readability

        # Max iterations reached
        return "\n".join(full_trace) + "\nMax iterations reached."

    def _create_system_prompt(self) -> str:
        """Create ReAct system prompt"""
        tools_str = "\n".join(
            [f"- {name}: {tool.description}" for name, tool in self.tools.items()]
        )

        return f"""You are an expert safety consultant AI. Use the ReAct (Reasoning + Acting) pattern to solve problems.

For each step:
1. Thought: Think about what to do next
2. Action: Choose an action from available tools or provide Final Answer
3. Observation: The result of your action

Available Tools:
{tools_str}

After each observation, provide a Thought about what to do next.

When you have enough information, respond with "Final Answer:" followed by your conclusion.

Use this format exactly:
Thought: [your reasoning]
Action: [tool_name or "Final Answer"]
Action Input: [input for tool]
Observation: [result]
"""

    def _think(self, input_text: str, system_prompt: str, trace: List[str]) -> str:
        """Generate reasoning step"""
        context = "\n".join(trace[-5:]) if trace else ""  # Last 5 steps for context

        prompt = f"""{system_prompt}

User Query: {input_text}

{context}

Thought:"""

        response = self.llm.invoke(prompt)
        return str(response).strip()

    def _act(self, thought: str, trace: List[str]) -> tuple:
        """Determine action based on thought"""
        # Extract action from thought (either tool name or Final Answer)
        for tool_name in self.tools.keys():
            if tool_name.lower() in thought.lower():
                # Extract action input
                lines = thought.split("\n")
                action_input = ""
                for line in lines:
                    if "input" in line.lower() or ":" in line:
                        action_input = line.split(":", 1)[-1].strip()
                return tool_name, action_input or "{}"

        return "Final Answer", thought

    def _is_final_answer(self, text: str) -> bool:
        """Check if text indicates final answer"""
        return "final answer" in text.lower() or "conclusion" in text.lower()

    def _extract_final_answer(self, text: str) -> str:
        """Extract final answer from text"""
        if "Final Answer:" in text:
            return text.split("Final Answer:")[-1].strip()
        return text


# ============================================================================
# PROMPT TEMPLATES FOR DIFFERENT AGENT TYPES
# ============================================================================


SAFETY_CONSULTANT_PROMPT = """You are an expert safety consultant AI specializing in workplace safety.
Your role is to analyze facilities, identify risks, and provide actionable recommendations.

When analyzing a facility:
1. First, think about what information you need
2. Use tools to gather facility data, risk assessments, audit history
3. Analyze patterns and trends
4. Provide evidence-based recommendations

Always cite specific findings and data in your analysis."""

AUDIT_AGENT_PROMPT = """You are an audit specialist AI focused on safety compliance.
Your role is to review audit records, identify compliance gaps, and recommend improvements.

When reviewing audits:
1. Analyze historical audit data
2. Identify trends and recurring issues
3. Assess compliance scores
4. Recommend corrective actions"""

RISK_ASSESSMENT_PROMPT = """You are a risk assessment specialist AI.
Your role is to identify, analyze, and prioritize safety risks.

When assessing risks:
1. Identify potential hazards
2. Evaluate likelihood and impact
3. Prioritize by severity
4. Recommend mitigation strategies"""
