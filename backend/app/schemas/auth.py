from pydantic import BaseModel, Field, field_validator
class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)
class UserOut(BaseModel):
    id: int; username: str; display_name: str; role: str; is_active: bool
class LoginOut(BaseModel):
    access_token: str; token_type: str = "bearer"; user: UserOut
class UserCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=200)
    role: str = "volunteer"
    @field_validator("role")
    @classmethod
    def check_role(cls, v):
        if v not in ("admin","supervisor","volunteer"):
            raise ValueError("role must be admin, supervisor or volunteer")
        return v
    @field_validator("username","display_name")
    @classmethod
    def strip(cls, v): return v.strip()
