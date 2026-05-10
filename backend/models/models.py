from sqlalchemy import Column, String, Integer, BigInteger, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid
from backend.core.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    github_id = Column(BigInteger, unique=True, nullable=False)
    github_username = Column(String(255), nullable=False)
    github_email = Column(String(255))
    avatar_url = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Installation(Base):
    __tablename__ = "installations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    installation_id = Column(BigInteger, unique=True, nullable=False)
    account_login = Column(String(255), nullable=False)
    account_type = Column(String(50), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Repository(Base):
    __tablename__ = "repositories"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    installation_id = Column(UUID(as_uuid=True), ForeignKey("installations.id"))
    github_repo_id = Column(BigInteger, unique=True, nullable=False)
    full_name = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True)
    review_depth = Column(String(50), default="standard")

class Review(Base):
    __tablename__ = "reviews"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(UUID(as_uuid=True), ForeignKey("repositories.id"))
    pr_number = Column(Integer, nullable=False)
    pr_title = Column(String(1000))
    status = Column(String(50), default="pending") # pending/processing/completed/failed
    verdict = Column(String(50))
    quality_score = Column(Integer)
    processing_ms = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True))

class Finding(Base):
    __tablename__ = "findings"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_id = Column(UUID(as_uuid=True), ForeignKey("reviews.id", ondelete="CASCADE"))
    file_path = Column(String(1000), nullable=False)
    line_number = Column(Integer)
    category = Column(String(100)) # logic/security/style/docs
    severity = Column(String(50)) # Critical/High/Medium/Low
    title = Column(String(500))
    description = Column(Text)
    suggestion = Column(Text)
    fixed_code = Column(Text)
