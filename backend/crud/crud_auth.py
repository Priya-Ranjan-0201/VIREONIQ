import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from db.models import RefreshToken, Session, AuditLog

async def create_refresh_token(db: AsyncSession, user_id: uuid.UUID, token: str, expires_at: datetime) -> RefreshToken:
    db_obj = RefreshToken(
        user_id=user_id,
        token=token,
        expires_at=expires_at
    )
    db.add(db_obj)
    await db.flush()
    return db_obj

async def revoke_refresh_token(db: AsyncSession, token: str) -> None:
    stmt = update(RefreshToken).where(RefreshToken.token == token).values(revoked_at=datetime.now(timezone.utc))
    await db.execute(stmt)

async def revoke_all_user_refresh_tokens(db: AsyncSession, user_id: uuid.UUID) -> None:
    stmt = (
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    await db.execute(stmt)

async def get_refresh_token(db: AsyncSession, token: str):
    stmt = select(RefreshToken).where(RefreshToken.token == token)
    return (await db.execute(stmt)).scalar_one_or_none()

async def create_session(db: AsyncSession, user_id: uuid.UUID, device_id: str = None, ip_address: str = None, user_agent: str = None) -> Session:
    db_obj = Session(
        user_id=user_id,
        device_id=device_id,
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.add(db_obj)
    await db.flush()
    return db_obj

async def log_audit_event(db: AsyncSession, user_id: uuid.UUID, action: str, ip_address: str = None, user_agent: str = None) -> AuditLog:
    db_obj = AuditLog(
        user_id=user_id,
        action=action,
        ip_address=ip_address,
        user_agent=user_agent
    )
    db.add(db_obj)
    await db.flush()
    return db_obj


async def get_user_sessions(db: AsyncSession, user_id: uuid.UUID) -> list[Session]:
    stmt = select(Session).where(Session.user_id == user_id).order_by(Session.created_at.desc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def delete_session(db: AsyncSession, user_id: uuid.UUID, session_id: uuid.UUID) -> bool:
    stmt = select(Session).where(Session.id == session_id, Session.user_id == user_id)
    res = await db.execute(stmt)
    sess = res.scalar_one_or_none()
    if sess:
        await db.delete(sess)
        await db.flush()
        return True
    return False


async def get_user_login_history(db: AsyncSession, user_id: uuid.UUID, limit: int = 50) -> list[AuditLog]:
    stmt = select(AuditLog).where(
        AuditLog.user_id == user_id,
        AuditLog.action.like("LOGIN%")
    ).order_by(AuditLog.created_at.desc()).limit(limit)
    res = await db.execute(stmt)
    return list(res.scalars().all())
