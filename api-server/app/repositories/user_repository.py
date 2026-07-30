"""User and auth-provider repository.

Extracted from `app/database.py` (mechanical refactor; no semantic changes).
"""

import logging
from typing import Optional
from datetime import datetime, timezone, timedelta

from app.database import get_db_session
from app.db_models import User, Usage, UserAuthProvider, Subscription

logger = logging.getLogger(__name__)


def get_user_by_email(email: str) -> Optional[dict]:
    """Get user by email address (excludes deleted users)."""
    with get_db_session() as session:
        user = (
            session.query(User)
            .filter(User.email == email, User.deleted_at.is_(None))  # Exclude deleted users
            .first()
        )
        if user:
            return {
                "id": user.id,
                "email": user.email,
                "hashed_password": user.hashed_password,
                "email_verified": user.email_verified,
                "email_verification_token": user.email_verification_token,
                "email_verification_token_expires": user.email_verification_token_expires.isoformat()
                if user.email_verification_token_expires
                else None,
            }
        return None


def add_user_auth_provider(
    user_id: str, provider: str, provider_user_id: Optional[str] = None
) -> None:
    """Add an authentication provider for a user.

    Args:
        user_id: User ID
        provider: Provider name (e.g., "password", "google", "github", "apple")
        provider_user_id: Provider's user ID (for OAuth providers)
    """
    with get_db_session() as session:
        # Check if provider already exists
        existing = (
            session.query(UserAuthProvider)
            .filter(UserAuthProvider.user_id == user_id, UserAuthProvider.provider == provider)
            .first()
        )

        if not existing:
            auth_provider = UserAuthProvider(
                user_id=user_id, provider=provider, provider_user_id=provider_user_id
            )
            session.add(auth_provider)
            session.commit()
            logger.info(f"Added auth provider {provider} for user {user_id}")


def get_user_auth_providers(user_id: str) -> list[str]:
    """Get list of authentication providers for a user.

    Args:
        user_id: User ID

    Returns:
        List of provider names (e.g., ["password", "google"])
    """
    with get_db_session() as session:
        providers = session.query(UserAuthProvider).filter(UserAuthProvider.user_id == user_id).all()
        return [p.provider for p in providers]


def has_auth_provider(user_id: str, provider: str) -> bool:
    """Check if user has a specific authentication provider.

    Args:
        user_id: User ID
        provider: Provider name (e.g., "password", "google")

    Returns:
        True if user has the provider, False otherwise
    """
    with get_db_session() as session:
        provider_count = (
            session.query(UserAuthProvider)
            .filter(UserAuthProvider.user_id == user_id, UserAuthProvider.provider == provider)
            .count()
        )
        return provider_count > 0


def get_user_by_id(user_id: str) -> Optional[dict]:
    """Get user by ID (excludes deleted users)."""
    with get_db_session() as session:
        user = (
            session.query(User)
            .filter(User.id == user_id, User.deleted_at.is_(None))  # Exclude deleted users
            .first()
        )
        if user:
            return {
                "id": user.id,
                "email": user.email,
                "hashed_password": user.hashed_password,
                "email_verified": user.email_verified,
                "email_verification_token": user.email_verification_token,
                "email_verification_token_expires": user.email_verification_token_expires.isoformat()
                if user.email_verification_token_expires
                else None,
            }
        return None


def create_user(
    user_id: str,
    email: str,
    hashed_password: Optional[str] = None,
    email_verified: bool = False,
    email_verification_token: Optional[str] = None,
    email_verification_token_expires: Optional[str] = None,
    terms_accepted_at: Optional[datetime] = None,
    privacy_accepted_at: Optional[datetime] = None,
    auth_provider: Optional[str] = None,
) -> None:
    """Create a new user in the database.

    Args:
        user_id: Unique user identifier
        email: User email address
        hashed_password: Hashed password (None for OAuth users)
        email_verified: Whether email is verified
        email_verification_token: Email verification token
        email_verification_token_expires: Token expiration timestamp (ISO format)
        terms_accepted_at: Timestamp when user accepted terms (datetime object)
        privacy_accepted_at: Timestamp when user accepted privacy policy (datetime object)
    """
    with get_db_session() as session:
        # Parse expiration timestamp if provided
        expires_dt = None
        if email_verification_token_expires:
            try:
                expires_dt = datetime.fromisoformat(email_verification_token_expires.replace("Z", "+00:00"))
                if expires_dt.tzinfo is None:
                    expires_dt = expires_dt.replace(tzinfo=timezone.utc)
            except (ValueError, AttributeError):
                logger.warning(
                    f"Invalid expiration timestamp format: {email_verification_token_expires}"
                )

        user = User(
            id=user_id,
            email=email,
            hashed_password=hashed_password,
            email_verified=email_verified,
            email_verification_token=email_verification_token,
            email_verification_token_expires=expires_dt,
            terms_accepted_at=terms_accepted_at,
            privacy_accepted_at=privacy_accepted_at,
        )
        session.add(user)

        # Create usage record for new user
        usage = Usage(user_id=user_id)
        session.add(usage)

        session.commit()

        # Add auth provider after commit to ensure user exists
        if auth_provider:
            # Use explicit auth_provider parameter if provided
            add_user_auth_provider(user_id, auth_provider)
        elif hashed_password:
            # If no explicit provider but has password, add password provider
            add_user_auth_provider(user_id, "password")


