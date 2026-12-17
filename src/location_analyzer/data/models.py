"""
SQLAlchemy ORM models for the Location Analyzer app schema.

Geography / census tables live in schema `geo` and are accessed via SQL
(resolvers), not these ORM models.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    String, Integer, Float, Text, DateTime,
    ForeignKey, Index, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from location_analyzer.data.database import Base

_APP = {"schema": "app"}
_FK_POSTCODE = "app.postcodes.postcode"


class Postcode(Base):
    """Core postcode record (prediction cache hub)."""
    __tablename__ = "postcodes"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), primary_key=True)
    outercode: Mapped[Optional[str]] = mapped_column(String(5), index=True)
    radius: Mapped[Optional[float]] = mapped_column(Float)
    address: Mapped[Optional[str]] = mapped_column(String(255))
    prediction: Mapped[Optional[float]] = mapped_column(Float)
    min_prediction: Mapped[Optional[float]] = mapped_column(Float)
    max_prediction: Mapped[Optional[float]] = mapped_column(Float)
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)

    dist_station: Mapped[Optional[float]] = mapped_column(Float)
    dist_mcd_kfc: Mapped[Optional[float]] = mapped_column(Float)
    dist_mosque: Mapped[Optional[float]] = mapped_column(Float)
    dist_uni: Mapped[Optional[float]] = mapped_column(Float)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    demographics: Mapped[Optional["Demographics"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_ethnicity: Mapped[Optional["CrystalEthnicity"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_restaurants: Mapped[Optional["CrystalRestaurant"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_pubs: Mapped[Optional["CrystalPub"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_income: Mapped[Optional["CrystalIncome"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_transport: Mapped[Optional["CrystalTransport"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    crystal_occupation: Mapped[Optional["CrystalOccupation"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )
    universities: Mapped[Optional["University"]] = relationship(
        back_populates="postcode_ref", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Postcode(postcode='{self.postcode}', prediction={self.prediction})>"


class Demographics(Base):
    __tablename__ = "postcode_area_demographics"
    __table_args__ = _APP

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), unique=True)
    population: Mapped[Optional[int]] = mapped_column(Integer)
    households: Mapped[Optional[int]] = mapped_column(Integer)
    avg_household_income: Mapped[Optional[float]] = mapped_column(Float)
    unemployment_rate: Mapped[Optional[float]] = mapped_column(Float)
    working: Mapped[Optional[float]] = mapped_column(Float)
    unemployed: Mapped[Optional[float]] = mapped_column(Float)
    ab: Mapped[Optional[float]] = mapped_column(Float)
    c1_c2: Mapped[Optional[float]] = mapped_column(Float)
    de: Mapped[Optional[float]] = mapped_column(Float)
    white: Mapped[Optional[float]] = mapped_column(Float)
    non_white: Mapped[Optional[float]] = mapped_column(Float)
    rateable_value: Mapped[Optional[float]] = mapped_column(Float)
    workplace_to_resident_ratio: Mapped[Optional[float]] = mapped_column(Float)
    ethnic_diversity_index: Mapped[Optional[float]] = mapped_column(Float)
    percent_muslim: Mapped[Optional[float]] = mapped_column(Float)

    postcode_ref: Mapped["Postcode"] = relationship(back_populates="demographics")


class CrystalEthnicity(Base):
    __tablename__ = "crystal_ethnicity"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), primary_key=True)
    ethnicity: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_ethnicity")


class CrystalRestaurant(Base):
    __tablename__ = "crystal_restaurants"
    __table_args__ = _APP

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), unique=True)
    restaurants: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_restaurants")


class CrystalPub(Base):
    __tablename__ = "crystal_pubs"
    __table_args__ = _APP

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), unique=True)
    pubs: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_pubs")


class CrystalIncome(Base):
    __tablename__ = "crystal_income"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), primary_key=True)
    income: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_income")


class CrystalTransport(Base):
    __tablename__ = "crystal_transport"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), primary_key=True)
    transport: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_transport")


class CrystalOccupation(Base):
    __tablename__ = "crystal_occupation"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), primary_key=True)
    occupation: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="crystal_occupation")


class University(Base):
    __tablename__ = "gmaps_universities"
    __table_args__ = _APP

    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), primary_key=True)
    universities: Mapped[Optional[dict]] = mapped_column(JSONB)
    postcode_ref: Mapped["Postcode"] = relationship(back_populates="universities")


class GoogleMapsPlace(Base):
    __tablename__ = "google_maps_places"
    __table_args__ = (
        Index("ix_gmaps_postcode_name", "postcode", "name"),
        _APP,
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    postcode: Mapped[str] = mapped_column(String(10), ForeignKey(_FK_POSTCODE), index=True)
    name: Mapped[Optional[str]] = mapped_column(String(255))
    address: Mapped[Optional[str]] = mapped_column(String(500))
    website: Mapped[Optional[str]] = mapped_column(String(500))
    phone_number: Mapped[Optional[str]] = mapped_column(String(50))
    reviews_count: Mapped[Optional[int]] = mapped_column(Integer)
    reviews_average: Mapped[Optional[float]] = mapped_column(Float)
    latitude: Mapped[Optional[float]] = mapped_column(Float)
    longitude: Mapped[Optional[float]] = mapped_column(Float)
    url: Mapped[Optional[str]] = mapped_column(Text)
    place_type: Mapped[Optional[str]] = mapped_column(String(100))


class SalesData(Base):
    __tablename__ = "sales_data"
    __table_args__ = (
        Index("ix_sales_branch_date", "branch_name", "date"),
        _APP,
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    branch_name: Mapped[str] = mapped_column(String(255), index=True)
    postcode: Mapped[Optional[str]] = mapped_column(String(10), index=True)
    outercode: Mapped[Optional[str]] = mapped_column(String(5))
    source: Mapped[Optional[str]] = mapped_column(String(100))
    shopname: Mapped[Optional[str]] = mapped_column(String(255))
    date: Mapped[Optional[datetime]] = mapped_column(DateTime, index=True)
    day_of_week: Mapped[Optional[str]] = mapped_column(String(10))
    total_sale: Mapped[Optional[float]] = mapped_column(Float)


class BranchMaturity(Base):
    __tablename__ = "branch_maturity"
    __table_args__ = (
        Index("ix_maturity_branch_postcode", "branch_name", "postcode"),
        UniqueConstraint("brand_key", "postcode", name="uq_maturity_brand_postcode"),
        _APP,
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    branch_name: Mapped[str] = mapped_column(String(255), index=True)
    brand_key: Mapped[str] = mapped_column(String(64), index=True, default="Unknown")
    postcode: Mapped[str] = mapped_column(String(10), index=True)
    last_known_date: Mapped[datetime] = mapped_column(DateTime)
    base_days_since_open: Mapped[int] = mapped_column(Integer)

    def __repr__(self) -> str:
        return f"<BranchMaturity(branch='{self.branch_name}', base_days={self.base_days_since_open})>"
