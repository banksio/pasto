import logging
import random
from typing import Any

from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.auth import get_current_user
from app.db import get_session
from app.models.user_profile import UserProfile, UserProfileResponse

logger = logging.getLogger("pasto")

router = APIRouter(prefix="/users", tags=["users"])

# Curated palette of modern, premium background colors for user monograms
AVATAR_COLORS = [
    "#147A73",  # Deep Teal
    "#C26442",  # Terracotta / Clay
    "#A75D1E",  # Amber / Ochre
    "#2F5496",  # Slate Blue
    "#5C3C8F",  # Muted Purple
    "#2D6F50",  # Forest Green
    "#9E3F61",  # Muted Rose
]


@router.get("/profile", response_model=UserProfileResponse)
def get_user_profile(
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """
    Get the authenticated user's profile. If it doesn't exist,
    pick a random avatar color (first login) and save it to the database.
    """
    user_id = current_user["id"]
    logger.info("Fetching profile for user: %s", user_id)

    profile = session.get(UserProfile, user_id)
    if not profile:
        # First-time login: select a random color and save it
        selected_color = random.choice(AVATAR_COLORS)
        logger.info(
            "First login for user %s: assigning random avatar color %s",
            user_id,
            selected_color,
        )

        profile = UserProfile(user_id=user_id, avatar_color=selected_color)
        session.add(profile)
        session.commit()
        session.refresh(profile)

    return profile


@router.put("/profile", response_model=UserProfileResponse)
def update_user_profile(
    avatar_color: str,
    session: Session = Depends(get_session),
    current_user: dict = Depends(get_current_user),
) -> Any:
    """
    Update the authenticated user's avatar color preference.
    """
    user_id = current_user["id"]
    logger.info("Updating profile color for user: %s to %s", user_id, avatar_color)

    profile = session.get(UserProfile, user_id)
    if not profile:
        profile = UserProfile(user_id=user_id, avatar_color=avatar_color)
    else:
        profile.avatar_color = avatar_color

    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile
