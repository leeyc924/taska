import asyncio
from pathlib import Path
from app.config import settings


class FileStore:
    def __init__(self, base_path: Path | None = None) -> None:
        self.base_path = base_path or settings.artifact_base_path

    async def save(
        self,
        project_id: str,
        task_id: str,
        run_id: str,
        step_id: str,
        filename: str,
        content: str,
    ) -> str:
        dir_path = self.base_path / project_id / task_id / run_id / step_id
        await asyncio.to_thread(dir_path.mkdir, parents=True, exist_ok=True)
        file_path = dir_path / filename
        await asyncio.to_thread(file_path.write_text, content)
        return str(file_path.relative_to(self.base_path))

    async def read(self, relative_path: str) -> str:
        file_path = self.base_path / relative_path
        return await asyncio.to_thread(file_path.read_text)

    async def list_artifacts(
        self,
        project_id: str,
        task_id: str,
        run_id: str,
        step_id: str,
    ) -> list[str]:
        dir_path = self.base_path / project_id / task_id / run_id / step_id
        if not await asyncio.to_thread(dir_path.exists):
            return []
        files = await asyncio.to_thread(lambda: list(dir_path.iterdir()))
        return [f.name for f in files if f.is_file()]

    async def mark_partial_artifacts(
        self,
        project_id: str,
        task_id: str,
        run_id: str,
        step_id: str,
        started_at_timestamp: float,
    ) -> None:
        await asyncio.to_thread(
            self._mark_partial_sync,
            project_id,
            task_id,
            run_id,
            step_id,
            started_at_timestamp,
        )

    def _mark_partial_sync(
        self,
        project_id: str,
        task_id: str,
        run_id: str,
        step_id: str,
        started_at_timestamp: float,
    ) -> None:
        dir_path = self.base_path / project_id / task_id / run_id / step_id
        if not dir_path.exists():
            return
        for f in dir_path.iterdir():
            if (
                f.is_file()
                and f.stat().st_mtime > started_at_timestamp
                and "_partial" not in f.name
            ):
                new_name = f.stem + "_partial" + f.suffix
                f.rename(dir_path / new_name)
