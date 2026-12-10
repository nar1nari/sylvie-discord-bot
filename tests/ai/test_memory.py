from __future__ import annotations

from sylvie.ai.memory import MemoryStore, create_remember_tool
from sylvie.config import Config


def test_scope() -> None:
    assert MemoryStore._scope("123:456") == 123
    assert MemoryStore._scope("9") == 9


async def test_add_and_load(db_config: Config) -> None:
    store = MemoryStore()

    assert await store.add("1:2", "  fact  ") == "Remembered."
    assert await store.add("1:2", "   ") == "Пустой факт проигнорирован."

    facts = await store.load("1:2")

    assert [fact["fact"] for fact in facts] == ["fact"]
    assert facts[0]["added_at"]


async def test_add_trims_overflow(db_config: Config) -> None:
    store = MemoryStore(max_facts=2)

    await store.add("1:2", "a")
    await store.add("1:2", "b")
    await store.add("1:2", "c")

    facts = await store.load("1:2")

    assert [fact["fact"] for fact in facts] == ["b", "c"]


async def test_scopes_are_isolated(db_config: Config) -> None:
    store = MemoryStore()

    await store.add("1:2", "a")
    await store.add("3:4", "b")

    assert [f["fact"] for f in await store.load("1:2")] == ["a"]
    assert [f["fact"] for f in await store.load("3:4")] == ["b"]


async def test_forget_by_ids(db_config: Config) -> None:
    store = MemoryStore()
    for fact in ("a", "b", "c"):
        await store.add("1:2", fact)

    removed, invalid = await store.forget_by_ids("1:2", [1, 3, 99, 0])

    assert [fact["fact"] for fact in removed] == ["a", "c"]
    assert invalid == [0, 99]
    assert [f["fact"] for f in await store.load("1:2")] == ["b"]


async def test_forget_duplicate_ids(db_config: Config) -> None:
    store = MemoryStore()
    await store.add("1:2", "a")

    removed, invalid = await store.forget_by_ids("1:2", [1, 1])

    assert len(removed) == 1
    assert invalid == []


async def test_clear(db_config: Config) -> None:
    store = MemoryStore()
    await store.add("1:2", "a")
    await store.add("3:4", "b")

    await store.clear("1:2")

    assert await store.load("1:2") == []
    assert len(await store.load("3:4")) == 1


async def test_get_prompt_block(db_config: Config) -> None:
    store = MemoryStore()

    assert await store.get_prompt_block("1:2") == ""

    await store.add("1:2", "likes tea")

    block = await store.get_prompt_block("1:2")

    assert "<known_facts>" in block
    assert "</known_facts>" in block
    assert "- likes tea" in block


async def test_remember_tool(db_config: Config) -> None:
    store = MemoryStore()
    tool = create_remember_tool(store)

    assert tool.name == "remember"
    assert "session_id" in tool.context_params
    assert await tool.call({"session_id": "1:2"}, fact="x") == "Remembered."
    assert [f["fact"] for f in await store.load("1:2")] == ["x"]
