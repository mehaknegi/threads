"""Who is asking. There is no real login: the browser sends an id and a role."""
from fastapi import Depends, Header, HTTPException


class Viewer:
    def __init__(self, user_id: str, role: str):
        self.user_id = user_id
        self.is_moderator = role == "moderator"


def get_viewer(x_user_id: str = Header(min_length=8, max_length=64),
               x_role: str = Header(default="user")) -> Viewer:
    if x_role not in ("user", "moderator"):
        raise HTTPException(400, "X-Role must be 'user' or 'moderator'")
    return Viewer(x_user_id, x_role)


def require_moderator(viewer: Viewer = Depends(get_viewer)) -> Viewer:
    if not viewer.is_moderator:
        raise HTTPException(403, "Moderator only")
    return viewer
