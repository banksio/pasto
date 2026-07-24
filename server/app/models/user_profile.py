from sqlmodel import Field, SQLModel


class UserProfileBase(SQLModel):
    avatar_color: str  # Hex code (e.g. #147A73) or Tailwind color class


class UserProfile(UserProfileBase, table=True):
    __tablename__ = "userprofile"
    user_id: str = Field(primary_key=True)  # Pocket ID sub/id string


class UserProfileResponse(UserProfileBase):
    user_id: str
