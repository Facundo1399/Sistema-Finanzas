
import hmac

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
from models.usuarios import RolUsuario, Usuario
from security.auth import decode_access_token, password_token_version


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/auth/login"
)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Usuario:

    credenciales_invalidas = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token inválido o expirado",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_access_token(token)

    if not payload:
        raise credenciales_invalidas

    subject = payload.get("sub")

    if not isinstance(subject, str) or not subject:
        raise credenciales_invalidas

    try:
        usuario_id = int(subject)

        if usuario_id <= 0:
            raise ValueError

    except ValueError:
        raise credenciales_invalidas

    usuario = db.get(Usuario, usuario_id)

    version_token = payload.get("pwdv")
    if (
        usuario is None
        or not usuario.activo
        or not isinstance(version_token, str)
        or not hmac.compare_digest(
            version_token,
            password_token_version(usuario.password_hash),
        )
    ):
        raise credenciales_invalidas

    return usuario


def require_roles(*roles: RolUsuario):

    def verificar(
        usuario: Usuario = Depends(get_current_user)
    ) -> Usuario:

        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permiso para esta acción",
            )

        return usuario

    return verificar
