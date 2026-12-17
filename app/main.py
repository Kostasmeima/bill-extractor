"""Η web εφαρμογή: Η σελίδα και το σημείο όπου ανεβαίνει ο λογαριασμός."""

import logging
from pathlib import Path
from typing import Annotated

import anthropic
from anthropic import Anthropic
from fastapi import Depends, FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.checks import find_problems
from app.config import settings
from app.extractor import (
    ExtractionError,
    ExtractionResult,
    UnsupportedFileError,
    extract_with_fallback,
)
from app.schemas import BillExtraction
from app.storage import SavedBill, list_bills, save_bill

MAX_FILE_BYTES = 10 * 1024 * 1024
INDEX_PAGE = Path(__file__).parent / "static" / "index.html"

logger = logging.getLogger(__name__)
app = FastAPI(title="Bill Extractor")


class SaveRequest(BaseModel):
    model: str
    extracted: BillExtraction
    corrected: BillExtraction
    ignore_problems: bool = False


class SaveResponse(BaseModel):
    id: int | None  # None όταν δεν αποθηκεύτηκε, επειδή υπάρχουν προβλήματα
    problems: dict[str, str]


def get_client() -> Anthropic:
    """Δίνει τον πελάτη του API. Τα tests τον αντικαθιστούν με ψεύτικο."""
    api_key = settings.anthropic_api_key.get_secret_value()
    if not api_key:
        raise HTTPException(503, "Λείπει το ANTHROPIC_API_KEY από το αρχείο .env.")
    return Anthropic(api_key=api_key, timeout=60, max_retries=2)


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(INDEX_PAGE)


@app.get("/health")
def health():
    has_key = bool(settings.anthropic_api_key.get_secret_value())
    return {"status": "ok", "api_key_configured": has_key, "model": settings.primary_model}


@app.post("/extract")
def extract(
    file: UploadFile, client: Annotated[Anthropic, Depends(get_client)]
) -> ExtractionResult:
    # Ένα byte παραπάνω από το όριο αρκεί για να φανεί ότι το αρχείο είναι μεγάλο.
    content = file.file.read(MAX_FILE_BYTES + 1)
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(413, "Το αρχείο ξεπερνά τα 10 MB.")

    try:
        return extract_with_fallback(
            content, client, settings.primary_model, settings.fallback_model
        )
    except UnsupportedFileError as error:
        raise HTTPException(415, str(error)) from error
    except ExtractionError as error:
        raise HTTPException(502, str(error)) from error
    except anthropic.AuthenticationError as error:
        raise HTTPException(503, "Το ANTHROPIC_API_KEY δεν είναι έγκυρο.") from error
    except anthropic.RateLimitError as error:
        raise HTTPException(503, "Πολλά αιτήματα. Δοκίμασε ξανά σε λίγο.") from error
    except anthropic.APITimeoutError as error:
        raise HTTPException(504, "Το μοντέλο άργησε να απαντήσει. Δοκίμασε ξανά.") from error
    except anthropic.APIError as error:
        # Η αιτία (π.χ. κατεστραμμένο αρχείο, τέλος υπολοίπου) γράφεται στο τερματικό.
        logger.error("Σφάλμα από το API: %s", error)
        raise HTTPException(
            502, "Το API δεν επεξεργάστηκε το αρχείο. Δες το τερματικό για την αιτία."
        ) from error


@app.post("/bills")
def save(request: SaveRequest) -> SaveResponse:
    """Αποθηκεύει τη φόρμα. Αν κάτι δεν περνά τους ελέγχους, ζητά πρώτα επιβεβαίωση."""
    problems = find_problems(request.corrected)
    if problems and not request.ignore_problems:
        return SaveResponse(id=None, problems=problems)
    bill_id = save_bill(settings.database_path, request.model, request.extracted, request.corrected)
    return SaveResponse(id=bill_id, problems=problems)


@app.get("/bills")
def saved_bills() -> list[SavedBill]:
    return list_bills(settings.database_path)
