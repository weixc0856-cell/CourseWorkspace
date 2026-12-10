#!/usr/bin/env python3
"""Sync YouTube channel video metrics, 30s hook retention, traffic sources,
Reporting API CTR data, and generate an executive HTML dashboard + CSV.

Uses `config/youtube_client_secrets.json` with a dedicated read-only token
(`config/youtube_analytics_token.json`) so upload credentials remain untouched.

Modes:
  --check            Verify Data API v3, Analytics API v2, and Reporting API v1
  --setup-reporting  Create `channel_reach_basic_a1` bulk reporting job if missing
  (default)          Export channel metrics CSV and interactive HTML dashboard
                     to `<content_root>/runtime/analytics/`
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from resolve_paths import get_content_root, get_workspace_root  # noqa: E402

SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]
REPORT_TYPE_ID = "channel_reach_basic_a1"

# Duration-bucketed retention benchmarks (in %)
DURATION_BUCKETS = {
    "Short": {"label": "Shorts (<60s)", "pass": 55.0, "star": 75.0},
    "Explainer": {"label": "短讲 (1-5m)", "pass": 35.0, "star": 50.0},
    "Lesson": {"label": "标准课 (5-15m)", "pass": 22.0, "star": 35.0},
    "DeepDive": {"label": "长视频 (>15m)", "pass": 15.0, "star": 25.0},
}

TRAFFIC_SOURCE_MAP = {
    "YT_SEARCH": "搜索长尾",
    "SUBSCRIBER": "首页/订阅推荐",
    "RELATED_VIDEO": "相关视频推荐",
    "SHORTS": "Shorts 信息流",
    "EXT_URL": "外部引流",
    "YT_CHANNEL": "频道主页",
    "PLAYLIST": "播放列表",
    "NO_LINK_OTHER": "直接/其他",
}


def get_credentials(client_secrets: Path, token_file: Path):
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError as exc:
        raise RuntimeError(
            "Missing Google API packages. Run with uv:\n"
            "  uv run --with google-api-python-client --with google-auth-oauthlib "
            "--with google-auth-httplib2 python -u -X utf8 scripts/sync_youtube_analytics.py"
        ) from exc

    creds = None
    if token_file.is_file():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
    if not creds or not creds.valid:
        refreshed = False
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                refreshed = True
            except RefreshError as exc:
                print(f"[AUTH] Refresh token expired/revoked ({exc}); re-authenticating...", flush=True)
                creds = None
        if not refreshed:
            if not client_secrets.is_file():
                raise FileNotFoundError(
                    f"Missing OAuth client secrets: {client_secrets}"
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_secrets), SCOPES
            )
            print(
                "[AUTH] Starting local OAuth server for read-only Analytics/Reporting scopes...",
                flush=True,
            )
            creds = flow.run_local_server(port=0, open_browser=True)
        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


def parse_iso_duration(iso_str: str) -> int:
    if not iso_str:
        return 0
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", iso_str)
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mins = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mins * 60 + s


def format_duration(sec: int) -> str:
    if sec <= 0:
        return "0:00"
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def classify_bucket(sec: int) -> str:
    if sec < 62:
        return "Short"
    if sec <= 300:
        return "Explainer"
    if sec <= 900:
        return "Lesson"
    return "DeepDive"


def classify_series(title: str) -> str:
    t = title.lower()
    aero_kw = [
        "aerodynamic", "cfd", "star-ccm", "ansa", "drivaer", "wind tunnel",
        "kammback", "teardrop", "euler", "potential flow", "bernoulli",
        "continuity", "kinematics", "drag", "downforce", "空气动力学", "气动",
    ]
    ai_kw = [
        "nvidia", "jensen", "gpu", "cpu", "ai ", "llm", "cuda", "hbm",
        "transformer", "attention", "chip", "semiconductor", "gtc",
        "senate", "export control", "deepseek", "kv cache", "nvlink",
        "moe", "rope", "算力", "英伟达", "黄仁勋",
    ]
    if any(k in t for k in aero_kw):
        return "Aerodynamics"
    if any(k in t for k in ai_kw):
        return "AI & Hardware"
    return "Other"


def check_apis(youtube, yt_analytics, yt_reporting) -> int:
    from googleapiclient.errors import HttpError

    failures = 0
    try:
        ch = youtube.channels().list(part="snippet,statistics", mine=True).execute()
        items = ch.get("items", [])
        if items:
            item = items[0]
            title = item["snippet"]["title"]
            subs = item["statistics"].get("subscriberCount", "hidden")
            vids = item["statistics"].get("videoCount", "0")
            print(f"[OK] YouTube Data API v3: channel='{title}', videos={vids}, subscribers={subs}")
        else:
            print("[WARN] YouTube Data API v3: authorized, but no channel found.")
    except HttpError as exc:
        print(f"[FAIL] YouTube Data API v3: {exc}")
        failures += 1

    try:
        end_d = dt.date.today()
        start_d = end_d - dt.timedelta(days=28)
        res = yt_analytics.reports().query(
            ids="channel==MINE",
            startDate=start_d.isoformat(),
            endDate=end_d.isoformat(),
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage",
        ).execute()
        rows = res.get("rows", [])
        if rows:
            views, mins, avd, avp = rows[0]
            print(
                f"[OK] YouTube Analytics API v2 (last 28d): views={views}, "
                f"watch_mins={mins}, AVD={avd}s, AVP={round(float(avp), 2)}%"
            )
        else:
            print("[OK] YouTube Analytics API v2: reachable (0 rows in last 28d).")
    except HttpError as exc:
        print(f"[FAIL] YouTube Analytics API v2: {exc}")
        failures += 1

    try:
        rtypes = yt_reporting.reportTypes().list().execute().get("reportTypes", [])
        has_reach = any(rt.get("id") == REPORT_TYPE_ID for rt in rtypes)
        jobs = yt_reporting.jobs().list().execute().get("jobs", [])
        reach_jobs = [j for j in jobs if j.get("reportTypeId") == REPORT_TYPE_ID]
        print(
            f"[OK] YouTube Reporting API v1: {len(rtypes)} report types visible, "
            f"{REPORT_TYPE_ID} available={has_reach}, active_jobs={len(reach_jobs)}"
        )
    except HttpError as exc:
        print(f"[FAIL] YouTube Reporting API v1: {exc}")
        failures += 1

    return 1 if failures else 0


def setup_reporting_job(yt_reporting) -> int:
    jobs = yt_reporting.jobs().list().execute().get("jobs", [])
    existing = [j for j in jobs if j.get("reportTypeId") == REPORT_TYPE_ID]
    if existing:
        print(f"[SKIP] Reporting job already exists: id={existing[0]['id']} ({REPORT_TYPE_ID})")
        return 0
    created = yt_reporting.jobs().create(
        body={"reportTypeId": REPORT_TYPE_ID, "name": "CourseWorkspace Reach & CTR Daily"}
    ).execute()
    print(f"[OK] Created Reporting job: id={created['id']} ({REPORT_TYPE_ID})")
    print("     Note: First CSV batch (including past ~30 days) typically arrives in ~48 hours.")
    return 0


def fetch_all_videos(youtube) -> List[Dict[str, Any]]:
    ch_resp = youtube.channels().list(part="contentDetails", mine=True).execute()
    items = ch_resp.get("items", [])
    if not items:
        return []
    uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    video_ids: List[str] = []
    next_token = None
    while True:
        pl_resp = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_id,
            maxResults=50,
            pageToken=next_token,
        ).execute()
        for it in pl_resp.get("items", []):
            vid = it["contentDetails"].get("videoId")
            if vid:
                video_ids.append(vid)
        next_token = pl_resp.get("nextPageToken")
        if not next_token:
            break

    videos: List[Dict[str, Any]] = []
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i : i + 50]
        v_resp = youtube.videos().list(
            part="snippet,contentDetails,statistics,status",
            id=",".join(batch),
        ).execute()
        for v in v_resp.get("items", []):
            snip = v.get("snippet", {})
            stat = v.get("statistics", {})
            cdet = v.get("contentDetails", {})
            status = v.get("status", {})
            dur_sec = parse_iso_duration(cdet.get("duration", ""))
            bucket = classify_bucket(dur_sec)
            videos.append(
                {
                    "video_id": v["id"],
                    "title": snip.get("title", ""),
                    "published_at": snip.get("publishedAt", ""),
                    "privacy": status.get("privacyStatus", "public"),
                    "duration_sec": dur_sec,
                    "duration_fmt": format_duration(dur_sec),
                    "format_type": "Short" if bucket == "Short" else "Long",
                    "bucket": bucket,
                    "series": classify_series(snip.get("title", "")),
                    "views": int(stat.get("viewCount", 0)),
                    "likes": int(stat.get("likeCount", 0)),
                    "comments": int(stat.get("commentCount", 0)),
                }
            )
    return videos


def fetch_analytics_window(yt_analytics, videos: List[Dict[str, Any]], days: int) -> None:
    from googleapiclient.errors import HttpError

    end_date = dt.date.today()
    start_date = end_date - dt.timedelta(days=days)
    s_str = start_date.isoformat()
    e_str = end_date.isoformat()

    # 1. Core video metrics (paginated via startIndex)
    metrics_by_vid: Dict[str, Dict[str, Any]] = {}
    start_idx = 1
    page_size = 200
    while True:
        resp = yt_analytics.reports().query(
            ids="channel==MINE",
            startDate=s_str,
            endDate=e_str,
            metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained",
            dimensions="video",
            maxResults=page_size,
            startIndex=start_idx,
            sort="-views",
        ).execute()
        rows = resp.get("rows", [])
        for row in rows:
            vid, views, mins, avd, avp, subs = row
            metrics_by_vid[vid] = {
                "views_window": int(views),
                "watch_mins": round(float(mins), 1),
                "avg_view_duration_sec": round(float(avd), 1),
                "avg_view_pct": round(float(avp), 2),
                "subs_gained": int(subs),
            }
        if len(rows) < page_size:
            break
        start_idx += page_size

    # 2. Top traffic source per video (paginated via startIndex)
    traffic_by_vid: Dict[str, str] = {}
    try:
        vid_sources: Dict[str, List[tuple[str, int]]] = {}
        start_idx = 1
        page_size = 500
        while True:
            t_resp = yt_analytics.reports().query(
                ids="channel==MINE",
                startDate=s_str,
                endDate=e_str,
                metrics="views",
                dimensions="video,insightTrafficSourceType",
                maxResults=page_size,
                startIndex=start_idx,
                sort="-views",
            ).execute()
            t_rows = t_resp.get("rows", [])
            for vid, src, v_cnt in t_rows:
                vid_sources.setdefault(vid, []).append((src, int(v_cnt)))
            if len(t_rows) < page_size or start_idx >= 5000:
                break
            start_idx += page_size
        for vid, pairs in vid_sources.items():
            pairs.sort(key=lambda pair: pair[1], reverse=True)
            total_v = sum(c for _, c in pairs) or 1
            top_src, top_cnt = pairs[0]
            pct = round((top_cnt / total_v) * 100)
            label = TRAFFIC_SOURCE_MAP.get(top_src, top_src)
            traffic_by_vid[vid] = f"{label} ({pct}%)"
    except HttpError:
        pass

    # 3. Hook retention (30s for Long, 10s for Shorts), prioritized by highest views
    hook_by_vid: Dict[str, float] = {}
    eligible_vids = sorted(
        [v for v in videos if v["views"] >= 15 and v["duration_sec"] > 0],
        key=lambda v: v["views"],
        reverse=True,
    )
    for v in eligible_vids[:45]:
        vid = v["video_id"]
        target_sec = 10.0 if v["format_type"] == "Short" else 30.0
        target_ratio = min(0.95, target_sec / max(1, v["duration_sec"]))
        try:
            r_resp = yt_analytics.reports().query(
                ids="channel==MINE",
                startDate=s_str,
                endDate=e_str,
                metrics="audienceWatchRatio",
                dimensions="elapsedVideoTimeRatio",
                filters=f"video=={vid}",
            ).execute()
            curve = [(float(r[0]), float(r[1]) * 100.0) for r in r_resp.get("rows", [])]
            if curve:
                curve.sort(key=lambda x: x[0])
                closest = min(curve, key=lambda x: abs(x[0] - target_ratio))
                hook_by_vid[vid] = round(closest[1], 1)
        except HttpError:
            continue

    for v in videos:
        vid = v["video_id"]
        if vid in metrics_by_vid:
            v.update(metrics_by_vid[vid])
        v["top_traffic"] = traffic_by_vid.get(vid, "—")
        v["hook_30s_pct"] = hook_by_vid.get(vid)


def ensure_reporting_job_and_fetch_ctr(
    yt_reporting, cache_dir: Path, days: int = 90
) -> Dict[str, Dict[str, float]]:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaIoBaseDownload

    cutoff_date = (dt.date.today() - dt.timedelta(days=days)).strftime("%Y%m%d")
    # Deduplicate revised/backfill reports by (video_id, date) keeping latest createTime
    daily_by_vid_date: Dict[tuple[str, str], tuple[str, float, float]] = {}
    try:
        jobs_resp = yt_reporting.jobs().list().execute()
        jobs = jobs_resp.get("jobs", [])
        target_job = next(
            (j for j in jobs if j.get("reportTypeId") == REPORT_TYPE_ID), None
        )
        if not target_job:
            target_job = (
                yt_reporting.jobs()
                .create(
                    body={
                        "reportTypeId": REPORT_TYPE_ID,
                        "name": "CourseWorkspace Reach & CTR Daily",
                    }
                )
                .execute()
            )
            print(f"[Reporting] Created new job: {target_job.get('id')}")

        job_id = target_job["id"]
        reports: List[Dict[str, Any]] = []
        next_page = None
        while True:
            rep_resp = yt_reporting.jobs().reports().list(
                jobId=job_id, pageToken=next_page
            ).execute()
            reports.extend(rep_resp.get("reports", []))
            next_page = rep_resp.get("nextPageToken")
            if not next_page:
                break
        if not reports:
            return {}

        # Process oldest-to-newest so newer revised CSVs cleanly overwrite earlier ones.
        reports.sort(key=lambda r: r.get("createTime", ""))
        cache_dir.mkdir(parents=True, exist_ok=True)
        for rep in reports:
            rep_id = rep["id"]
            dl_url = rep.get("downloadUrl")
            if not dl_url:
                continue
            local_csv = cache_dir / f"reach_{rep_id}.csv"
            if not local_csv.is_file():
                req = yt_reporting.media().download(resourceName="")
                req.uri = dl_url
                buf = io.BytesIO()
                downloader = MediaIoBaseDownload(buf, req)
                done = False
                while not done:
                    _, done = downloader.next_chunk()
                tmp_csv = local_csv.with_suffix(".csv.tmp")
                tmp_csv.write_bytes(buf.getvalue())
                os.replace(tmp_csv, local_csv)

            created_ts = rep.get("createTime", "")
            with local_csv.open("r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    vid = (row.get("video_id") or "").strip()
                    if not vid:
                        continue
                    row_date = (row.get("date") or "").replace("-", "").strip()
                    if row_date and row_date < cutoff_date:
                        continue
                    imp = float(row.get("video_thumbnail_impressions") or 0)
                    ctr = float(row.get("video_thumbnail_impressions_ctr") or 0)
                    key = (vid, row_date or rep_id)
                    prev = daily_by_vid_date.get(key)
                    if prev is None or created_ts >= prev[0]:
                        daily_by_vid_date[key] = (created_ts, imp, imp * ctr)
    except HttpError as exc:
        print(f"[WARN] Skipping Reporting CSV merge: {exc}")
        return {}
    except Exception as exc:
        print(f"[WARN] Skipping Reporting CSV merge: {exc}")
        return {}

    agg: Dict[str, Dict[str, float]] = {}
    for (vid, _date), (_ts, imp, clicks) in daily_by_vid_date.items():
        entry = agg.setdefault(vid, {"impressions": 0.0, "clicks": 0.0})
        entry["impressions"] += imp
        entry["clicks"] += clicks

    result: Dict[str, Dict[str, float]] = {}
    for vid, d in agg.items():
        imp = int(round(d["impressions"]))
        ctr_pct = round((d["clicks"] / d["impressions"]) * 100.0, 2) if imp > 0 else 0.0
        result[vid] = {"impressions": imp, "ctr_pct": ctr_pct}
    return result


def diagnose_videos(videos: List[Dict[str, Any]]) -> None:
    now = dt.datetime.now(dt.timezone.utc)
    for v in videos:
        if v.get("privacy") == "private":
            v["diag_code"] = "draft"
            v["diag_label"] = "草稿待发布"
            v["diag_tone"] = "muted"
            v["diag_action"] = "确认封面与标题后发布"
            continue

        pub_str = v.get("published_at", "")
        age_hours = 999.0
        if pub_str:
            try:
                pub_dt = dt.datetime.fromisoformat(pub_str.replace("Z", "+00:00"))
                age_hours = (now - pub_dt).total_seconds() / 3600.0
            except ValueError:
                pass

        if age_hours < 72 and v.get("avg_view_pct") is None:
            v["diag_code"] = "pending"
            v["diag_label"] = "新片延迟 (<72h)"
            v["diag_tone"] = "info"
            v["diag_action"] = "等待 Analytics 首批统计归档"
            continue

        views = v.get("views", 0)
        avp = v.get("avg_view_pct")
        imp = v.get("impressions")
        ctr = v.get("ctr_pct")
        bucket = v.get("bucket", "Lesson")
        bench = DURATION_BUCKETS[bucket]

        # 1. Sample size guard: avoid false red alarms on low-view cold start videos
        if views < 30:
            v["diag_code"] = "cold_start"
            v["diag_label"] = "冷启动/样本不足 (<30)"
            v["diag_tone"] = "neutral"
            v["diag_action"] = "通过 Shorts 关联或社群导入首批种子流量"
            continue

        # 2. CTR bottleneck check (when impressions >= 200)
        if imp is not None and imp >= 200 and ctr is not None and ctr < 4.0:
            v["diag_code"] = "low_ctr"
            v["diag_label"] = f"封面点击偏低 ({ctr:.1f}%)"
            v["diag_tone"] = "warn"
            v["diag_action"] = "高曝光低点击：优先替换高对比封面与痛点标题"
            continue

        # 3. Bucketed retention check
        if avp is not None and avp < bench["pass"]:
            v["diag_code"] = "low_ret"
            v["diag_label"] = f"完播低于同档 ({avp:.1f}% < {bench['pass']:.0f}%)"
            v["diag_tone"] = "danger"
            v["diag_action"] = "复盘前 30 秒开场钩子，压缩铺垫废话"
            continue

        if avp is not None and avp >= bench["star"]:
            v["diag_code"] = "star"
            v["diag_label"] = f"标杆资产 ({avp:.1f}%)"
            v["diag_tone"] = "good"
            v["diag_action"] = "复用该选题切入角度与结构制作续集"
            continue

        if avp is None:
            v["diag_code"] = "no_window_data"
            v["diag_label"] = "窗口内无新增数据"
            v["diag_tone"] = "muted"
            v["diag_action"] = "所选时间窗内无足够播放样本，可拉长 --days 复查"
            continue

        v["diag_code"] = "normal"
        v["diag_label"] = "表现稳健"
        v["diag_tone"] = "neutral"
        v["diag_action"] = "持续观察长尾搜索表现"


def write_csv(videos: List[Dict[str, Any]], csv_path: Path) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "video_id", "title", "published_at", "privacy", "series", "format_type",
        "bucket", "duration_sec", "duration_fmt", "views", "avg_view_duration_sec",
        "avg_view_pct", "hook_30s_pct", "impressions", "ctr_pct", "subs_gained",
        "top_traffic", "diag_code", "diag_label", "diag_action",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(videos)


def write_html_dashboard(videos: List[Dict[str, Any]], days: int, html_path: Path) -> None:
    now_str = dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M")
    # Escape '<', '>', '&', and line separators so RAW_DATA can never break out of <script>
    payload = (
        json.dumps(videos, ensure_ascii=False)
        .replace("&", "\\u0026")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>YouTube 频道运营诊断看板 · CourseWorkspace</title>
  <style>
    :root[data-theme="light"] {{
      --bg: #f8fafc;
      --panel: #ffffff;
      --panel-2: #f1f5f9;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --accent: #2563eb;
      --good: #16a34a;
      --good-bg: #dcfce7;
      --warn: #d97706;
      --warn-bg: #fef3c7;
      --danger: #dc2626;
      --danger-bg: #fee2e2;
      --info: #0284c7;
      --info-bg: #e0f2fe;
      --neutral: #475569;
      --neutral-bg: #f1f5f9;
      --grid: #e2e8f0;
      --chart-bg: #ffffff;
    }}
    :root[data-theme="dark"] {{
      --bg: #0f1115;
      --panel: #171a21;
      --panel-2: #1e222b;
      --border: #2a303c;
      --text: #e6e9ef;
      --muted: #9aa4b2;
      --accent: #4f8cff;
      --good: #4ade80;
      --good-bg: rgba(34,197,94,0.16);
      --warn: #fbbf24;
      --warn-bg: rgba(245,158,11,0.16);
      --danger: #f87171;
      --danger-bg: rgba(239,68,68,0.16);
      --info: #38bdf8;
      --info-bg: rgba(56,189,248,0.16);
      --neutral: #cbd5e1;
      --neutral-bg: rgba(255,255,255,0.08);
      --grid: #232834;
      --chart-bg: #12151b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; padding: 24px;
      background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", "Microsoft YaHei", sans-serif;
      line-height: 1.5;
    }}
    .wrap {{ max-width: 1460px; margin: 0 auto; }}
    header {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
      gap: 12px; margin-bottom: 18px;
    }}
    h1 {{ margin: 0; font-size: 21px; font-weight: 700; letter-spacing: -0.01em; }}
    .sub {{ color: var(--muted); font-size: 13px; margin-top: 2px; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    .btn {{
      background: var(--panel); color: var(--text); border: 1px solid var(--border);
      border-radius: 6px; padding: 6px 12px; font-size: 12px; font-weight: 500; cursor: pointer;
    }}
    .btn:hover {{ border-color: var(--accent); }}
    .btn.active {{ background: var(--accent); border-color: var(--accent); color: #fff; }}
    .kpis {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 12px; margin-bottom: 18px;
    }}
    .kpi {{
      background: var(--panel); border: 1px solid var(--border);
      border-radius: 10px; padding: 14px 16px;
    }}
    .kpi .label {{ font-size: 12px; color: var(--muted); font-weight: 500; }}
    .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 4px; font-variant-numeric: tabular-nums; }}
    .kpi .hint {{ font-size: 12px; color: var(--muted); margin-top: 2px; }}

    .action-grid {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 12px; margin-bottom: 18px;
    }}
    .action-card {{
      background: var(--panel); border: 1px solid var(--border); border-left-width: 4px;
      border-radius: 8px; padding: 12px 14px;
    }}
    .action-card.warn {{ border-left-color: var(--warn); }}
    .action-card.danger {{ border-left-color: var(--danger); }}
    .action-card.good {{ border-left-color: var(--good); }}
    .action-tag {{ font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; }}
    .action-title {{ font-size: 13px; font-weight: 600; margin: 4px 0; }}
    .action-desc {{ font-size: 12px; color: var(--muted); }}

    .card {{
      background: var(--panel); border: 1px solid var(--border);
      border-radius: 10px; padding: 16px; margin-bottom: 18px;
    }}
    .card-head {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
      gap: 10px; margin-bottom: 12px;
    }}
    .card-title {{ font-size: 15px; font-weight: 600; }}
    input.search {{
      background: var(--panel); color: var(--text); border: 1px solid var(--border);
      border-radius: 6px; padding: 6px 10px; font-size: 12px; min-width: 240px;
    }}
    svg#scatter {{ width: 100%; height: 340px; display: block; background: var(--chart-bg); border: 1px solid var(--border); border-radius: 8px; }}
    #tooltip {{
      position: fixed; pointer-events: none; display: none; z-index: 50;
      background: var(--panel); color: var(--text); border: 1px solid var(--border);
      border-radius: 8px; padding: 10px 12px; font-size: 12px; max-width: 360px;
      box-shadow: 0 10px 28px rgba(0,0,0,0.18);
    }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{ padding: 10px 8px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: middle; }}
    th {{
      color: var(--muted); font-weight: 600; font-size: 12px; cursor: pointer;
      user-select: none; white-space: nowrap; background: var(--panel-2);
    }}
    th:hover {{ color: var(--text); }}
    tr:hover td {{ background: var(--panel-2); }}
    .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
    .bar-wrap {{ display: inline-flex; align-items: center; gap: 6px; justify-content: flex-end; }}
    .bar-bg {{ width: 46px; height: 6px; background: var(--border); border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; border-radius: 999px; }}
    .badge {{
      display: inline-block; padding: 2px 8px; border-radius: 999px;
      font-size: 11px; font-weight: 600; white-space: nowrap;
    }}
    .tone-good {{ background: var(--good-bg); color: var(--good); }}
    .tone-warn {{ background: var(--warn-bg); color: var(--warn); }}
    .tone-danger {{ background: var(--danger-bg); color: var(--danger); }}
    .tone-info {{ background: var(--info-bg); color: var(--info); }}
    .tone-muted, .tone-neutral {{ background: var(--neutral-bg); color: var(--neutral); }}
    a.vid-link {{ color: var(--text); text-decoration: none; font-weight: 500; }}
    a.vid-link:hover {{ color: var(--accent); text-decoration: underline; }}
    .tag-pill {{
      font-size: 11px; padding: 2px 6px; border-radius: 4px;
      background: var(--panel-2); color: var(--muted); border: 1px solid var(--border); white-space: nowrap;
    }}
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>YouTube 频道运营诊断看板</h1>
      <div class="sub">统计窗口：近 {days} 天 · 更新时间：{now_str} · 分时长分桶评估（过滤 &lt;30 播放冷启动噪声）</div>
    </div>
    <div class="controls" id="filter-bar">
      <button class="btn active" data-filter="all">全部 ({len(videos)})</button>
      <button class="btn" data-filter="Long">长视频</button>
      <button class="btn" data-filter="Short">Shorts</button>
      <button class="btn" data-filter="Aerodynamics">汽车空气动力学</button>
      <button class="btn" data-filter="AI & Hardware">AI 与算力</button>
      <button class="btn" data-filter="action">仅看需优化</button>
      <button class="btn" id="theme-toggle" title="切换浅色/深色主题">🌗 切换主题</button>
    </div>
  </header>

  <section class="kpis" id="kpi-grid"></section>
  <section class="action-grid" id="action-grid"></section>

  <section class="card">
    <div class="card-head">
      <div class="card-title">四象限诊断矩阵（点击任意散点直达 YouTube Studio 编辑页）</div>
      <div class="controls">
        <button class="btn active" id="mode-avp">X: 播放量 / Y: 完播率 (AVP%)</button>
        <button class="btn" id="mode-ctr">X: 展示量 / Y: 封面 CTR%</button>
      </div>
    </div>
    <svg id="scatter" viewBox="0 0 1000 340" preserveAspectRatio="none"></svg>
    <div class="sub" id="chart-note" style="margin-top:8px;"></div>
  </section>

  <section class="card">
    <div class="card-head">
      <div class="card-title">视频明细表（点击表头排序）</div>
      <div class="controls">
        <input class="search" id="search-box" type="text" placeholder="搜索标题 / 诊断结论 / 流量来源..." />
      </div>
    </div>
    <div style="overflow-x:auto;">
      <table>
        <thead>
          <tr>
            <th data-sort="title">视频标题</th>
            <th data-sort="series">专题</th>
            <th data-sort="published_at">发布</th>
            <th data-sort="duration_sec" class="num">时长</th>
            <th data-sort="views" class="num">总播放</th>
            <th data-sort="hook_30s_pct" class="num" title="长视频取30秒留存，Shorts取10秒留存">开场留存(30s/10s)</th>
            <th data-sort="avg_view_pct" class="num">完播率</th>
            <th data-sort="impressions" class="num">展示量</th>
            <th data-sort="ctr_pct" class="num">CTR%</th>
            <th data-sort="top_traffic">主流量源</th>
            <th data-sort="subs_gained" class="num">涨粉</th>
            <th data-sort="diag_label">分级诊断</th>
          </tr>
        </thead>
        <tbody id="table-body"></tbody>
      </table>
    </div>
  </section>
</div>
<div id="tooltip"></div>

<script>
const RAW_DATA = {payload};
function esc(v) {{
  return String(v ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}}
let currentFilter = 'all';
let searchTerm = '';
let sortKey = 'published_at';
let sortDesc = true;
let chartMode = 'avp';

function matchesFilter(r) {{
  if (currentFilter === 'Long' || currentFilter === 'Short') {{
    if (r.format_type !== currentFilter) return false;
  }} else if (currentFilter === 'Aerodynamics' || currentFilter === 'AI & Hardware') {{
    if (r.series !== currentFilter) return false;
  }} else if (currentFilter === 'action') {{
    if (r.diag_code !== 'low_ctr' && r.diag_code !== 'low_ret') return false;
  }}
  if (searchTerm) {{
    const q = searchTerm.toLowerCase();
    const hay = `${{r.title}} ${{r.video_id}} ${{r.diag_label}} ${{r.series}} ${{r.top_traffic}}`.toLowerCase();
    if (!hay.includes(q)) return false;
  }}
  return true;
}}

function renderKPIs(rows) {{
  const totalViews = rows.reduce((s, r) => s + (r.views || 0), 0);
  const totalSubs = rows.reduce((s, r) => s + (r.subs_gained || 0), 0);
  const validLongs = rows.filter(r => r.format_type === 'Long' && r.views >= 30 && r.avg_view_pct != null);
  const validShorts = rows.filter(r => r.format_type === 'Short' && r.views >= 30 && r.avg_view_pct != null);
  const avgLongAvp = validLongs.length ? (validLongs.reduce((s, r) => s + r.avg_view_pct, 0) / validLongs.length).toFixed(1) + '%' : '—';
  const avgShortAvp = validShorts.length ? (validShorts.reduce((s, r) => s + r.avg_view_pct, 0) / validShorts.length).toFixed(1) + '%' : '—';
  const watchHours = (rows.reduce((s, r) => s + (r.watch_mins || 0), 0) / 60).toFixed(1);
  const needsAction = rows.filter(r => r.diag_code === 'low_ctr' || r.diag_code === 'low_ret').length;

  const cards = [
    {{ label: '筛选视频数', val: rows.length, hint: `长视频 ${{rows.filter(r => r.format_type === 'Long').length}} · Shorts ${{rows.filter(r => r.format_type === 'Short').length}}` }},
    {{ label: '累计播放量', val: totalViews.toLocaleString(), hint: `近{days}天观看 ${{watchHours}} 小时` }},
    {{ label: '有效长视频均完播', val: avgLongAvp, hint: `仅统计 ≥30 播放样本 (${{validLongs.length}}条)` }},
    {{ label: '有效 Shorts 均完播', val: avgShortAvp, hint: `仅统计 ≥30 播放样本 (${{validShorts.length}}条)` }},
    {{ label: '近{days}天净涨粉', val: '+' + totalSubs, hint: '来自 Analytics API' }},
    {{ label: '高优待优化项', val: needsAction, hint: '已剔除冷启动噪声' }},
  ];
  document.getElementById('kpi-grid').innerHTML = cards.map(c => `
    <div class="kpi">
      <div class="label">${{c.label}}</div>
      <div class="val">${{c.val}}</div>
      <div class="hint">${{c.hint}}</div>
    </div>
  `).join('');
}}

function renderActionQueue(rows) {{
  const box = document.getElementById('action-grid');
  const cards = [];

  const lowCtr = [...rows].filter(r => r.diag_code === 'low_ctr').sort((a, b) => (b.impressions || 0) - (a.impressions || 0))[0];
  if (lowCtr) {{
    cards.push({{
      cls: 'warn', tag: '动作 1 · 封面/标题抢救（高曝光低点击）', color: 'var(--warn)',
      title: lowCtr.title, vid: lowCtr.video_id,
      desc: `展示 ${{lowCtr.impressions}} 次但 CTR 仅 ${{lowCtr.ctr_pct}}% → 建议去 Studio 换高对比大字封面`
    }});
  }}

  const lowRet = [...rows].filter(r => r.diag_code === 'low_ret').sort((a, b) => (b.views || 0) - (a.views || 0))[0];
  if (lowRet) {{
    cards.push({{
      cls: 'danger', tag: '动作 2 · 开场脚本复盘（有流量但留存低）', color: 'var(--danger)',
      title: lowRet.title, vid: lowRet.video_id,
      desc: `播放 ${{lowRet.views}} 次，完播 ${{lowRet.avg_view_pct}}%${{lowRet.hook_30s_pct != null ? `（30s留存 ${{lowRet.hook_30s_pct}}%）` : ''}} → 下一期需压缩前 30 秒铺垫`
    }});
  }}

  const star = [...rows].filter(r => r.diag_code === 'star').sort((a, b) => (b.avg_view_pct || 0) - (a.avg_view_pct || 0))[0];
  if (star) {{
    cards.push({{
      cls: 'good', tag: '动作 3 · 标杆资产复用（高完播公式）', color: 'var(--good)',
      title: star.title, vid: star.video_id,
      desc: `完播高达 ${{star.avg_view_pct}}%（播放 ${{star.views}} 次，主来源：${{star.top_traffic}}）→ 建议围绕同机制做系列衍生`
    }});
  }}

  box.innerHTML = cards.map(c => `
    <div class="action-card ${{esc(c.cls)}}">
      <div class="action-tag" style="color:${{esc(c.color)}}">${{esc(c.tag)}}</div>
      <div class="action-title"><a class="vid-link" href="https://studio.youtube.com/video/${{encodeURIComponent(c.vid || '')}}/edit" target="_blank" rel="noopener">${{esc(c.title)}}</a></div>
      <div class="action-desc">${{esc(c.desc)}}</div>
    </div>
  `).join('');
}}

function toneColor(tone) {{
  const dark = document.documentElement.getAttribute('data-theme') === 'dark';
  return {{
    good: dark ? '#4ade80' : '#16a34a',
    warn: dark ? '#fbbf24' : '#d97706',
    danger: dark ? '#f87171' : '#dc2626',
    info: dark ? '#38bdf8' : '#0284c7',
    muted: '#94a3b8',
    neutral: '#64748b'
  }}[tone] || '#64748b';
}}

function renderScatter(rows) {{
  const svg = document.getElementById('scatter');
  const note = document.getElementById('chart-note');
  const tip = document.getElementById('tooltip');
  const gridCol = getComputedStyle(document.documentElement).getPropertyValue('--grid').trim();

  let pts = [];
  if (chartMode === 'avp') {{
    pts = rows.filter(r => r.avg_view_pct != null && r.views >= 5);
    note.textContent = `当前绘制 ${{pts.length}} 个视频（X 轴为对数刻度，虚线为标准课程 22% 完播参考线；悬停查看详情，点击跳转 Studio）。`;
  }} else {{
    pts = rows.filter(r => r.impressions != null && r.ctr_pct != null);
    note.textContent = pts.length
      ? `当前绘制 ${{pts.length}} 个含展示量与 CTR 视频（水平虚线为 CTR 4% 警戒线）。`
      : 'Reporting API 批量报表约在任务创建 48 小时后交付首批每日 CTR 数据，届时重新运行同步脚本即可点亮此视图。';
  }}

  const W = 1000, H = 340, pad = {{ l: 58, r: 28, t: 22, b: 40 }};
  if (!pts.length) {{
    svg.innerHTML = `<text x="500" y="170" text-anchor="middle" fill="#64748b" font-size="14">暂无可绘制数据点</text>`;
    return;
  }}

  const xVals = pts.map(p => chartMode === 'avp' ? Math.max(1, p.views || 1) : Math.max(1, p.impressions || 1));
  const yVals = pts.map(p => chartMode === 'avp' ? p.avg_view_pct : p.ctr_pct);
  const maxX = Math.max(...xVals, 100);
  const maxY = Math.max(...yVals, chartMode === 'avp' ? 75 : 10);

  const logMax = Math.log10(maxX * 1.2);
  const sx = v => pad.l + (Math.log10(Math.max(1, v)) / logMax) * (W - pad.l - pad.r);
  const sy = v => H - pad.b - (v / maxY) * (H - pad.t - pad.b);

  let html = '';
  for (let i = 0; i <= 4; i++) {{
    const yv = (maxY / 4) * i;
    const yy = sy(yv);
    html += `<line x1="${{pad.l}}" y1="${{yy}}" x2="${{W - pad.r}}" y2="${{yy}}" stroke="${{gridCol}}" stroke-dasharray="3 3"/>`;
    html += `<text x="${{pad.l - 8}}" y="${{yy + 4}}" text-anchor="end" fill="#64748b" font-size="11">${{yv.toFixed(0)}}%</text>`;
  }}
  [10, 100, 1000, 10000, 100000].forEach(tick => {{
    if (tick <= maxX * 1.1) {{
      const xx = sx(tick);
      html += `<line x1="${{xx}}" y1="${{pad.t}}" x2="${{xx}}" y2="${{H - pad.b}}" stroke="${{gridCol}}" stroke-dasharray="3 3"/>`;
      html += `<text x="${{xx}}" y="${{H - pad.b + 16}}" text-anchor="middle" fill="#64748b" font-size="11">${{tick.toLocaleString()}}</text>`;
    }}
  }});

  const refY = chartMode === 'avp' ? 22 : 4;
  if (refY <= maxY) {{
    const ry = sy(refY);
    html += `<line x1="${{pad.l}}" y1="${{ry}}" x2="${{W - pad.r}}" y2="${{ry}}" stroke="#d97706" stroke-opacity="0.65" stroke-dasharray="5 4"/>`;
    html += `<text x="${{W - pad.r}}" y="${{ry - 5}}" text-anchor="end" fill="#d97706" font-size="11">基准线 ${{refY}}%</text>`;
  }}

  html += `<text x="${{W / 2}}" y="${{H - 6}}" text-anchor="middle" fill="#64748b" font-size="12">${{chartMode === 'avp' ? '总播放量（对数刻度）' : '总展示量（对数刻度）'}}</text>`;

  pts.forEach((p, idx) => {{
    const xv = chartMode === 'avp' ? Math.max(1, p.views || 1) : Math.max(1, p.impressions || 1);
    const yv = chartMode === 'avp' ? p.avg_view_pct : p.ctr_pct;
    const cx = sx(xv).toFixed(1);
    const cy = sy(yv).toFixed(1);
    const r = p.format_type === 'Long' ? 7 : 5;
    const col = toneColor(p.diag_tone);
    html += `<circle class="pt" data-idx="${{idx}}" cx="${{cx}}" cy="${{cy}}" r="${{r}}" fill="${{col}}" fill-opacity="0.88" stroke="#ffffff" stroke-width="1.5" style="cursor:pointer;"/>`;
  }});

  svg.innerHTML = html;
  svg.querySelectorAll('.pt').forEach(el => {{
    const p = pts[Number(el.dataset.idx)];
    el.addEventListener('mouseenter', e => {{
      tip.style.display = 'block';
      const hookLabel = p.format_type === 'Short' ? '10s留存' : '30s留存';
      tip.innerHTML = `
        <div style="font-weight:700;margin-bottom:4px;">${{esc(p.title)}}</div>
        <div>形态：${{esc(p.format_type)}} · 时长：${{esc(p.duration_fmt)}} · 主来源：${{esc(p.top_traffic)}}</div>
        <div>播放：${{(p.views || 0).toLocaleString()}} · ${{hookLabel}}：${{p.hook_30s_pct != null ? p.hook_30s_pct + '%' : '—'}} · 完播：${{p.avg_view_pct != null ? p.avg_view_pct + '%' : '—'}}</div>
        <div>展示：${{p.impressions ?? '—'}} · CTR：${{p.ctr_pct != null ? p.ctr_pct + '%' : '—'}} · 涨粉：+${{p.subs_gained || 0}}</div>
        <div style="margin-top:4px;font-weight:600;color:${{toneColor(p.diag_tone)}}">${{esc(p.diag_label)}}：${{esc(p.diag_action)}}</div>
      `;
    }});
    el.addEventListener('mousemove', e => {{
      tip.style.left = (e.clientX + 14) + 'px';
      tip.style.top = (e.clientY + 14) + 'px';
    }});
    el.addEventListener('mouseleave', () => {{ tip.style.display = 'none'; }});
    el.addEventListener('click', () => {{
      window.open(`https://studio.youtube.com/video/${{p.video_id}}/edit`, '_blank');
    }});
  }});
}}

function sparkCell(val, maxVal, color) {{
  if (val == null) return '—';
  const pct = Math.min(100, Math.max(0, (val / maxVal) * 100)).toFixed(0);
  return `<div class="bar-wrap"><span>${{val.toFixed(1)}}%</span><div class="bar-bg"><div class="bar-fill" style="width:${{pct}}%;background:${{color}}"></div></div></div>`;
}}

function renderTable(rows) {{
  const sorted = [...rows].sort((a, b) => {{
    const va = a[sortKey], vb = b[sortKey];
    if (va == null && vb == null) return 0;
    if (va == null) return 1;
    if (vb == null) return -1;
    if (typeof va === 'string' || typeof vb === 'string') {{
      return sortDesc ? String(vb).localeCompare(String(va)) : String(va).localeCompare(String(vb));
    }}
    return sortDesc ? vb - va : va - vb;
  }});

  document.getElementById('table-body').innerHTML = sorted.map(r => `
    <tr>
      <td><a class="vid-link" href="https://studio.youtube.com/video/${{encodeURIComponent(r.video_id || '')}}/edit" target="_blank" rel="noopener">${{esc(r.title)}}</a></td>
      <td><span class="tag-pill">${{esc(r.series)}}</span></td>
      <td style="white-space:nowrap;color:var(--muted);">${{esc((r.published_at || '').slice(5, 10))}}</td>
      <td class="num">${{esc(r.duration_fmt)}}</td>
      <td class="num" style="font-weight:600;">${{(r.views || 0).toLocaleString()}}</td>
      <td class="num">${{sparkCell(r.hook_30s_pct, 100, '#0284c7')}}</td>
      <td class="num">${{sparkCell(r.avg_view_pct, 80, toneColor(r.diag_tone))}}</td>
      <td class="num">${{r.impressions != null ? r.impressions.toLocaleString() : '—'}}</td>
      <td class="num">${{sparkCell(r.ctr_pct, 12, '#d97706')}}</td>
      <td style="white-space:nowrap;font-size:12px;color:var(--muted);">${{esc(r.top_traffic || '—')}}</td>
      <td class="num">${{r.subs_gained != null ? '+' + r.subs_gained : '—'}}</td>
      <td><span class="badge tone-${{esc(r.diag_tone)}}" title="${{esc(r.diag_action)}}">${{esc(r.diag_label)}}</span></td>
    </tr>
  `).join('');
}}

function update() {{
  const rows = RAW_DATA.filter(matchesFilter);
  renderKPIs(rows);
  renderActionQueue(rows);
  renderScatter(rows);
  renderTable(rows);
}}

document.getElementById('filter-bar').addEventListener('click', e => {{
  const btn = e.target.closest('button[data-filter]');
  if (!btn) return;
  document.querySelectorAll('#filter-bar .btn[data-filter]').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  currentFilter = btn.dataset.filter;
  update();
}});

document.getElementById('theme-toggle').addEventListener('click', () => {{
  const root = document.documentElement;
  const next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
  root.setAttribute('data-theme', next);
  renderScatter(RAW_DATA.filter(matchesFilter));
}});

document.getElementById('search-box').addEventListener('input', e => {{
  searchTerm = e.target.value.trim();
  update();
}});

document.getElementById('mode-avp').addEventListener('click', () => {{
  chartMode = 'avp';
  document.getElementById('mode-avp').classList.add('active');
  document.getElementById('mode-ctr').classList.remove('active');
  update();
}});

document.getElementById('mode-ctr').addEventListener('click', () => {{
  chartMode = 'ctr';
  document.getElementById('mode-ctr').classList.add('active');
  document.getElementById('mode-avp').classList.remove('active');
  update();
}});

document.querySelectorAll('th[data-sort]').forEach(th => {{
  th.addEventListener('click', () => {{
    const k = th.dataset.sort;
    if (sortKey === k) sortDesc = !sortDesc;
    else {{ sortKey = k; sortDesc = true; }}
    update();
  }});
}});

update();
</script>
</body>
</html>
"""
    html_path.parent.mkdir(parents=True, exist_ok=True)
    html_path.write_text(html, encoding="utf-8")