def update_user_email_verified(user_id: str, verified: bool) -> None:
    """Update user's email verification status."""
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if user:
            user.email_verified = verified
            session.commit()


def get_user_by_verification_token(token: str) -> Optional[dict]:
    """Get user by email verification token."""
    with get_db_session() as session:
        user = session.query(User).filter(User.email_verification_token == token).first()
        if user:
            return {
                "id": user.id,
                "email": user.email,
                "hashed_password": user.hashed_password,
                "email_verified": user.email_verified,
                "email_verification_token": user.email_verification_token,
                "email_verification_token_expires": user.email_verification_token_expires.isoformat()
                if user.email_verification_token_expires
                else None,
            }
        return None


def update_user_verification_token(
    user_id: str, token: Optional[str], expires_at: Optional[str]
) -> None:
    """Update user's email verification token."""
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if user:
            expires_dt = None
            if expires_at:
                try:
                    expires_dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
                    if expires_dt.tzinfo is None:
                        expires_dt = expires_dt.replace(tzinfo=timezone.utc)
                except (ValueError, AttributeError):
                    logger.warning(f"Invalid expiration timestamp format: {expires_at}")

            user.email_verification_token = token
            user.email_verification_token_expires = expires_dt
            session.commit()


def set_user_reauthenticated(user_id: str) -> None:
    """
    Set reauthenticated_at timestamp for a user (valid for 5 minutes).

    Args:
        user_id: User ID to mark as re-authenticated
    """
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if user:
            user.reauthenticated_at = datetime.now(timezone.utc)
            session.commit()
            logger.info(f"Set reauthenticated_at for user {user_id}")


def is_user_reauthenticated(user_id: str, max_age_minutes: int = 5) -> bool:
    """
    Check if user has been re-authenticated within the last N minutes.

    Args:
        user_id: User ID to check
        max_age_minutes: Maximum age of re-authentication in minutes (default: 5)

    Returns:
        True if user was re-authenticated within the time window, False otherwise
    """
    with get_db_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if not user or not user.reauthenticated_at:
            return False

        now = datetime.now(timezone.utc)
        age = now - user.reauthenticated_at
        is_valid = age <= timedelta(minutes=max_age_minutes)

        if not is_valid:
            # Clear expired re-authentication
            user.reauthenticated_at = None
            session.commit()

        return is_valid


def _get_user_model(session, user_id: str):
    """Internal: return User ORM model for user_id (may be None)."""
    return session.query(User).filter(User.id == user_id).first()


def _get_active_subscriptions_for_account_deletion(session, user_id: str):
    """Internal: return active/past_due/trialing subscriptions for a user."""
    return (
        session.query(Subscription)
        .filter(
            Subscription.user_id == user_id,
            Subscription.status.in_(["active", "past_due", "trialing"]),
        )
        .all()
    )


def _anonymize_and_soft_delete_user(session, user, user_id: str, now: datetime) -> None:
    """Internal: anonymize user fields and set deleted_at (DB-only)."""
    # Generate anonymous email: deleted-{user_id}@deleted.local
    user.email = f"deleted-{user_id}@deleted.local"
    user.hashed_password = None  # Remove password
    user.email_verification_token = None
    user.email_verification_token_expires = None
    user.plan = None  # Revoke access
    user.deleted_at = now


def delete_user_account(user_id: str) -> None:
    """
    Soft-delete a user account by setting deleted_at timestamp.

    NOTE:
    - Business orchestration (Stripe cancellation + workflow server calls) has been
      extracted to `app.services.account_deletion_service`.
    - This repository function now performs DB updates only.

    Args:
        user_id: User ID to delete
    """
    with get_db_session() as session:
        user = _get_user_model(session, user_id)
        if not user:
            raise ValueError(f"User {user_id} not found")

        # Check if already deleted
        if user.deleted_at:
            logger.warning(f"User {user_id} is already deleted")
            return

        original_email = user.email
        now = datetime.now(timezone.utc)

        _anonymize_and_soft_delete_user(session, user, user_id, now)

        session.commit()
        logger.info(f"Soft-deleted user account {user_id} (original email: {original_email})")

