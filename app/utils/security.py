import random
import string
from datetime import datetime, timedelta
from typing import Union, Any
from jose import jwt
from passlib.context import CryptContext
from app.core.config import settings
import secrets # <--- Add this import at the top of your security.py if it's not there


# 1. Setup Password Hashing
# bcrypt is the industry standard for hashing passwords
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """
    Hashes a password using bcrypt. 
    Truncates to 72 characters to prevent Bcrypt's internal limit error.
    """
    return pwd_context.hash(password[:72])

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a plain text password against the stored hash.
    """
    return pwd_context.verify(plain_password[:72], hashed_password)

# 2. OTP Logic
def generate_otp() -> str:
    """Generates a random 6-digit string."""
    return "".join(random.choices(string.digits, k=6))

# 3. Token Logic (JWT)
def create_access_token(subject: Union[str, Any], expires_delta: timedelta = None) -> str:
    """
    Creates a signed JSON Web Token (JWT).
    The 'sub' (subject) claim typically contains the user ID.
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt

import jwt # You might need to run 'pip install pyjwt'
from datetime import datetime, timedelta

SECRET_KEY = "YOUR_SUPER_SECRET_KEY_KEEP_IT_SAFE" # In production, use .env
ALGORITHM = "HS256"

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=30) # Token lasts 30 mins
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def parse_user_agent(ua_string: str) -> str:
    if not ua_string:
        return "Unknown Device"
    
    ua_lower = ua_string.lower()
    
    # 1. Detect the Operating System
    if "windows" in ua_lower:
        os_info = "Windows"
    elif "macintosh" in ua_lower or "mac os" in ua_lower:
        os_info = "MacOS"
    elif "linux" in ua_lower:
        os_info = "Linux"
    elif "iphone" in ua_lower or "ipad" in ua_lower:
        os_info = "iOS"
    elif "android" in ua_lower:
        os_info = "Android"
    else:
        os_info = "Unknown OS"
        
    # 2. Detect the Browser
    if "chrome" in ua_lower and "safari" in ua_lower and "edg" not in ua_lower:
        browser_info = "Chrome"
    elif "safari" in ua_lower and "chrome" not in ua_lower:
        browser_info = "Safari"
    elif "firefox" in ua_lower:
        browser_info = "Firefox"
    elif "edg" in ua_lower:
        browser_info = "Edge"
    else:
        browser_info = "Browser"
        
    return f"{browser_info} on {os_info}"

def generate_refresh_token() -> str:
    # Generates a secure, random 64-character token
    return secrets.token_hex(32)