from __future__ import annotations
from datetime import datetime, timedelta, time
from typing import List, Tuple, Dict
from zoneinfo import ZoneInfo
from django.db.models import Max
from .models import Store, PollStatus, BusinessHour
import pytz

UTC = ZoneInfo("UTC")

def get_now_utc() -> datetime:
    mx = PollStatus.objects.aggregate(m=Max("timestamp_utc"))["m"]
    return mx if mx else datetime.now(tz=UTC)

def analysis_windows(now_utc: datetime) -> Dict[str, Tuple[datetime, datetime]]:
    return {
        "last_hour": (now_utc - timedelta(hours=1), now_utc),
        "last_day":  (now_utc - timedelta(days=1),  now_utc),
        "last_week": (now_utc - timedelta(days=7),  now_utc),
    }

def local_business_intervals_utc(store: Store, start_utc: datetime, end_utc: datetime) -> List[Tuple[datetime, datetime]]:
    tz = ZoneInfo(store.timezone_str or "America/Chicago")
    start_local = start_utc.astimezone(tz)
    end_local = end_utc.astimezone(tz)

    bh_rows = list(store.business_hours.all())
    has_bh = len(bh_rows) > 0

    intervals: List[Tuple[datetime, datetime]] = []
    cur_date = start_local.date()
    last_date = end_local.date()

    while cur_date <= last_date:
        dow = cur_date.weekday()
        if has_bh:
            todays = [bh for bh in bh_rows if bh.day_of_week == dow]
            for bh in todays:
                s_local = datetime.combine(cur_date, bh.start_time_local, tzinfo=tz)
                e_local = datetime.combine(cur_date, bh.end_time_local, tzinfo=tz)
                if e_local <= s_local:  # overnight
                    e_local += timedelta(days=1)
                s_utc = s_local.astimezone(UTC)
                e_utc = e_local.astimezone(UTC)
                s = max(s_utc, start_utc)
                e = min(e_utc, end_utc)
                if s < e:
                    intervals.append((s, e))
        else:
            # default to 24/7 if no business hours
            s_local = datetime.combine(cur_date, time(0, 0), tzinfo=tz)
            e_local = s_local + timedelta(days=1)
            s_utc = s_local.astimezone(UTC)
            e_utc = e_local.astimezone(UTC)
            s = max(s_utc, start_utc)
            e = min(e_utc, end_utc)
            if s < e:
                intervals.append((s, e))
        cur_date += timedelta(days=1)

    # merge overlapping intervals
    intervals.sort()
    merged: List[Tuple[datetime, datetime]] = []
    for a, b in intervals:
        if not merged or a > merged[-1][1]:
            merged.append([a, b])
        else:
            merged[-1][1] = max(merged[-1][1], b)
    return [(a, b) for a, b in merged]

def integrate_status(store: Store, iv_start: datetime, iv_end: datetime) -> Tuple[float, float]:
    # fetch polls within the interval + one before
    polls = list(
        store.polls.filter(timestamp_utc__lte=iv_end)
        .order_by("timestamp_utc")
        .values_list("timestamp_utc", "status")
    )

    if not polls:
        return (0.0, (iv_end - iv_start).total_seconds())

    # ensure last_status is set
    last_status = None
    for ts, st in polls:
        if ts <= iv_start:
            last_status = st
        else:
            break
    if last_status is None:
        last_status = polls[0][1]  # default to first poll

    # build cuts
    cuts = [iv_start] + [ts for ts, _ in polls if iv_start < ts < iv_end] + [iv_end]
    cuts.sort()

    up = 0.0
    down = 0.0
    polls_at = {ts: st for ts, st in polls}

    for i in range(1, len(cuts)):
        seg_start, seg_end = cuts[i-1], cuts[i]
        if seg_start in polls_at and seg_start > iv_start:
            last_status = polls_at[seg_start]
        dur = (seg_end - seg_start).total_seconds()
        if last_status == "active":
            up += dur
        else:
            down += dur

    return up, down

def compute_report_rows() -> List[List]:
    now_utc = get_now_utc()
    wins = analysis_windows(now_utc)

    rows: List[List] = []
    for store in Store.objects.all().iterator():
        metrics = {}
        for key, (ws, we) in wins.items():
            ivs = local_business_intervals_utc(store, ws, we)
            if not ivs:
                # ensure at least one interval to prevent skipping
                ivs = [(ws, we)]
            up = down = 0.0
            for a, b in ivs:
                u, d = integrate_status(store, a, b)
                up += u; down += d
            if key == "last_hour":
                metrics["up_min_hour"] = round(up / 60.0, 2)
                metrics["down_min_hour"] = round(down / 60.0, 2)
            else:
                metrics[f"up_hr_{key}"] = round(up / 3600.0, 2)
                metrics[f"down_hr_{key}"] = round(down / 3600.0, 2)

        rows.append([
            store.id,
            metrics.get("up_min_hour", 0.0),
            metrics.get("up_hr_last_day", 0.0),
            metrics.get("up_hr_last_week", 0.0),
            metrics.get("down_min_hour", 0.0),
            metrics.get("down_hr_last_day", 0.0),
            metrics.get("down_hr_last_week", 0.0),
        ])
    return rows
