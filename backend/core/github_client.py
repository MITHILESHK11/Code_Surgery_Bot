import time
import jwt
import httpx
import logging
from backend.core.config import settings

logger = logging.getLogger(__name__)

class GitHubAppClient:
    """
    Enterprise GitHub App client.
    Handles JWT generation and Installation Token rotation.
    """
    BASE_URL = "https://api.github.com"

    def __init__(self):
        self._installation_tokens: dict[int, tuple[str, float]] = {}

    def _generate_jwt(self) -> str:
        """Generate a 9-minute JWT for the GitHub App."""
        now = int(time.time())
        payload = {
            "iat": now - 60,
            "exp": now + 540,
            "iss": settings.GITHUB_APP_ID
        }
        # Handle newlines in secret manager keys
        private_key = settings.GITHUB_APP_PRIVATE_KEY.replace("\\n", "\n")
        return jwt.encode(payload, private_key, algorithm="RS256")

    async def get_installation_token(self, installation_id: int) -> str:
        """Fetch or refresh the short-lived installation access token."""
        cached = self._installation_tokens.get(installation_id)
        if cached:
            token, expires_at = cached
            if time.time() < expires_at - 60:
                return token

        jwt_token = self._generate_jwt()
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.BASE_URL}/app/installations/{installation_id}/access_tokens",
                headers={
                    "Authorization": f"Bearer {jwt_token}",
                    "Accept": "application/vnd.github+json",
                    "X-GitHub-Api-Version": "2022-11-28"
                }
            )
            resp.raise_for_status()
            data = resp.json()

        token = data["token"]
        expires_at = time.time() + 3600 # 1 hour
        self._installation_tokens[installation_id] = (token, expires_at)
        return token

    async def get_pr_files(self, installation_id: int, owner: str, repo: str, pr_number: int) -> list[dict]:
        """Fetch all files in a PR with automatic pagination."""
        token = await self.get_installation_token(installation_id)
        files = []
        page = 1
        async with httpx.AsyncClient() as client:
            while True:
                resp = await client.get(
                    f"{self.BASE_URL}/repos/{owner}/{repo}/pulls/{pr_number}/files",
                    headers={"Authorization": f"Bearer {token}"},
                    params={"per_page": 100, "page": page}
                )
                resp.raise_for_status()
                batch = resp.json()
                if not batch: break
                files.extend(batch)
                if len(batch) < 100: break
                page += 1
        return files