def main(argv: Optional[List[str]] = None) -> int:
    workspace = get_workspace_root()
    default_secrets = Path(
        os.environ.get("YOUTUBE_CLIENT_SECRETS", workspace / "config" / "youtube_client_secrets.json")
    )
    default_token = Path(
        os.environ.get("YOUTUBE_ANALYTICS_TOKEN_FILE", workspace / "config" / "youtube_analytics_token.json")
    )
    default_out_dir = get_content_root(workspace) / "runtime" / "analytics"

    parser = argparse.ArgumentParser(description="Sync YouTube analytics & build dashboard")
    parser.add_argument("--out-dir", type=Path, default=default_out_dir)
    parser.add_argument("--days", type=int, default=90, help="Lookback window in days (default: 90)")
    parser.add_argument("--check", action="store_true", help="Verify Data, Analytics, and Reporting APIs")
    parser.add_argument("--setup-reporting", action="store_true", help="Create channel_reach_basic_a1 Reporting job")
    parser.add_argument("--client-secrets", type=Path, default=default_secrets)
    parser.add_argument("--token-file", type=Path, default=default_token)
    args = parser.parse_args(argv)

    creds = get_credentials(args.client_secrets, args.token_file)
    from googleapiclient.discovery import build

    youtube = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)
    yt_reporting = build("youtubereporting", "v1", credentials=creds)

    if args.check:
        return check_apis(youtube, yt_analytics, yt_reporting)
    if args.setup_reporting:
        return setup_reporting_job(yt_reporting)

    print("[1/4] Fetching channel video catalog...")
    videos = fetch_all_videos(youtube)
    print(f"      Found {len(videos)} videos.")

    print(f"[2/4] Querying {args.days}-day Analytics, hook retention & traffic sources...")
    fetch_analytics_window(yt_analytics, videos, args.days)

    print("[3/4] Checking Reporting API reach/CTR reports...")
    ctr_map = ensure_reporting_job_and_fetch_ctr(
        yt_reporting, args.out_dir / "reach_reports", days=args.days
    )
    for v in videos:
        if v["video_id"] in ctr_map:
            v.update(ctr_map[v["video_id"]])

    print("[4/4] Running duration-bucketed diagnostics & exporting CSV + HTML...")
    diagnose_videos(videos)
    csv_path = args.out_dir / "youtube_analytics_master.csv"
    html_path = args.out_dir / "analytics_dashboard.html"
    write_csv(videos, csv_path)
    write_html_dashboard(videos, args.days, html_path)

    print(f"Done!\n  CSV : {csv_path}\n  HTML: {html_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
