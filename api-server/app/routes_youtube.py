"""YouTube integration routes."""

from __future__ import annotations

import os
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile, status, Body

from app.auth import get_current_user
from app import oauth_service
from app.internal_auth import is_internal_request_authorized

router = APIRouter(prefix="/api/youtube", tags=["youtube"])


@router.get("/status")
async def youtube_status(current_user: dict = Depends(get_current_user)):
    return await oauth_service.youtube_status(current_user=current_user)


@router.post("/disconnect")
async def youtube_disconnect(current_user: dict = Depends(get_current_user)):
    return await oauth_service.youtube_disconnect(current_user=current_user)


@router.post("/upload")
async def youtube_upload(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    privacy_status: str = Form("private"),
    current_user: dict = Depends(get_current_user),
):
    temp_path = None
    try:
        os.makedirs("tmp", exist_ok=True)
        temp_path = os.path.join("tmp", f"upload_{current_user['id']}_{file.filename}")
        with open(temp_path, "wb") as f:
            f.write(await file.read())
        return await oauth_service.youtube_upload_video(
            user_id=current_user["id"],
            video_path=temp_path,
            title=title,
            description=description,
            privacy_status=privacy_status,
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


@router.post("/upload-internal")
async def youtube_upload_internal(
    request: Request,
    user_id: str = Body(...),
    video_path: str = Body(...),
    title: str = Body(...),
    description: Optional[str] = Body(None),
    privacy_status: str = Body("private"),
):
    if not is_internal_request_authorized(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized internal request",
        )
    if not os.path.exists(video_path):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Video file does not exist")
    return await oauth_service.youtube_upload_video(
        user_id=user_id,
        video_path=video_path,
        title=title,
        description=description,
        privacy_status=privacy_status,
    )


@router.post("/upload-workflow-internal")
async def youtube_upload_workflow_internal(
    request: Request,
    file: UploadFile = File(...),
    user_id: str = Form(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    privacy_status: str = Form("private"),
):
    if not is_internal_request_authorized(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Unauthorized internal request",
        )
    temp_path = None
    try:
        os.makedirs("tmp", exist_ok=True)
        safe_name = os.path.basename(file.filename or "workflow_upload.mp4")
        temp_path = os.path.join("tmp", f"workflow_upload_{user_id}_{safe_name}")
        with open(temp_path, "wb") as f:
            f.write(await file.read())
        return await oauth_service.youtube_upload_video(
            user_id=user_id,
            video_path=temp_path,
            title=title,
            description=description,
            privacy_status=privacy_status,
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
