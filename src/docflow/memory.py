"""Conversation memory for the agent loop."""

from __future__ import annotations

from typing import Dict, List


class ConversationMemory:
    """The message list handed to the planner on every turn.

    The system prompt is never dropped. When the run grows long the middle
    is trimmed instead of the head, so the agent keeps its goal.
    """

    def __init__(self, system_prompt: str, max_messages: int = 40) -> None:
        self.system_prompt = system_prompt
        self.max_messages = max(4, max_messages)
        self._messages: List[Dict[str, str]] = []
        if system_prompt:
            self._messages.append({"role": "system", "content": system_prompt})

    def add(self, role: str, content: str) -> None:
        self._messages.append({"role": role, "content": content})
        self._trim()

    def messages(self) -> List[Dict[str, str]]:
        return list(self._messages)

    def _trim(self) -> None:
        if len(self._messages) <= self.max_messages:
            return
        head = self._messages[:1]
        keep = max(1, self.max_messages - len(head))
        self._messages = head + self._messages[-keep:]
