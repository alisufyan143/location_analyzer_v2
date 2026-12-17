"""app_geo_schemas_postgis

Create app/geo schemas, move app tables into app, harden branch_maturity,
create empty geo DDL with PostGIS geom columns.

Revision ID: 20260417_schemas
Revises: 20260417_baseline
Create Date: 2026-04-17
"""

from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
revision: str = "20260417_schemas"
down_revision: Union[str, Sequence[str], None] = "20260417_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

APP_TABLES = [
    "postcodes",
    "postcode_area_demographics",
    "crystal_ethnicity",
    "crystal_restaurants",
    "crystal_pubs",
    "crystal_income",
    "crystal_transport",
    "crystal_occupation",
    "gmaps_universities",
    "google_maps_places",
    "sales_data",
    "branch_maturity",
]


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS app")
    op.execute("CREATE SCHEMA IF NOT EXISTS geo")
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")

    # Move existing public app tables into app schema
    for t in APP_TABLES:
        op.execute(f'ALTER TABLE IF EXISTS public."{t}" SET SCHEMA app')

    # Harden branch_maturity
    op.add_column(
        "branch_maturity",
        sa.Column("brand_key", sa.String(length=64), nullable=True),
        schema="app",
    )
    op.execute(
        """
        UPDATE app.branch_maturity
        SET brand_key = COALESCE(NULLIF(TRIM(branch_name), ''), 'Unknown')
        WHERE brand_key IS NULL
        """
    )
    op.alter_column("branch_maturity", "brand_key", nullable=False, schema="app")
    op.create_index(
        "ix_branch_maturity_brand_key",
        "branch_maturity",
        ["brand_key"],
        schema="app",
    )
    op.create_index(
        "uq_maturity_brand_postcode",
        "branch_maturity",
        ["brand_key", "postcode"],
        unique=True,
        schema="app",
    )

    # Prefer JSONB for crystal blobs (cast in place)
    for table, col in [
        ("crystal_ethnicity", "ethnicity"),
        ("crystal_restaurants", "restaurants"),
        ("crystal_pubs", "pubs"),
        ("crystal_income", "income"),
        ("crystal_transport", "transport"),
        ("crystal_occupation", "occupation"),
        ("gmaps_universities", "universities"),
    ]:
        op.execute(
            f"""
            ALTER TABLE app.{table}
            ALTER COLUMN {col} TYPE JSONB USING {col}::jsonb
            """
        )

    # --- geo reference tables (empty; loaded by ETL) ---
    op.create_table(
        "postcode_index",
        sa.Column("postcode_clean", sa.String(16), primary_key=True),
        sa.Column("pcds", sa.String(16), nullable=True),
        sa.Column("lad_code", sa.String(16), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("oa21", sa.String(16), nullable=True),
        sa.Column("lsoa21", sa.String(16), nullable=True),
        sa.Column("msoa21", sa.String(16), nullable=True),
        schema="geo",
    )
    op.create_index("idx_geo_postcode_oa21", "postcode_index", ["oa21"], schema="geo")

    op.create_table(
        "census_data",
        sa.Column("oa_code", sa.String(16), primary_key=True),
        sa.Column("population", sa.Integer()),
        sa.Column("households", sa.Integer()),
        sa.Column("white_count", sa.Integer()),
        sa.Column("total_eth", sa.Integer()),
        sa.Column("muslim_count", sa.Integer()),
        sa.Column("total_rel", sa.Integer()),
        sa.Column("unemployed_count", sa.Integer()),
        sa.Column("total_eco", sa.Integer()),
        sa.Column("ab_count", sa.Integer()),
        sa.Column("c1c2_count", sa.Integer()),
        sa.Column("de_count", sa.Integer()),
        sa.Column("nssec_total", sa.Integer()),
        sa.Column("white", sa.Float()),
        sa.Column("non_white", sa.Float()),
        sa.Column("percent_muslim", sa.Float()),
        sa.Column("unemployment_rate", sa.Float()),
        sa.Column("working", sa.Float()),
        sa.Column("unemployed", sa.Float()),
        sa.Column("ab", sa.Float()),
        sa.Column("c1c2", sa.Float()),
        sa.Column("de", sa.Float()),
        schema="geo",
    )

    op.create_table(
        "census_occupation",
        sa.Column("geo_code", sa.String(16), primary_key=True),
        sa.Column("managerial_professional", sa.Float()),
        sa.Column("intermediate", sa.Float()),
        sa.Column("routine_manual", sa.Float()),
        sa.Column("never_worked", sa.Float()),
        sa.Column("full_time_students", sa.Float()),
        schema="geo",
    )

    op.create_table(
        "imd_data",
        sa.Column("lsoa_code", sa.String(16), primary_key=True),
        sa.Column("income_score", sa.Float()),
        sa.Column("employment_score", sa.Float()),
        schema="geo",
    )

    op.create_table(
        "msoa_income",
        sa.Column("msoa_code", sa.String(16), primary_key=True),
        sa.Column("total_annual_income", sa.Float()),
        schema="geo",
    )

    op.create_table(
        "area_metrics",
        sa.Column("area_code", sa.String(16), primary_key=True),
        sa.Column("rateable_value", sa.Float()),
        sa.Column("workplace_ratio", sa.Float()),
        sa.Column("diversity_index", sa.Float()),
        schema="geo",
    )

    op.create_table(
        "ni_census_data",
        sa.Column("dz_code", sa.String(16), primary_key=True),
        sa.Column("population", sa.Integer()),
        sa.Column("households", sa.Integer()),
        sa.Column("white", sa.Integer()),
        sa.Column("non_white", sa.Integer()),
        sa.Column("muslim", sa.Integer()),
        sa.Column("total_rel", sa.Integer()),
        sa.Column("working", sa.Integer()),
        sa.Column("unemployed", sa.Integer()),
        sa.Column("total_eco", sa.Integer()),
        sa.Column("ab", sa.Integer()),
        sa.Column("c1c2", sa.Integer()),
        sa.Column("de", sa.Integer()),
        schema="geo",
    )

    op.create_table(
        "postcode_distances",
        sa.Column("postcode_clean", sa.String(16), primary_key=True),
        sa.Column("distance_to_mcdonalds_kfc_mi", sa.Float()),
        sa.Column("distance_to_mosque_mi", sa.Float()),
        sa.Column("distance_to_university_mi", sa.Float()),
        sa.Column("distance_to_nearest_station_mi", sa.Float()),
        schema="geo",
    )

    # Scotland
    op.create_table(
        "scot_postcode_index",
        sa.Column("postcode_clean", sa.String(16), primary_key=True),
        sa.Column("dz2022", sa.String(16)),
        sa.Column("dz11", sa.String(16)),
        schema="geo",
    )
    op.create_table(
        "scot_simd_indicators",
        sa.Column("data_zone", sa.String(16), primary_key=True),
        sa.Column("total_population", sa.Integer()),
        sa.Column("working_age_population", sa.Integer()),
        sa.Column("income_rate", sa.Float()),
        sa.Column("employment_rate", sa.Float()),
        sa.Column("employment_count", sa.Integer()),
        sa.Column("pt_retail", sa.Float()),
        sa.Column("pt_gp", sa.Float()),
        schema="geo",
    )
    op.create_table(
        "scot_simd_ranks",
        sa.Column("data_zone", sa.String(16), primary_key=True),
        sa.Column("simd_rank", sa.Integer()),
        sa.Column("country_decile", sa.Integer()),
        schema="geo",
    )
    op.create_table(
        "scot_income",
        sa.Column("data_zone", sa.String(16), primary_key=True),
        sa.Column("weekly_median_income", sa.Float()),
        sa.Column("households", sa.Integer()),
        schema="geo",
    )
    op.create_table(
        "scot_census",
        sa.Column("dz2022", sa.String(16), primary_key=True),
        sa.Column("pop", sa.Integer()),
        sa.Column("white", sa.Integer()),
        sa.Column("white_british", sa.Integer()),
        sa.Column("white_irish", sa.Integer()),
        sa.Column("indian", sa.Integer()),
        sa.Column("pakistani", sa.Integer()),
        sa.Column("bangladeshi", sa.Integer()),
        sa.Column("chinese", sa.Integer()),
        sa.Column("mixed", sa.Integer()),
        sa.Column("arab", sa.Integer()),
        sa.Column("rel_christian", sa.Integer()),
        sa.Column("muslim", sa.Integer()),
        sa.Column("rel_hindu", sa.Integer()),
        sa.Column("rel_sikh", sa.Integer()),
        sa.Column("rel_jewish", sa.Integer()),
        sa.Column("rel_buddhist", sa.Integer()),
        sa.Column("rel_none", sa.Integer()),
        sa.Column("rel_ns", sa.Integer()),
        sa.Column("age_20_39", sa.Integer()),
        sa.Column("age_40_59", sa.Integer()),
        sa.Column("age_60_79", sa.Integer()),
        sa.Column("age_80_plus", sa.Integer()),
        sa.Column("edu_degree", sa.Integer()),
        sa.Column("edu_fe", sa.Integer()),
        sa.Column("edu_upper", sa.Integer()),
        sa.Column("edu_lower", sa.Integer()),
        sa.Column("edu_none", sa.Integer()),
        sa.Column("ab", sa.Integer()),
        sa.Column("c1c2", sa.Integer()),
        sa.Column("de", sa.Integer()),
        sa.Column("t16", sa.Integer()),
        sa.Column("occ_inter", sa.Integer()),
        sa.Column("occ_routine", sa.Integer()),
        sa.Column("occ_never", sa.Integer()),
        sa.Column("occ_student", sa.Integer()),
        schema="geo",
    )

    # Spatial tables — columns via SQLAlchemy, geography via PostGIS DDL
    op.execute(
        """
        CREATE TABLE geo.transport_nodes (
            atco_code VARCHAR(32) PRIMARY KEY,
            common_name TEXT,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            stop_type VARCHAR(32),
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_transport_geom ON geo.transport_nodes USING GIST (geom);
        CREATE INDEX idx_geo_transport_type ON geo.transport_nodes (stop_type);
        CREATE INDEX idx_geo_transport_coords ON geo.transport_nodes (latitude, longitude);
        """
    )
    op.execute(
        """
        CREATE TABLE geo.amenities (
            id SERIAL PRIMARY KEY,
            name TEXT,
            type VARCHAR(64),
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_amenities_geom ON geo.amenities USING GIST (geom);
        CREATE INDEX idx_geo_amenity_type ON geo.amenities (type);
        """
    )
    op.execute(
        """
        CREATE TABLE geo.poi_mcdonalds_kfc (
            id SERIAL PRIMARY KEY,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            name TEXT,
            brand VARCHAR(64),
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_poi_mcd_geom ON geo.poi_mcdonalds_kfc USING GIST (geom);
        CREATE TABLE geo.poi_mosques (
            id SERIAL PRIMARY KEY,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            name TEXT,
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_poi_mosques_geom ON geo.poi_mosques USING GIST (geom);
        CREATE TABLE geo.poi_universities (
            id SERIAL PRIMARY KEY,
            latitude DOUBLE PRECISION,
            longitude DOUBLE PRECISION,
            name TEXT,
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_poi_uni_geom ON geo.poi_universities USING GIST (geom);
        CREATE TABLE geo.scot_stations (
            id SERIAL PRIMARY KEY,
            lat DOUBLE PRECISION,
            lng DOUBLE PRECISION,
            type VARCHAR(64),
            geom geography(Point, 4326)
        );
        CREATE INDEX idx_geo_scot_stations_geom ON geo.scot_stations USING GIST (geom);
        """
    )

    # Default search_path for postgres role in this DB (local dev)
    op.execute('ALTER DATABASE location_analyzer SET search_path TO app, geo, public')


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS geo CASCADE")
    for t in reversed(APP_TABLES):
        op.execute(f'ALTER TABLE IF EXISTS app."{t}" SET SCHEMA public')
    op.execute("DROP SCHEMA IF EXISTS app CASCADE")
