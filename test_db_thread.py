import asyncio
import os
from app.database import Database
from app.idempotency import IdempotencyStore

# Test single-threaded operation
db = Database("sqlite:///test_thread_fix.sqlite")
store = IdempotencyStore(db)

async def test():
    outcome, _ = await store.claim("test-key", "hash", "message")
    assert outcome == "new", f"Expected new, got {outcome}"
    await store.finalize("test-key", "succeeded", "200", "{}", {}, "")
    record = await store.get("test-key")
    assert record is not None
    print("SUCCESS: Single-threaded operation works")
    await db.close()

asyncio.run(test())

os.remove("test_thread_fix.sqlite")