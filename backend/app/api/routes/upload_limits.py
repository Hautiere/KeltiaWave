from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.auth import require_admin
from app.core import get_config
from app.upload_limits import save_limit

router = APIRouter(prefix="/api/upload-limits", tags=["upload-limits"])


class UploadLimitUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    max_file_size_mb: int = Field(strict=True, ge=1)


@router.get("")
def read_limits():
    config = get_config()
    return {"max_file_size_mb": config["max_file_size_mb"],
            "max_allowed_file_size_mb": config["max_allowed_file_size_mb"]}


@router.put("", dependencies=[Depends(require_admin)])
def update_limits(body: UploadLimitUpdate):
    ceiling = get_config()["max_allowed_file_size_mb"]
    if body.max_file_size_mb > ceiling:
        raise HTTPException(422, detail=f"Maximum autorisé : {ceiling} Mio")
    save_limit(body.max_file_size_mb)
    return read_limits()
