"""
SQLAlchemy Models for MeetNMeal Database (PostgreSQL + pgvector)
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import (
    Column, Integer, String, Float, Text, Boolean, DateTime,
    ForeignKey, Numeric, Table, func
)
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from pgvector.sqlalchemy import Vector

Base = declarative_base()

# Association table for Many-to-Many relationship between restaurants and dishes
restaurant_dishes = Table(
    "restaurant_dishes",
    Base.metadata,
    Column("restaurant_id", Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), primary_key=True),
    Column("dish_id", Integer, ForeignKey("dishes.id", ondelete="CASCADE"), primary_key=True),
)


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    branches = relationship("Branch", back_populates="location")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    cuisines = Column(ARRAY(Text), nullable=False, default=list)
    rest_type = Column(ARRAY(Text), nullable=False, default=list)
    cost = Column(Integer, nullable=True, index=True)
    mean_rating = Column(Numeric(3, 2), nullable=True)
    votes = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    branches = relationship("Branch", back_populates="restaurant", cascade="all, delete-orphan")
    dishes = relationship("Dish", secondary=restaurant_dishes, back_populates="restaurants")
    chunks = relationship("RestaurantChunk", back_populates="restaurant", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="restaurant")


class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    original_restaurant_id = Column(Integer, nullable=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id", ondelete="RESTRICT"), nullable=False, index=True)
    address = Column(Text, nullable=True)
    rate = Column(Numeric(3, 2), nullable=True)
    votes = Column(Integer, default=0)
    cost = Column(Integer, nullable=True, index=True)
    online_order = Column(Boolean, default=False)
    book_table = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    restaurant = relationship("Restaurant", back_populates="branches")
    location = relationship("Location", back_populates="branches")
    recommendations = relationship("Recommendation", back_populates="branch")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    normalized_name = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    restaurants = relationship("Restaurant", secondary=restaurant_dishes, back_populates="dishes")


class RestaurantChunk(Base):
    __tablename__ = "restaurant_chunks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True)
    source = Column(String(50), nullable=False)  # 'review', 'menu', 'profile'
    text = Column(Text, nullable=False)
    embedding = Column(Vector(384), nullable=True)  # 384 dimensions for all-MiniLM-L6-v2
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    restaurant = relationship("Restaurant", back_populates="chunks")


class Group(Base):
    __tablename__ = "groups"

    id = Column(String(64), primary_key=True)
    status = Column(String(50), nullable=False, default="active")  # 'active', 'computed', 'closed', 'expired'
    metadata_ = Column("metadata", JSONB, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    participants = relationship("Participant", back_populates="group", cascade="all, delete-orphan")
    preferences = relationship("Preference", back_populates="group", cascade="all, delete-orphan")
    recommendations = relationship("Recommendation", back_populates="group", cascade="all, delete-orphan")
    llm_calls = relationship("LLMCall", back_populates="group")


class Participant(Base):
    __tablename__ = "participants"

    id = Column(String(64), primary_key=True)
    group_id = Column(String(64), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=True)
    ready = Column(Boolean, default=False)
    joined_at = Column(DateTime(timezone=True), server_default=func.now())

    group = relationship("Group", back_populates="participants")
    preferences = relationship("Preference", back_populates="participant", cascade="all, delete-orphan")


class Preference(Base):
    __tablename__ = "preferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    participant_id = Column(String(64), ForeignKey("participants.id", ondelete="CASCADE"), nullable=False, index=True)
    group_id = Column(String(64), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False, index=True)
    raw_text = Column(Text, nullable=True)
    parsed = Column(JSONB, nullable=False)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())

    group = relationship("Group", back_populates="preferences")
    participant = relationship("Participant", back_populates="preferences")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(String(64), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False, index=True)
    restaurant_id = Column(Integer, ForeignKey("restaurants.id", ondelete="SET NULL"), nullable=True, index=True)
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    rank = Column(Integer, nullable=False)
    score_breakdown = Column(JSONB, nullable=False)
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    group = relationship("Group", back_populates="recommendations")
    restaurant = relationship("Restaurant", back_populates="recommendations")
    branch = relationship("Branch", back_populates="recommendations")


class LLMCall(Base):
    __tablename__ = "llm_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    group_id = Column(String(64), ForeignKey("groups.id", ondelete="SET NULL"), nullable=True, index=True)
    prompt_version = Column(String(50), nullable=True)
    latency_ms = Column(Float, nullable=True)
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    tool_calls = Column(JSONB, default=list)
    model = Column(String(100), nullable=True)
    status = Column(String(50), default="success")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    group = relationship("Group", back_populates="llm_calls")
