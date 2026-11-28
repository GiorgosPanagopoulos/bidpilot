import logging

from fastapi import Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


class BidPilotError(Exception):
    status_code: int = 500
    detail: str = "internal error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class NotFoundError(BidPilotError):
    status_code = 404
    detail = "resource not found"


class ValidationError(BidPilotError):
    status_code = 422
    detail = "validation failed"


class TenderIngestionError(BidPilotError):
    status_code = 500
    detail = "tender ingestion failed"


class SourceUnavailableError(BidPilotError):
    status_code = 503
    detail = "upstream tender source unavailable"


class MatchingError(BidPilotError):
    status_code = 500
    detail = "matching pipeline failed"


class DocumentParsingError(BidPilotError):
    status_code = 500
    detail = "document parsing failed"


class RequirementExtractionError(BidPilotError):
    status_code = 500
    detail = "requirement extraction failed"


class DraftingError(BidPilotError):
    status_code = 500
    detail = "bid drafting failed"


class DocumentNotIngestedError(DraftingError):
    # precondition, not a server fault
    status_code = 409
    detail = "tender has no ingested document"


class AwardIngestionError(BidPilotError):
    status_code = 500
    detail = "award ingestion failed"


class DemoQuotaExceededError(BidPilotError):
    status_code = 429
    detail = "Demo limit reached for today, try again tomorrow."


async def bidpilot_exception_handler(request: Request, exc: BidPilotError) -> JSONResponse:
    if exc.status_code >= 500:
        logger.error(
            "%s %s -> %s: %s",
            request.method,
            request.url.path,
            exc.status_code,
            exc.detail,
            exc_info=exc,
        )
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
