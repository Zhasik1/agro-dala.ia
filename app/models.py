"""SQLAlchemy database models for Agro Dala.IA."""

from uuid import uuid4

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Numeric, String, Text  # type: ignore[import-not-found]
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID  # type: ignore[import-not-found]
from sqlalchemy.ext.declarative import declarative_base  # type: ignore[import-not-found]
from sqlalchemy.orm import relationship  # type: ignore[import-not-found]
from sqlalchemy.sql import func  # type: ignore[import-not-found]

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), nullable=False, unique=True, index=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="farmer")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    farms = relationship("Farm", back_populates="user", cascade="all, delete-orphan")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    location_geo = Column(JSONB, nullable=True)  # {"lat": 54.88, "lon": 69.14}
    area_ha = Column(Numeric(10, 2), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    user = relationship("User", back_populates="farms")
    soil_samples = relationship("SoilSample", back_populates="farm", cascade="all, delete-orphan")
    weather_logs = relationship("WeatherLog", back_populates="farm", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="farm", cascade="all, delete-orphan")


class SoilSample(Base):
    __tablename__ = "soil_samples"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    farm_id = Column(PG_UUID(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    sample_date = Column(Date, nullable=False, index=True)
    n = Column(Numeric(10, 2), nullable=True)  # Nitrogen
    p = Column(Numeric(10, 2), nullable=True)  # Phosphorus
    k = Column(Numeric(10, 2), nullable=True)  # Potassium
    ph = Column(Numeric(4, 2), nullable=True)
    moisture_pct = Column(Numeric(5, 2), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    farm = relationship("Farm", back_populates="soil_samples")
    predictions = relationship("Prediction", back_populates="sample")


class WeatherLog(Base):
    __tablename__ = "weather_logs"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    farm_id = Column(PG_UUID(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    temp_c = Column(Numeric(5, 2), nullable=True)
    humidity_pct = Column(Numeric(5, 2), nullable=True)
    rainfall_mm = Column(Numeric(6, 2), nullable=True)
    wind_speed_kmh = Column(Numeric(5, 2), nullable=True)
    conditions = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    farm = relationship("Farm", back_populates="weather_logs")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    version = Column(String(50), nullable=False)
    model_type = Column(String(50), nullable=False)  # crop_classifier, fertilizer_recommender
    metrics_json = Column(JSONB, nullable=True)  # {"accuracy": 0.87, "f1": 0.85}
    artifact_path = Column(String(512), nullable=False)  # S3 path or local
    is_active = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    predictions = relationship("Prediction", back_populates="model_version")


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    farm_id = Column(PG_UUID(as_uuid=True), ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    sample_id = Column(PG_UUID(as_uuid=True), ForeignKey("soil_samples.id", ondelete="SET NULL"), nullable=True, index=True)
    model_version_id = Column(PG_UUID(as_uuid=True), ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True)
    predicted_crop = Column(String(100), nullable=False)
    confidence_pct = Column(Numeric(5, 2), nullable=True)
    alternatives_json = Column(JSONB, nullable=True)  # [{"crop":"barley","confidence":9.1}]
    feature_importances_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    farm = relationship("Farm", back_populates="predictions")
    sample = relationship("SoilSample", back_populates="predictions")
    model_version = relationship("ModelVersion", back_populates="predictions")
    fertilizer_recs = relationship("FertilizerRec", back_populates="prediction", cascade="all, delete-orphan")


class FertilizerRec(Base):
    __tablename__ = "fertilizer_recs"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    prediction_id = Column(PG_UUID(as_uuid=True), ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False, index=True)
    element = Column(String(10), nullable=False)  # N, P, K
    current_value = Column(Numeric(10, 2), nullable=True)
    target_value = Column(Numeric(10, 2), nullable=True)
    fertilizer_type = Column(String(100), nullable=True)
    kg_per_ha = Column(Numeric(10, 2), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    prediction = relationship("Prediction", back_populates="fertilizer_recs")
