from openai import AsyncOpenAI

from config import OPENAI_API_KEY, OPENAI_EMBEDDING_MODEL, EMBEDDING_DIMENSIONS


class EmbeddingService:
    def __init__(self) -> None:
        if not OPENAI_API_KEY:
            raise ValueError('OPENAI_API_KEY is not configured')
        self._client = AsyncOpenAI(api_key=OPENAI_API_KEY)

    async def embed(self, text: str) -> list[float]:
        response = await self._client.embeddings.create(
            model=OPENAI_EMBEDDING_MODEL,
            input=text,
            dimensions=EMBEDDING_DIMENSIONS,
        )
        return list(response.data[0].embedding)


_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
