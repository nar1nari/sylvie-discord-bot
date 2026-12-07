from typing import Any


class AppError(Exception):
    def __init__(
        self,
        key: str,
        *,
        status_code: int = 400,
        **kwargs: Any,
    ) -> None:
        self.key = key
        self.status_code = status_code
        self.kwargs = kwargs

        super().__init__(key)
