import os
import uuid
import tempfile

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from pdf_redactor import redact_pdf

app = FastAPI(title="RE-DACT API", version="1.0.0")

# ── CORS ─────────────────────────────────────────────────────────────────────
# Allow all origins so the frontend (served from file:// or any localhost port)
# can talk to this backend without browser CORS blocks.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-Redaction-Names",
        "X-Redaction-Financials",
        "X-Redaction-Locations",
        "X-Redaction-Total",
        "X-File-ID",
    ],
)

# ── Temp directory for safe concurrent processing ─────────────────────────────
TEMP_DIR = tempfile.gettempdir()


@app.get("/")
def root():
    return {"message": "RE-DACT API is running", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/redact-pdf")
async def redact_pdf_api(file: UploadFile = File(...)):
    # Validate file type
    if not file.filename.lower().endswith(".pdf"):
        return JSONResponse(
            status_code=400,
            content={"error": "Please upload a PDF file only."}
        )

    # Use unique temp filenames to avoid collisions under concurrent use
    unique_id = uuid.uuid4().hex
    input_path = os.path.join(TEMP_DIR, f"redact_input_{unique_id}.pdf")
    output_path = os.path.join(TEMP_DIR, f"redact_output_{unique_id}.pdf")

    try:
        # Save uploaded file
        with open(input_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)

        # Run redaction, get entity counts
        counts = redact_pdf(input_path, output_path)

        # Return the redacted PDF with entity counts in custom headers
        return FileResponse(
            output_path,
            media_type="application/pdf",
            filename="redacted_output.pdf",
            headers={
                "X-Redaction-Names":      str(counts["names"]),
                "X-Redaction-Financials": str(counts["financials"]),
                "X-Redaction-Locations":  str(counts["locations"]),
                "X-Redaction-Total":      str(counts["total"]),
                "X-File-ID":              unique_id,
            },
        )

    except Exception as e:
        # Clean up on error
        for path in [input_path, output_path]:
            if os.path.exists(path):
                os.remove(path)
        return JSONResponse(
            status_code=500,
            content={"error": f"Redaction failed: {str(e)}"}
        )

@app.get("/download/{file_id}")
def download_redacted_pdf(file_id: str, filename: str = "redacted_output.pdf"):
    output_path = os.path.join(TEMP_DIR, f"redact_output_{file_id}.pdf")
    if not os.path.exists(output_path):
        return JSONResponse(status_code=404, content={"error": "File not found or expired."})
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=filename,
    )