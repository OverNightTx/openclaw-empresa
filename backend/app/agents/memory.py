# Memory Management for Agents
# Conversation history + PostgreSQL persistence

from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy import Column, String, Text, DateTime, Integer
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Session
import json

class Base(DeclarativeBase):
    pass


class ConversationMemory(Base):
    """Database model for conversation memory"""

    __tablename__ = "agent_memory"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(255), index=True)
    agent_name = Column(String(255), index=True)
    message_type = Column(String(20))  # "user" or "assistant"
    content = Column(Text)
    extra_metadata = Column("metadata", Text)  # JSON
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class AgentMemoryManager:
    """Manage agent conversation memory with PostgreSQL backing"""

    def __init__(self, db_session: Session, max_messages: int = 20):
        self.db = db_session
        self.max_messages = max_messages
        self.in_memory_cache: List[Dict[str, Any]] = []

    def add_message(
        self,
        session_id: str,
        agent_name: str,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
    ):
        """Add message to memory"""
        # Add to cache
        message = {
            "session_id": session_id,
            "agent_name": agent_name,
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
        }
        self.in_memory_cache.append(message)

        # Save to database
        db_message = ConversationMemory(
            session_id=session_id,
            agent_name=agent_name,
            message_type=role,
            content=content,
            extra_metadata=json.dumps(metadata or {}),
        )
        self.db.add(db_message)
        self.db.commit()

        # Trim cache if too large
        if len(self.in_memory_cache) > self.max_messages:
            self.in_memory_cache.pop(0)

    def get_history(self, session_id: str, agent_name: str, limit: int = 10) -> List[Dict]:
        """Get conversation history"""
        # First, try cache
        cached = [
            m
            for m in self.in_memory_cache
            if m["session_id"] == session_id and m["agent_name"] == agent_name
        ]
        if cached:
            return cached[-limit:]

        # Fall back to database
        messages = (
            self.db.query(ConversationMemory)
            .filter_by(session_id=session_id, agent_name=agent_name)
            .order_by(ConversationMemory.created_at.desc())
            .limit(limit)
            .all()
        )

        return [
            {
                "session_id": m.session_id,
                "agent_name": m.agent_name,
                "role": m.message_type,
                "content": m.content,
                "timestamp": m.created_at.isoformat(),
                "metadata": json.loads(m.extra_metadata) if m.extra_metadata else {},
            }
            for m in reversed(messages)
        ]

    def get_context_window(
        self, session_id: str, agent_name: str, max_tokens: int = 4000
    ) -> str:
        """Get conversation context as string (for LLM input)"""
        history = self.get_history(session_id, agent_name, limit=20)

        context_lines = []
        token_count = 0

        for msg in reversed(history):  # Most recent first
            line = f"{msg['role'].upper()}: {msg['content']}\n"
            token_count += len(line.split())

            if token_count < max_tokens:
                context_lines.append(line)
            else:
                break

        return "".join(reversed(context_lines))

    def clear_session(self, session_id: str):
        """Clear memory for session"""
        # Clear cache
        self.in_memory_cache = [
            m for m in self.in_memory_cache if m["session_id"] != session_id
        ]

        # Clear database
        self.db.query(ConversationMemory).filter_by(session_id=session_id).delete()
        self.db.commit()

    def get_summary(self, session_id: str, agent_name: str) -> Dict[str, Any]:
        """Get memory summary statistics"""
        messages = (
            self.db.query(ConversationMemory)
            .filter_by(session_id=session_id, agent_name=agent_name)
            .all()
        )

        return {
            "session_id": session_id,
            "agent_name": agent_name,
            "total_messages": len(messages),
            "user_messages": sum(1 for m in messages if m.message_type == "user"),
            "assistant_messages": sum(1 for m in messages if m.message_type == "assistant"),
            "created_at": min((m.created_at for m in messages), default=None),
            "last_message_at": max((m.created_at for m in messages), default=None),
        }
