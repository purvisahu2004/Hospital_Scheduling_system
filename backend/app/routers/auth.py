
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.database.connection import get_db
from app.models.user import User, UserRole
from app.schemas.auth import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token
)
from app.dependencies.auth import (
    get_current_user,
    require_role
)
from app.core.crypto import blind_index

router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# 1. Register user
@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED
)
def register_user(
    user_data: UserRegister,
    db: Session = Depends(get_db)
):

    email = str(user_data.email).strip().lower()
    email_hash = blind_index(email)

    existing_user = db.scalar(
        select(User).where(User.email_hash == email_hash)
    )

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    new_user = User(
        name=user_data.name.strip(),
        email=email,
        email_hash=email_hash,
        hashed_password=hash_password(user_data.password),
        role=user_data.role
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    return new_user

# 2. Login user
@router.post(
    "/login",
    response_model=TokenResponse
)
def login_user(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):

    email = str(login_data.email).strip().lower()

    user = db.scalar(
        select(User).where(User.email_hash == blind_index(email))
    )

    if not user or not verify_password(
        login_data.password,
        user.hashed_password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Your account is inactive"
        )

    access_token = create_access_token(
        user_id=user.id,
        role=user.role.value
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# 3. Get logged-in user
@router.get(
    "/me",
    response_model=UserResponse
)
def get_my_profile(
    current_user: User = Depends(get_current_user)
):

    return current_user


# 4. Doctor-only endpoint
@router.get("/doctor-only")
def doctor_dashboard(
    current_user: User = Depends(
        require_role(UserRole.DOCTOR)
    )
):

    return {
        "message": "Welcome to Doctor Dashboard",
        "user": current_user.name,
        "role": current_user.role.value
    }


# 5. Patient-only endpoint
@router.get("/patient-only")
def patient_dashboard(
    current_user: User = Depends(
        require_role(UserRole.PATIENT)
    )
):

    return {
        "message": "Welcome to Patient Dashboard",
        "user": current_user.name,
        "role": current_user.role.value
    }
