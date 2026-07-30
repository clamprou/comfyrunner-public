"""Pydantic models for request/response validation."""
from typing import List, Optional, Literal
from pydantic import BaseModel, EmailStr, field_validator
import re


# Auth Models
class UserRegister(BaseModel):
    """User registration request model."""
    email: EmailStr
    password: str
    terms_accepted: bool = False
    privacy_accepted: bool = False
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v: str) -> str:
        """Validate password meets security requirements."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{};\':"\\|,.<>\/?]', v):
            raise ValueError('Password must contain at least one special character')
        
        return v


class UserLogin(BaseModel):
    """User login request model."""
    email: EmailStr
    password: str


class Token(BaseModel):
    """JWT token response model."""
    access_token: str
    token_type: str = "bearer"


class User(BaseModel):
    """User response model."""
    id: str
    email: str
    email_verified: bool = False


class EmailConfirmationRequest(BaseModel):
    """Email confirmation request model."""
    token: str


class ResendConfirmationRequest(BaseModel):
    """Resend confirmation email request model."""
    email: EmailStr


class MessageResponse(BaseModel):
    """Generic message response model."""
    message: str


class AccountDeletionRequirements(BaseModel):
    """Account deletion requirements response."""
    requires_password: bool
    requires_oauth_reauth: bool
    allowed_methods: list[str]  # ["password", "google", etc.]
    reauth_valid: bool  # Whether existing reauth is still valid
    reauth_expires_at: Optional[str] = None  # ISO timestamp when reauth expires


class AccountDeletionRequest(BaseModel):
    """Account deletion request model (requires re-authentication)."""
    password: Optional[str] = None  # Required for password-based users
    reauth_state: Optional[str] = None  # OAuth re-authentication state token (deprecated, use reauth validation)


# AI Chat Models
class ChatMessage(BaseModel):
    """Chat message model."""
    role: Literal["user", "system", "assistant"]
    content: str


class ChatRequest(BaseModel):
    """Chat request model."""
    messages: List[ChatMessage]
    model: str = "gpt-4-turbo-preview"
    temperature: float = 0.7
    stream: bool = False


class ChatResponse(BaseModel):
    """Non-streaming chat response model."""
    content: str
    model: str
    usage: Optional[dict] = None


# Prompt Generation Models
class PromptGenerationRequest(BaseModel):
    """Prompt generation request model."""
    concept: str
    number_of_clips: int
    previous_prompts: Optional[List[str]] = None
    previous_summaries: Optional[List[str]] = None


class PromptGenerationResponse(BaseModel):
    """Prompt generation response model."""
    prompts: List[str]


# Embedding and Summary Models
class EmbeddingRequest(BaseModel):
    """Embedding generation request model."""
    text: str


class EmbeddingResponse(BaseModel):
    """Embedding generation response model."""
    embedding: List[float]


class SummarizePromptsRequest(BaseModel):
    """Prompt summarization request model."""
    prompts: List[str]
    concept: str


class SummarizePromptsResponse(BaseModel):
    """Prompt summarization response model."""
    summary: str


# Feedback (desktop app)
class FeedbackRequest(BaseModel):
    """Feedback submission from desktop app."""
    message: str
    email: Optional[EmailStr] = None  # Required when not authenticated



