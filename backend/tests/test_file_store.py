import time

import pytest

from app.utils.file_store import FileStore


@pytest.fixture
def store(tmp_path):
    return FileStore(base_path=tmp_path)


class TestSave:
    @pytest.mark.asyncio
    async def test_creates_file_and_returns_relative_path(self, store, tmp_path):
        rel = await store.save("proj", "task", "run", "step", "out.txt", "hello")
        assert rel == "proj/task/run/step/out.txt"
        assert (tmp_path / rel).read_text() == "hello"

    @pytest.mark.asyncio
    async def test_overwrites_existing_file(self, store, tmp_path):
        await store.save("p", "t", "r", "s", "f.txt", "v1")
        await store.save("p", "t", "r", "s", "f.txt", "v2")
        assert (tmp_path / "p/t/r/s/f.txt").read_text() == "v2"


class TestRead:
    @pytest.mark.asyncio
    async def test_reads_saved_file(self, store):
        await store.save("p", "t", "r", "s", "f.txt", "content")
        result = await store.read("p/t/r/s/f.txt")
        assert result == "content"

    @pytest.mark.asyncio
    async def test_raises_on_missing_file(self, store):
        with pytest.raises(FileNotFoundError):
            await store.read("nonexistent/path.txt")


class TestListArtifacts:
    @pytest.mark.asyncio
    async def test_lists_saved_files(self, store):
        await store.save("p", "t", "r", "s", "a.txt", "a")
        await store.save("p", "t", "r", "s", "b.txt", "b")
        names = await store.list_artifacts("p", "t", "r", "s")
        assert sorted(names) == ["a.txt", "b.txt"]

    @pytest.mark.asyncio
    async def test_returns_empty_for_missing_dir(self, store):
        names = await store.list_artifacts("no", "such", "dir", "exists")
        assert names == []


class TestMarkPartialArtifacts:
    @pytest.mark.asyncio
    async def test_renames_recent_files(self, store, tmp_path):
        before = time.time() - 10
        await store.save("p", "t", "r", "s", "old.txt", "old")
        # Set old mtime
        old_file = tmp_path / "p/t/r/s/old.txt"
        import os
        os.utime(old_file, (before, before))

        after = time.time() - 1
        await store.save("p", "t", "r", "s", "new.txt", "new")

        await store.mark_partial_artifacts("p", "t", "r", "s", after)

        names = await store.list_artifacts("p", "t", "r", "s")
        assert "old.txt" in names
        assert "new_partial.txt" in names
        assert "new.txt" not in names

    @pytest.mark.asyncio
    async def test_skips_already_partial(self, store, tmp_path):
        await store.save("p", "t", "r", "s", "file_partial.txt", "x")
        ts = time.time() - 100
        await store.mark_partial_artifacts("p", "t", "r", "s", ts)
        names = await store.list_artifacts("p", "t", "r", "s")
        assert "file_partial.txt" in names

    @pytest.mark.asyncio
    async def test_no_error_on_missing_dir(self, store):
        # Should not raise
        await store.mark_partial_artifacts("no", "dir", "here", "s", 0.0)
