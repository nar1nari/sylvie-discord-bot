from __future__ import annotations

from sqlalchemy import delete, select

from sylvie import db
from sylvie.ai.tools import Tool
from sylvie.db.models import MemoryFact


def _to_dict(row: MemoryFact) -> dict:
    return {
        "fact": row.fact,
        "added_at": row.added_at.isoformat(timespec="seconds"),
    }


class MemoryStore:
    def __init__(self, max_facts: int = 200) -> None:
        self.max_facts = max_facts

    @staticmethod
    def _scope(session_id: str) -> int:
        return int(str(session_id).split(":", 1)[0])

    async def load(self, session_id: str) -> list[dict]:
        async with db.session_factory() as session:
            rows = await session.scalars(
                select(MemoryFact)
                .where(MemoryFact.scope_id == self._scope(session_id))
                .order_by(MemoryFact.id)
            )
            return [_to_dict(row) for row in rows]

    async def add(self, session_id: str, fact: str) -> str:
        fact = fact.strip()
        if not fact:
            return "Пустой факт проигнорирован."

        scope = self._scope(session_id)

        async with db.session_factory.begin() as session:
            session.add(MemoryFact(scope_id=scope, fact=fact))
            await session.flush()

            overflow = await session.scalars(
                select(MemoryFact.id)
                .where(MemoryFact.scope_id == scope)
                .order_by(MemoryFact.id.desc())
                .offset(self.max_facts)
            )
            overflow_ids = overflow.all()
            if overflow_ids:
                await session.execute(
                    delete(MemoryFact).where(MemoryFact.id.in_(overflow_ids))
                )

        return "Remembered."

    async def forget_by_ids(
        self, session_id: str, ids: list[int]
    ) -> tuple[list[dict], list[int]]:
        async with db.session_factory.begin() as session:
            result = await session.scalars(
                select(MemoryFact)
                .where(MemoryFact.scope_id == self._scope(session_id))
                .order_by(MemoryFact.id)
            )
            rows = result.all()

            unique_ids = set(ids)
            valid_ids = sorted(i for i in unique_ids if 1 <= i <= len(rows))
            invalid_ids = sorted(unique_ids - set(valid_ids))

            removed: list[dict] = []
            for i in valid_ids:
                removed.append(_to_dict(rows[i - 1]))
                await session.delete(rows[i - 1])

        return removed, invalid_ids

    async def clear(self, session_id: str) -> None:
        async with db.session_factory.begin() as session:
            await session.execute(
                delete(MemoryFact).where(MemoryFact.scope_id == self._scope(session_id))
            )

    async def get_prompt_block(self, session_id: str) -> str:
        facts = await self.load(session_id)
        if not facts:
            return ""
        lines = "\n".join(f"- {f['fact']}" for f in facts)
        return (
            "\n\n<known_facts>\n"
            "Facts you have already remembered about this chat. Use them only when "
            "relevant and never list or recite them unprompted.\n"
            f"{lines}\n"
            "</known_facts>"
        )


def create_remember_tool(store: MemoryStore) -> Tool:
    async def remember(fact: str, session_id: str) -> str:
        return await store.add(session_id, fact)

    remember.__doc__ = (
        "Save a short, important fact about this chat for long-term memory "
        "(e.g., the name of the person you're chatting with, an important event, an agreement). "
        "Use it only for truly important information, and don't save the same fact twice. "
        "A fact is a short, one-sentence summary."
    )

    return Tool(
        remember,
        name="remember",
        description=remember.__doc__,
        context_params={"session_id"},
    )
