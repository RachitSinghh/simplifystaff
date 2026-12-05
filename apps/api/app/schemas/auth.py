from pydantic import BaseModel

from app.models.enums import EmployeeRole


class OtpRequestIn(BaseModel):
    phone: str


class OtpRequestOut(BaseModel):
    message: str
    code: str | None = None


class OtpVerifyIn(BaseModel):
    phone: str
    code: str


class OtpVerifyOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    name: str
    role: EmployeeRole


class RefreshIn(BaseModel):
    refresh_token: str


class RefreshOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LogoutIn(BaseModel):
    refresh_token: str
