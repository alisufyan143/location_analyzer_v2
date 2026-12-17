"""
PredictService — R1–R5 orchestration for /predict.

Keeps HTTP adapters thin: cache lookup, offline resolve, persist, maturity,
and V4 ensemble inference live here.
"""

from __future__ import annotations

import asyncio
import calendar
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

import pandas as pd
from sqlalchemy import func
from sqlalchemy.orm import sessionmaker

from location_analyzer.api.schemas import (
    GranularTimeSeries,
    PredictRequest,
    PredictResponse,
    TimeSeriesPrediction,
)
from location_analyzer.data.models import BranchMaturity
from location_analyzer.data.repository import PostcodeRepository
from location_analyzer.pipeline.inference_pipeline import InferencePipeline
from location_analyzer.utils.brand_matcher import BrandMatcher
from location_analyzer.utils.calendar_utils import CalendarUtility

logger = logging.getLogger(__name__)


class PredictError(Exception):
    """Application-level prediction failure with an HTTP status hint."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _log_phase(phase: str, name: str, detail: str) -> None:
    logger.info("\n  [PHASE %s] %s\n  %s", phase, name, detail)


class PredictService:
    """Orchestrates offline feature resolution + V4 sales forecasting."""

    def __init__(
        self,
        model_service: Any,
        session_factory: Optional[sessionmaker] = None,
        pipeline_factory: Optional[Callable[[], InferencePipeline]] = None,
    ):
        if not model_service:
            raise PredictError("PredictionService is offline.", status_code=500)
        self.model_service = model_service
        self.session_factory = session_factory
        self._pipeline_factory = pipeline_factory or InferencePipeline

    @property
    def model_version(self) -> Optional[str]:
        return getattr(self.model_service, "model_version", None)

    async def predict(self, request_body: PredictRequest) -> PredictResponse:
        postcode = request_body.postcode.upper().strip()

        logger.info(
            "\n"
            "╔══════════════════════════════════════════════════════════╗\n"
            "║  /predict  REQUEST RECEIVED                              ║\n"
            "╚══════════════════════════════════════════════════════════╝\n"
            "  INPUT  postcode=%s  branch=%s  range=%s/%s to %s/%s",
            postcode,
            request_body.branch_name or "(none)",
            request_body.from_month,
            request_body.from_year,
            request_body.to_month,
            request_body.to_year,
        )

        features = None
        display_data: dict = {}
        source_type = "offline_resolve"

        # ── Phase R1: DB Cache Lookup ─────────────────────────────────────────
        _log_phase("R1", "DB Cache Lookup", f"postcode={postcode}")
        if self.session_factory and not request_body.force_refresh:
            with self.session_factory() as session:
                repo = PostcodeRepository(session)
                features = repo.get_features_for_postcode(postcode)

        if features is not None:
            _log_phase("R1b", "Load Display Data from DB", f"postcode={postcode}")
            if self.session_factory:
                with self.session_factory() as session:
                    repo = PostcodeRepository(session)
                    display_data = repo.get_display_data(postcode)
            source_type = "database_cache"
            logger.info("  [PHASE R1] DB HIT -- skipping offline resolve")
        else:
            # ── Phase R2: Offline resolve (UnitedResolver via pipeline) ───────
            _log_phase("R2", "Offline Resolve Pipeline", f"postcode={postcode}")
            pipeline = self._pipeline_factory()
            features = await asyncio.to_thread(pipeline.run, postcode)
            if not features:
                raise PredictError(
                    f"Could not extract any data for postcode: {postcode}",
                    status_code=404,
                )

            display_data = features.pop("_display", {})

            # ── Phase R3: Persist to DB ───────────────────────────────────────
            _log_phase("R3", "Persist to DB", f"postcode={postcode}")
            demographics_valid = (
                features.get("population", 0) > 0 and features.get("de") is not None
            )
            crystalroof_valid = "transport" in display_data and isinstance(
                display_data["transport"], dict
            )

            if demographics_valid and crystalroof_valid:
                if self.session_factory:
                    with self.session_factory() as session:
                        repo = PostcodeRepository(session)
                        repo.save_scraped_result(
                            postcode, features, display_data=display_data
                        )
                        session.commit()
                    logger.info("  [PHASE R3] DB write complete")
            else:
                logger.warning(
                    "  [PHASE R3] Resolve returned partial or missing critical data. "
                    "Bypassing Cache/DB."
                )

        if request_body.branch_name:
            features["Branch Name"] = request_body.branch_name

        # ── Phase R5: ML Inference (user-defined date range) ──────────────────
        _log_phase("R5", "V4 ML Model Inference", f"features_count={len(features)}")

        now = datetime.now()
        from_month = request_body.from_month or now.month
        from_year = request_body.from_year or now.year

        if request_body.from_year and request_body.from_year < now.year:
            _base_start = datetime(from_year, from_month, 1)
            _default_end = _base_start + pd.DateOffset(months=12)
        else:
            _default_end = now + pd.DateOffset(months=12)

        to_month = request_body.to_month or _default_end.month
        to_year = request_body.to_year or _default_end.year

        range_start = datetime(from_year, from_month, 1)
        range_end = (
            datetime(to_year, to_month, 1) + pd.DateOffset(months=1) - timedelta(days=1)
        )

        if range_end < range_start:
            raise PredictError("'To' date must be after 'From' date.", status_code=400)

        _log_phase(
            "R5a",
            "Date Range Resolved",
            f"from={from_year}-{from_month:02d} to={to_year}-{to_month:02d} "
            f"({int((range_end - range_start).days)} days)",
        )

        daily_dates = []
        curr = range_start
        while curr <= range_end:
            daily_dates.append(curr)
            curr += timedelta(days=1)

        inferred_brand = request_body.inferred_brand_override
        if not inferred_brand:
            inferred_brand = BrandMatcher.get_brand_id(request_body.branch_name)

        situational = {
            "is_logistics_strike": int(request_body.is_logistics_strike),
            "is_delivery_crackdown": int(request_body.is_delivery_crackdown),
        }

        base_days_since_open = (
            request_body.days_since_open
            if request_body.days_since_open is not None
            else 1000
        )
        anchor_date = None
        found_anchor = False

        if self.session_factory:
            with self.session_factory() as session:
                pc_norm = postcode.replace(" ", "").upper()
                req_brand_id = BrandMatcher.get_brand_id(request_body.branch_name)

                maturity_records = (
                    session.query(BranchMaturity)
                    .filter(
                        func.upper(func.replace(BranchMaturity.postcode, " ", ""))
                        == pc_norm
                    )
                    .all()
                )

                if req_brand_id != "Unknown":
                    for rec in maturity_records:
                        db_brand_id = BrandMatcher.get_brand_id(rec.branch_name)
                        if db_brand_id == req_brand_id:
                            base_days_since_open = rec.base_days_since_open
                            anchor_date = rec.last_known_date
                            found_anchor = True
                            logger.info(
                                "  [MATURITY] DB Anchor Hit (Brand Match): "
                                "'%s' matched '%s' at %s",
                                request_body.branch_name,
                                rec.branch_name,
                                postcode,
                            )
                            break

                if not found_anchor and request_body.branch_name:
                    for rec in maturity_records:
                        if (
                            rec.branch_name.strip().lower()
                            == request_body.branch_name.strip().lower()
                        ):
                            base_days_since_open = rec.base_days_since_open
                            anchor_date = rec.last_known_date
                            found_anchor = True
                            logger.info(
                                "  [MATURITY] DB Anchor Hit (Strict Name Match): "
                                "'%s' at %s",
                                request_body.branch_name,
                                postcode,
                            )
                            break

        logger.info(
            "  [PREDICT] brand=%s maturity_anchor=%s base_days=%s",
            inferred_brand,
            found_anchor,
            base_days_since_open,
        )

        pred_features = []
        for d in daily_dates:
            if anchor_date:
                delta_days = (d - anchor_date).days
                rolling_maturity = max(0, base_days_since_open + delta_days)
            else:
                delta_days = (d - range_start).days
                rolling_maturity = max(0, base_days_since_open + delta_days)

            f_day = features.copy()
            f_day.update(CalendarUtility.get_features_for_date(d, situational))
            f_day["Inferred_Brand"] = inferred_brand
            f_day["Days_Since_Open"] = rolling_maturity
            pred_features.append(f_day)

        raw_preds = self.model_service.predict(pred_features)

        daily_ts = []
        daily_pred_map = {}
        for d, p in zip(daily_dates, raw_preds):
            date_str = d.strftime("%Y-%m-%d")
            daily_ts.append(
                TimeSeriesPrediction(date=date_str, predicted_sales=round(p, 2))
            )
            daily_pred_map[date_str] = p

        weekly_ts = []
        curr_week_start = range_start - timedelta(days=range_start.weekday())
        while curr_week_start <= range_end:
            week_sum = 0
            for i in range(7):
                day = curr_week_start + timedelta(days=i)
                day_str = day.strftime("%Y-%m-%d")
                rate = daily_pred_map.get(day_str, raw_preds[0] if raw_preds else 0)
                week_sum += rate
            weekly_ts.append(
                TimeSeriesPrediction(
                    date=curr_week_start.strftime("%Y-%m-%d"),
                    predicted_sales=round(week_sum, 2),
                )
            )
            curr_week_start += timedelta(days=7)

        monthly_ts = []
        month_cursor = datetime(from_year, from_month, 1)
        end_of_range = datetime(to_year, to_month, 1)
        while month_cursor <= end_of_range:
            y, m = month_cursor.year, month_cursor.month
            month_sum = sum(
                p
                for d, p in zip(daily_dates, raw_preds)
                if d.year == y and d.month == m
            )
            _, days_in_month = calendar.monthrange(y, m)
            days_predicted = sum(1 for d in daily_dates if d.year == y and d.month == m)
            if days_predicted > 0:
                month_total = (month_sum / days_predicted) * days_in_month
            else:
                month_total = 0
            monthly_ts.append(
                TimeSeriesPrediction(
                    date=month_cursor.strftime("%b %Y"),
                    predicted_sales=round(month_total, 2),
                )
            )
            month_cursor = (month_cursor + pd.DateOffset(months=1)).to_pydatetime()

        time_series = GranularTimeSeries(
            daily=daily_ts, weekly=weekly_ts, monthly=monthly_ts
        )

        logger.info(
            "  [PHASE R5] Inference complete -- monthly/weekly/daily generated\n"
            "  MONTHLY PREDICTIONS:\n%s",
            "\n".join(
                f"    {ts.date}: £{ts.predicted_sales:>10,.2f}" for ts in monthly_ts
            ),
        )

        logger.info(
            "\n"
            "╔══════════════════════════════════════════════════════════╗\n"
            "║  /predict  RESPONSE SENT                                 ║\n"
            "╚══════════════════════════════════════════════════════════╝\n"
            "  postcode=%s  predicted_sales=£%.2f (Month 1)\n",
            postcode,
            monthly_ts[0].predicted_sales,
        )

        return PredictResponse(
            postcode=postcode,
            source=source_type,
            predicted_sales=monthly_ts[0].predicted_sales,
            features=features,
            display_data=display_data,
            time_series=time_series,
            model_version=self.model_version,
        )
