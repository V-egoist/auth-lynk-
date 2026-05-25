
import re
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional

class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    country_code: str = Field(..., min_length=1, max_length=10)
    phone_number: str = Field(..., min_length=7, max_length=20)
    password: str = Field(..., min_length=8)
    confirm_password: str

    @validator('password')
    def password_complexity_and_name_check(cls, v, values):
        # 1. Check for at least one number
        if not any(char.isdigit() for char in v):
            raise ValueError('Password must contain at least one number')
        
        # 2. Check for at least one uppercase letter
        if not any(char.isupper() for char in v):
            raise ValueError('Password must contain at least one uppercase letter')
        
        # 3. Check for at least one special character
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>]", v):
            raise ValueError('Password must contain at least one special character')
        
        # 4. "Not like username/full name" Rule
        # We check if parts of the full_name exist inside the password
        if 'full_name' in values:
            name_parts = values['full_name'].lower().split()
            password_lower = v.lower()
            for part in name_parts:
                # We only check parts longer than 2 characters to avoid false positives (like 'Al')
                if len(part) > 2 and part in password_lower:
                    raise ValueError('Password is too similar to your name')
        
        return v

    @validator('confirm_password')
    def passwords_match(cls, v, values):
        if 'password' in values and v != values['password']:
            raise ValueError('Passwords do not match')
        return v

class OTPVerify(BaseModel):
    email: EmailStr
    otp_code: str = Field(..., min_length=6, max_length=6)

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

# Add this to your imports at the top if not there
# from pydantic import BaseModel, EmailStr

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenRefreshRequest(BaseModel):
    refresh_token: str