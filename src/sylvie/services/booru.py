from dataclasses import dataclass

from sylvie.exceptions import AppError
from sylvie.http import HTTPClient

BLOCKED_TAGS = {
    "loli",
    "lolicon",
    "shota",
    "shotacon",
    "rape",
    "bestiality",
    "zoophilia",
    "animal_abuse",
    "animal_cruelty",
    "gore",
    "snuff",
    "self_harm",
    "suicide",
    "anorexia",
}


@dataclass(slots=True)
class Post:
    id: int
    file_url: str
    source: str
    tags: str


class BooruClient:
    def __init__(
        self,
        client: HTTPClient,
        base_url: str,
        auth_params: dict[str, str] | None = None,
    ) -> None:
        self.client = client
        self.base_url = base_url
        self.auth_params = auth_params or {}

    async def random_post(self, tags: str = "") -> Post | None:
        blocked_tags = [item for item in tags.split() if item in BLOCKED_TAGS]

        if blocked_tags:
            raise AppError("booru_blocked_tags", tags=" ".join(blocked_tags))

        params = {
            **self.auth_params,
            "page": "dapi",
            "s": "post",
            "q": "index",
            "json": "1",
            "tags": f"sort:random {tags} {' '.join(f'-{tag}' for tag in BLOCKED_TAGS)}".strip(),
        }

        posts = await self.client.get_json(
            self.base_url,
            params=params,
        )

        if not posts:
            return None

        post = posts[0]
        file_url = post.get("file_url")

        if not file_url:
            return None

        return Post(
            id=int(post["id"]),
            file_url=file_url,
            source=(post.get("source") or "").strip(),
            tags=post.get("tags") or "",
        )
