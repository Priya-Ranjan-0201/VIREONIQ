from pydantic import BaseModel, ConfigDict, EmailStr, UUID4, Field
from typing import Optional

class TokenResponse(BaseModel):
    access_token: str = ""
    token_type: str = "bearer"
    expires_in: int = 1800
    mfa_required: Optional[bool] = False
    mfa_token: Optional[str] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str
    role_name: str = "User"
    invite_code: Optional[str] = None

class UserResponse(BaseModel):
    id: UUID4
    email: EmailStr
    role_id: UUID4
    is_email_verified: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

class VerifyEmailRequest(BaseModel):
    token: str = Field(..., description="RS256 email verification token")

class ResendVerificationRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered user email to resend verification link")

class ForgotPasswordRequest(BaseModel):
    email: EmailStr = Field(..., description="Registered account email")

class ResetPasswordRequest(BaseModel):
    token: str = Field(..., description="Single-use password reset token")
    new_password: str = Field(..., min_length=8, description="New account password (min 8 characters)")

class MessageResponse(BaseModel):
    message: str
    status: str = "success"
    token_preview: Optional[str] = None


class MFASetupResponse(BaseModel):
    secret: str
    otpauth_url: str


class MFAEnableRequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=6, description="6-digit TOTP code from authenticator app")


class MFAEnableResponse(BaseModel):
    status: str = "success"
    message: str
    backup_codes: list[str]


class MFAVerifyRequest(BaseModel):
    mfa_token: str = Field(..., description="Ephemeral MFA challenge token")
    code: str = Field(..., description="6-digit TOTP code or backup code")


class MFADisableRequest(BaseModel):
    password: str = Field(..., description="Current password to confirm disabling MFA")
    code: str = Field(..., description="6-digit TOTP code or backup code")


class SessionInfoResponse(BaseModel):
    id: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: Optional[str] = None
    last_active_at: Optional[str] = None


class LoginHistoryResponse(BaseModel):
    id: str
    action: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: Optional[str] = None
