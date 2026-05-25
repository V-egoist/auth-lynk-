from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.db.session import get_db
from app.models.user import User, EmailVerification
from app.models.session import UserSession
from app.schemas.user import UserRegister, OTPVerify, UserLogin 
from app.schemas.user import TokenRefreshRequest
from app.utils.notifier import send_otp_email
from app.utils.security import (
    hash_password, 
    generate_otp, 
    verify_password, 
    create_access_token,
    parse_user_agent,
    generate_refresh_token
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register")
def register_user(user_data: UserRegister, db: Session = Depends(get_db)):
    # 1. Check if user already exists
    existing_user = db.query(User).filter(
        (User.email == user_data.email) | (User.phone_number == user_data.phone_number)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email or phone number already registered"
        )

    # 2. Create New User
    new_user = User(
        full_name=user_data.full_name,
        email=user_data.email,
        country_code=user_data.country_code,
        phone_number=user_data.phone_number,
        password_hash=hash_password(user_data.password)
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 3. Generate and Store OTP
    otp_code = generate_otp()
    otp_expires = datetime.utcnow() + timedelta(minutes=10)
    
    new_verification = EmailVerification(
        user_id=new_user.id,
        otp_hash=hash_password(otp_code), 
        expires_at=otp_expires
    )
    db.add(new_verification)
    db.commit()

    # 4. SEND REAL EMAIL
    send_otp_email(new_user.email, otp_code)
    
    return {"message": "Verification code sent to email"}


@router.post("/verify-otp")
def verify_otp(data: OTPVerify, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    verification = db.query(EmailVerification).filter(
        EmailVerification.user_id == user.id,
        EmailVerification.used == False
    ).order_by(EmailVerification.created_at.desc()).first()

    if not verification:
        raise HTTPException(status_code=400, detail="No active verification code found")

    if datetime.utcnow() > verification.expires_at:
        raise HTTPException(status_code=400, detail="OTP has expired")

    if not verify_password(data.otp_code, verification.otp_hash):
        verification.attempt_count += 1
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid verification code")

    verification.used = True
    user.status = "ACTIVE"
    db.commit()

    return {"message": "Account verified successfully. You can now login."}


@router.post("/resend-otp")
def resend_otp(data: OTPVerify, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.status == "ACTIVE":
        return {"message": "Account is already verified. Please login."}

    otp_code = generate_otp()
    otp_expires = datetime.utcnow() + timedelta(minutes=10)

    new_verification = EmailVerification(
        user_id=user.id,
        otp_hash=hash_password(otp_code),
        expires_at=otp_expires
    )
    db.add(new_verification)
    db.commit()

    # 5. SEND REAL EMAIL
    send_otp_email(user.email, otp_code)

    return {"message": "New verification code sent to email"}


@router.post("/login")
def login(user_data: UserLogin, request: Request, db: Session = Depends(get_db)): 
    # 1. Find User
    user = db.query(User).filter(User.email == user_data.email).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid Credentials")
    
    # 2. Check if Active
    if user.status != "ACTIVE":
        raise HTTPException(status_code=400, detail="Please verify your email first")
    
    # 3. Verify Password
    if not verify_password(user_data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Invalid Credentials")
    
    # 4. Create Access Token (Short-lived JWT)
    access_token = create_access_token(data={"sub": user.email})
    
    # 5. Handle Device Session & Long-lived Refresh Token
    raw_refresh_token = generate_refresh_token()
    hashed_refresh_token = hash_password(raw_refresh_token)
    
    # Extract client metadata securely
    raw_ua = request.headers.get("user-agent", "")
    client_ip = request.client.host if request.client else "Unknown IP"
    clean_device_info = parse_user_agent(raw_ua)
    
    # Set expiration date for 7 days
    session_expiry = datetime.utcnow() + timedelta(days=7)
    
    # 6. Store Session row in MySQL
    new_session = UserSession(
        user_id=user.id,
        refresh_token_hash=hashed_refresh_token,
        device_info=clean_device_info,
        ip_address=client_ip,
        user_agent=raw_ua,
        expires_at=session_expiry
    )
    db.add(new_session)
    db.commit()
    
    # 7. Hand back tokens to the frontend
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "refresh_token": raw_refresh_token,
        "user": {
            "full_name": user.full_name,
            "email": user.email
        }
    }

@router.post("/refresh")
def refresh_session(data: TokenRefreshRequest, db: Session = Depends(get_db)):
    # 1. Hash the incoming raw token to find it in the database
    incoming_hash = hash_password(data.refresh_token)
    
    # 2. Query the sessions table
    session = db.query(UserSession).filter(
        UserSession.refresh_token_hash == incoming_hash
    ).first()
    
    # Checkpoint A: Does it even exist?
    if not session:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
        
    # Checkpoint B: Has it been revoked?
    if session.is_revoked:
        raise HTTPException(status_code=401, detail="Session has been revoked")
        
    # Checkpoint C: Has it expired naturally?
    if datetime.utcnow() > session.expires_at:
        raise HTTPException(status_code=401, detail="Refresh token has expired")
        
    # 3. Find the user linked to this session to generate the new access token
    user = db.query(User).filter(User.id == session.user_id).first()
    if not user or user.status != "ACTIVE":
        raise HTTPException(status_code=401, detail="User account is inactive or not found")
        
    # 4. ROTATION: Generate fresh tokens
    new_access_token = create_access_token(data={"sub": user.email})
    new_raw_refresh_token = generate_refresh_token()
    new_hashed_refresh_token = hash_password(new_raw_refresh_token)
    
    # 5. Update the existing session row with the rotated values
    session.refresh_token_hash = new_hashed_refresh_token
    session.expires_at = datetime.utcnow() + timedelta(days=7) # Extend session lifetime by another 7 days
    db.commit()
    
    # 6. Return the fresh token pairs back to the frontend
    return {
        "access_token": new_access_token,
        "token_type": "bearer",
        "refresh_token": new_raw_refresh_token
    }

@router.post("/logout")
def logout_session(data: TokenRefreshRequest, db: Session = Depends(get_db)):
    # 1. Hash the incoming token to find the database match
    incoming_hash = hash_password(data.refresh_token)
    
    # 2. Query the session
    session = db.query(UserSession).filter(
        UserSession.refresh_token_hash == incoming_hash
    ).first()
    
    # 3. If the session doesn't exist, it's already invalid or gone
    if not session:
        raise HTTPException(status_code=400, detail="Invalid session or token")
        
    # 4. Turn off the session lights
    session.is_revoked = True
    db.commit()
    
    return {"message": "Logged out successfully, session terminated."}