
import jwt

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.user import User, UserRole
from app.core.config import settings


# Read Bearer token from Authorization header
bearer_scheme = HTTPBearer()


# Verify JWT and identify the logged-in user
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    token = credentials.credentials

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    try:
        print("STEP 1: Token received")

        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )

        print("STEP 2: JWT decoded successfully")

        user_id = payload.get("sub")
        print("STEP 3: User ID:", user_id)

        if user_id is None:
            raise credentials_exception

        user_id = int(user_id)

    except jwt.ExpiredSignatureError:
        print("ERROR: Token has expired")
        raise credentials_exception

    except jwt.InvalidTokenError as e:
        print("ERROR: Invalid JWT:", type(e).__name__)
        raise credentials_exception

    except (ValueError, TypeError) as e:
        print("ERROR: Invalid user ID:", type(e).__name__)
        raise credentials_exception

    # Find user in database
    user = db.get(User, user_id)

    print("STEP 4: User found:", user is not None)

    if user is None or not user.is_active:
        print("ERROR: User missing or inactive")
        raise credentials_exception

    print("STEP 5: Authentication successful")

    return user


# Role-based authorization
def require_role(required_role: UserRole):

    def role_checker(
        current_user: User = Depends(get_current_user)
    ):

        if current_user.role != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You don't have permission to access this resource"
            )

        return current_user

    return role_checker
