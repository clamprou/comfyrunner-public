"""YouTube credential repository helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from app.database import get_db_session
from app.db_models import UserYouTubeCredential


def upsert_user_youtube_credential(
    user_id: str,
    *,
    access_token: str,
    refresh_token: Optional[str],
    token_type: Optional[str],
    scope: Optional[str],
    expires_at: Optional[datetime],
    channel_id: Optional[str],
    channel_title: Optional[str],
) -> None:
    with get_db_session() as session:
        existing = (
            session.query(UserYouTubeCredential)
            .filter(UserYouTubeCredential.user_id == user_id)
            .first()
        )
        if existing:
            existing.access_token = access_token
            if refresh_token:
                existing.refresh_token = refresh_token
            existing.token_type = token_type
            existing.scope = scope
            existing.expires_at = expires_at
            existing.channel_id = channel_id
            existing.channel_title = channel_title
        else:
            session.add(
                UserYouTubeCredential(
                    user_id=user_id,
                    provider="youtube",
                    access_token=access_token,
                    refresh_token=refresh_token,
                    token_type=token_type,
                    scope=scope,
                    expires_at=expires_at,
                    channel_id=channel_id,
                    channel_title=channel_title,
                )
            )


def get_user_youtube_credential(user_id: str) -> Optional[dict]:
    with get_db_session() as session:
        row = (
            session.query(UserYouTubeCredential)
            .filter(UserYouTubeCredential.user_id == user_id)
            .first()
        )
        if not row:
            return None
        return {
            "id": row.id,
            "user_id": row.user_id,
            "provider": row.provider,
            "channel_id": row.channel_id,
            "channel_title": row.channel_title,
            "access_token": row.access_token,
            "refresh_token": row.refresh_token,
            "token_type": row.token_type,
            "scope": row.scope,
            "expires_at": row.expires_at,
            "created_at": row.created_at,
            "updated_at": row.updated_at,
        }


def delete_user_youtube_credential(user_id: str) -> None:
    with get_db_session() as session:
        row = (
            session.query(UserYouTubeCredential)
            .filter(UserYouTubeCredential.user_id == user_id)
            .first()
        )
        if row:
            session.delete(row)


def update_access_token(
    user_id: str,
    *,
    access_token: str,
    expires_at: Optional[datetime],
    refresh_token: Optional[str] = None,
    scope: Optional[str] = None,
    token_type: Optional[str] = None,
) -> None:
    with get_db_session() as session:
        row = (
            session.query(UserYouTubeCredential)
            .filter(UserYouTubeCredential.user_id == user_id)
            .first()
        )
        if not row:
            return
        row.access_token = access_token
        row.expires_at = expires_at
        if refresh_token:
            row.refresh_token = refresh_token
        if scope:
            row.scope = scope
        if token_type:
            row.token_type = token_type


def is_token_expired(expires_at: Optional[datetime], skew_seconds: int = 60) -> bool:
    if not expires_at:
        return False
    now = datetime.now(timezone.utc)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    return now.timestamp() >= (expires_at.timestamp() - skew_seconds)
