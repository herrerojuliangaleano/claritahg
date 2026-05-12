from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import GoogleSheetMapping
from ..schemas import GoogleMappingIn
from ..security import require_admin
from ..utils import audit
from ..google_sync import (
    save_client_secret, credentials_ready, token_ready, build_auth_url, fetch_token_from_code,
    extract_spreadsheet_id, ensure_sheet_structure, sync_module, SHEET_SCHEMAS, get_sheets_service
)

router = APIRouter(prefix="/google", tags=["google"])

@router.get("/status")
def status(db: Session = Depends(get_db), user=Depends(require_admin)):
    return {
        "credentials_ready": credentials_ready(),
        "token_ready": token_ready(),
        "mappings": db.query(GoogleSheetMapping).all(),
        "schemas": {k: list(v.keys()) for k, v in SHEET_SCHEMAS.items()},
    }

@router.post("/oauth/upload-credentials")
async def upload_credentials(file: UploadFile = File(...), db: Session = Depends(get_db), user=Depends(require_admin)):
    content = await file.read()
    if b"client_id" not in content:
        raise HTTPException(400, detail="El archivo no parece credentials.json válido")
    save_client_secret(content)
    audit(db, user, "SUBIR_CREDENCIALES_GOOGLE", "GOOGLE", None, file.filename)
    db.commit()
    return {"ok": True}

@router.get("/oauth/auth-url")
def auth_url(db: Session = Depends(get_db), user=Depends(require_admin)):
    url = build_auth_url()
    audit(db, user, "GENERAR_AUTH_URL", "GOOGLE")
    db.commit()
    return {"auth_url": url}

@router.get("/oauth/callback")
def oauth_callback(code: str | None = None, error: str | None = None):
    if error:
        return HTMLResponse(f"<h1>Error OAuth</h1><p>{error}</p>", status_code=400)
    if not code:
        return HTMLResponse("<h1>Falta code</h1>", status_code=400)
    fetch_token_from_code(code)
    return HTMLResponse("<h1>Google conectado</h1><p>Ya podés volver a la app y probar conexión.</p>")

@router.post("/mappings")
def save_mapping(payload: GoogleMappingIn, db: Session = Depends(get_db), user=Depends(require_admin)):
    module = payload.module.upper()
    if module not in SHEET_SCHEMAS:
        raise HTTPException(400, detail="Módulo inválido")
    sid = extract_spreadsheet_id(payload.spreadsheet_url)
    mapping = db.query(GoogleSheetMapping).filter_by(module=module).first()
    if not mapping:
        mapping = GoogleSheetMapping(module=module)
        db.add(mapping)
    mapping.spreadsheet_url = payload.spreadsheet_url
    mapping.spreadsheet_id = sid
    mapping.active = payload.active
    mapping.last_error = None
    audit(db, user, "GUARDAR_SHEET_MAPPING", "GOOGLE", module, sid)
    db.commit(); db.refresh(mapping)
    return mapping

@router.post("/validate/{module}")
def validate_module(module: str, db: Session = Depends(get_db), user=Depends(require_admin)):
    module = module.upper()
    mapping = db.query(GoogleSheetMapping).filter_by(module=module).first()
    if not mapping or not mapping.spreadsheet_id:
        raise HTTPException(400, detail="Primero pegá el link del Google Sheet")
    result = ensure_sheet_structure(mapping.spreadsheet_id, module)
    audit(db, user, "VALIDAR_ESTRUCTURA_SHEETS", "GOOGLE", module)
    db.commit()
    return result

@router.post("/sync/{module}")
def sync_one(module: str, db: Session = Depends(get_db), user=Depends(require_admin)):
    result = sync_module(db, module.upper())
    audit(db, user, "SYNC_GOOGLE", "GOOGLE", module.upper())
    db.commit()
    return result

@router.post("/sync-all")
def sync_all(db: Session = Depends(get_db), user=Depends(require_admin)):
    results = {}
    for module in SHEET_SCHEMAS.keys():
        mapping = db.query(GoogleSheetMapping).filter_by(module=module).first()
        if mapping and mapping.spreadsheet_id:
            try:
                results[module] = sync_module(db, module)
            except Exception as e:
                mapping.last_error = str(e)
                results[module] = {"error": str(e)}
    audit(db, user, "SYNC_GOOGLE_TODO", "GOOGLE")
    db.commit()
    return results
