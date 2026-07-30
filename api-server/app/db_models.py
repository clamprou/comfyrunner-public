"""SQLAlchemy models for database tables."""
from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, ForeignKey, Index,
    UniqueConstraint, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
import uuid

Base = declarative_base()


class User(Base):
    """User model."""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=True)  # None for OAuth-only users, but can exist alongside OAuth
    email_verified = Column(Boolean, default=False, nullable=False)
    email_verification_token = Column(String, nullable=True, index=True)
    email_verification_token_expires = Column(DateTime(timezone=True), nullable=True)
    terms_accepted_at = Column(DateTime(timezone=True), nullable=True)
    privacy_accepted_at = Column(DateTime(timezone=True), nullable=True)
    plan = Column(String, nullable=True, index=True)  # "trial", "basic", "plus", "pro" - resolved plan for access checks
    deleted_at = Column(DateTime(timezone=True), nullable=True, index=True)  # Soft delete timestamp
    reauthenticated_at = Column(DateTime(timezone=True), nullable=True)  # OAuth re-authentication timestamp (valid for 5 minutes)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    usage = relationship("Usage", back_populates="user", uselist=False, cascade="all, delete-orphan")
    subscription = relationship("Subscription", back_populates="user", uselist=True, cascade="all, delete-orphan")  # Changed to uselist=True to support multiple subscriptions per user (historical records)
    auth_providers = relationship("UserAuthProvider", back_populates="user", uselist=True, cascade="all, delete-orphan")


class UserAuthProvider(Base):
    """User authentication provider model - tracks linked auth methods per user."""
    __tablename__ = "user_auth_providers"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String, nullable=False, index=True)  # "password", "google", "github", "apple", etc.
    provider_user_id = Column(String, nullable=True)  # OAuth provider's user ID (e.g., Google sub)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Unique constraint: one provider entry per user per provider type
    __table_args__ = (
        UniqueConstraint('user_id', 'provider', name='uq_user_provider'),
        Index('ix_user_auth_providers_user_provider', 'user_id', 'provider'),
    )
    
    # Relationships
    user = relationship("User", back_populates="auth_providers")


class Usage(Base):
    """Usage tracking model."""
    __tablename__ = "usage"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    trial_workflows_used = Column(Integer, default=0, nullable=False)
    monthly_workflows_used = Column(Integer, default=0, nullable=False)
    last_reset_date = Column(DateTime(timezone=True), nullable=True)
    billing_period = Column(DateTime(timezone=True), nullable=True)  # End of current billing period
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="usage")


class Subscription(Base):
    """Subscription model."""
    __tablename__ = "subscriptions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    stripe_subscription_id = Column(String, unique=True, nullable=True, index=True)
    stripe_customer_id = Column(String, nullable=True, index=True)
    stripe_price_id = Column(String, nullable=True)
    plan = Column(String, nullable=False)  # "basic", "plus", "pro"
    status = Column(String, nullable=False, index=True)  # "active", "past_due", "canceled", "cancelled", "trialing", "unpaid"
    current_period_start = Column(DateTime(timezone=True), nullable=True)
    current_period_end = Column(DateTime(timezone=True), nullable=True)
    cancel_at = Column(DateTime(timezone=True), nullable=True)  # When subscription will be canceled (if canceling at period end)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="subscription")


class StripeEvent(Base):
    """Stripe webhook event log."""
    __tablename__ = "stripe_events"
    
    stripe_event_id = Column("event_id", String, primary_key=True, nullable=False)
    processed_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class DeletedAccountCooldown(Base):
    """Cooldown after account deletion: hashed identity cannot re-register until cooldown_ends_at."""
    __tablename__ = "deleted_account_cooldown"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    identity_hash = Column(String, unique=True, nullable=False, index=True)
    cooldown_ends_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class Feedback(Base):
    """User feedback from the desktop app."""
    __tablename__ = "feedback"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String, nullable=False, index=True)
    message = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class UserLlmConfig(Base):
    """User-provided LLM configuration for BYOK (Bring Your Own Key) prompt generation.

    provider values:
      - "openai"   : user supplies their own OpenAI API key
      - "custom"   : user supplies an OpenAI-compatible endpoint + key
    """
    __tablename__ = "user_llm_configs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    provider = Column(String, nullable=False)  # "openai" | "custom"
    api_key = Column(String, nullable=False)
    base_url = Column(String, nullable=True)  # only for "custom" provider
    model = Column(String, nullable=True)  # user-chosen model, e.g. "gpt-4o"
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User", backref="llm_config", uselist=False)


class UserYouTubeCredential(Base):
    """Stored YouTube OAuth credentials for automatic uploads."""
    __tablename__ = "user_youtube_credentials"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    provider = Column(String, nullable=False, default="youtube")
    channel_id = Column(String, nullable=True)
    channel_title = Column(String, nullable=True)
    access_token = Column(String, nullable=False)
    refresh_token = Column(String, nullable=True)
    token_type = Column(String, nullable=True)
    scope = Column(String, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User", backref="youtube_credential", uselist=False)
