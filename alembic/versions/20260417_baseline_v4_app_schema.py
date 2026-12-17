"""baseline_v4_app_schema

App DB tables only (PostgreSQL / SQLite). Does NOT manage uk_master.db
offline geography tables — those stay in SQLite under DVC.

Revision ID: 20260417_baseline
Revises:
Create Date: 2026-04-17
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "20260417_baseline"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "postcodes",
        sa.Column("postcode", sa.String(length=10), primary_key=True),
        sa.Column("outercode", sa.String(length=5), nullable=True),
        sa.Column("radius", sa.Float(), nullable=True),
        sa.Column("address", sa.String(length=255), nullable=True),
        sa.Column("prediction", sa.Float(), nullable=True),
        sa.Column("min_prediction", sa.Float(), nullable=True),
        sa.Column("max_prediction", sa.Float(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("dist_station", sa.Float(), nullable=True),
        sa.Column("dist_mcd_kfc", sa.Float(), nullable=True),
        sa.Column("dist_mosque", sa.Float(), nullable=True),
        sa.Column("dist_uni", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP")),
    )
    op.create_index("ix_postcodes_outercode", "postcodes", ["outercode"])

    op.create_table(
        "postcode_area_demographics",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), unique=True),
        sa.Column("population", sa.Integer(), nullable=True),
        sa.Column("households", sa.Integer(), nullable=True),
        sa.Column("avg_household_income", sa.Float(), nullable=True),
        sa.Column("unemployment_rate", sa.Float(), nullable=True),
        sa.Column("working", sa.Float(), nullable=True),
        sa.Column("unemployed", sa.Float(), nullable=True),
        sa.Column("ab", sa.Float(), nullable=True),
        sa.Column("c1_c2", sa.Float(), nullable=True),
        sa.Column("de", sa.Float(), nullable=True),
        sa.Column("white", sa.Float(), nullable=True),
        sa.Column("non_white", sa.Float(), nullable=True),
        sa.Column("rateable_value", sa.Float(), nullable=True),
        sa.Column("workplace_to_resident_ratio", sa.Float(), nullable=True),
        sa.Column("ethnic_diversity_index", sa.Float(), nullable=True),
        sa.Column("percent_muslim", sa.Float(), nullable=True),
    )

    op.create_table(
        "crystal_ethnicity",
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), primary_key=True),
        sa.Column("ethnicity", sa.JSON(), nullable=True),
    )
    op.create_table(
        "crystal_restaurants",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), unique=True),
        sa.Column("restaurants", sa.JSON(), nullable=True),
    )
    op.create_table(
        "crystal_pubs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), unique=True),
        sa.Column("pubs", sa.JSON(), nullable=True),
    )
    op.create_table(
        "crystal_income",
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), primary_key=True),
        sa.Column("income", sa.JSON(), nullable=True),
    )
    op.create_table(
        "crystal_transport",
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), primary_key=True),
        sa.Column("transport", sa.JSON(), nullable=True),
    )
    op.create_table(
        "crystal_occupation",
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), primary_key=True),
        sa.Column("occupation", sa.JSON(), nullable=True),
    )
    op.create_table(
        "gmaps_universities",
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), primary_key=True),
        sa.Column("universities", sa.JSON(), nullable=True),
    )
    op.create_table(
        "google_maps_places",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("postcode", sa.String(length=10), sa.ForeignKey("postcodes.postcode"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("address", sa.String(length=500), nullable=True),
        sa.Column("website", sa.String(length=500), nullable=True),
        sa.Column("phone_number", sa.String(length=50), nullable=True),
        sa.Column("reviews_count", sa.Integer(), nullable=True),
        sa.Column("reviews_average", sa.Float(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("place_type", sa.String(length=100), nullable=True),
    )
    op.create_index("ix_gmaps_postcode_name", "google_maps_places", ["postcode", "name"])
    op.create_index("ix_google_maps_places_postcode", "google_maps_places", ["postcode"])

    op.create_table(
        "sales_data",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("branch_name", sa.String(length=255), nullable=False),
        sa.Column("postcode", sa.String(length=10), nullable=True),
        sa.Column("outercode", sa.String(length=5), nullable=True),
        sa.Column("source", sa.String(length=100), nullable=True),
        sa.Column("shopname", sa.String(length=255), nullable=True),
        sa.Column("date", sa.DateTime(), nullable=True),
        sa.Column("day_of_week", sa.String(length=10), nullable=True),
        sa.Column("total_sale", sa.Float(), nullable=True),
    )
    op.create_index("ix_sales_data_branch_name", "sales_data", ["branch_name"])
    op.create_index("ix_sales_data_postcode", "sales_data", ["postcode"])
    op.create_index("ix_sales_data_date", "sales_data", ["date"])
    op.create_index("ix_sales_branch_date", "sales_data", ["branch_name", "date"])

    op.create_table(
        "branch_maturity",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("branch_name", sa.String(length=255), nullable=False),
        sa.Column("postcode", sa.String(length=10), nullable=False),
        sa.Column("last_known_date", sa.DateTime(), nullable=False),
        sa.Column("base_days_since_open", sa.Integer(), nullable=False),
    )
    op.create_index("ix_branch_maturity_branch_name", "branch_maturity", ["branch_name"])
    op.create_index("ix_branch_maturity_postcode", "branch_maturity", ["postcode"])
    op.create_index("ix_maturity_branch_postcode", "branch_maturity", ["branch_name", "postcode"])


def downgrade() -> None:
    op.drop_table("branch_maturity")
    op.drop_table("sales_data")
    op.drop_table("google_maps_places")
    op.drop_table("gmaps_universities")
    op.drop_table("crystal_occupation")
    op.drop_table("crystal_transport")
    op.drop_table("crystal_income")
    op.drop_table("crystal_pubs")
    op.drop_table("crystal_restaurants")
    op.drop_table("crystal_ethnicity")
    op.drop_table("postcode_area_demographics")
    op.drop_table("postcodes")
