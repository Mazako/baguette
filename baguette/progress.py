import fcntl
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class Progress:
    def __init__(self, path: Path) -> None:
        self.path = path

    def read(self) -> set[str]:
        try:
            content = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return set()

        data = json.loads(content)
        if not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1:
            raise ValueError("Nieobsługiwana wersja pliku postępu.")
        ids = data.get("completedLessonIds")
        if not isinstance(ids, list) or not all(isinstance(item, str) and item.strip() for item in ids):
            raise ValueError("Niepoprawna lista ukończonych lekcji.")
        return set(ids)

    def complete(self, lesson_id: str) -> None:
        lock_path = self.path.with_name(f".{self.path.name}.lock")
        with lock_path.open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            completed = self.read()
            if lesson_id in completed:
                return
            completed.add(lesson_id)

            data = {"version": 1, "completedLessonIds": sorted(completed)}
            temporary_path = None
            try:
                with NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8", delete=False) as file:
                    temporary_path = Path(file.name)
                    json.dump(data, file, ensure_ascii=False, indent=2)
                    file.write("\n")
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary_path, self.path)
            finally:
                if temporary_path is not None:
                    temporary_path.unlink(missing_ok=True)
