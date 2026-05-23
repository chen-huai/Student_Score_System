"""
report-service 核心：通过内部 HTTP 调用聚合 score-service 数据，生成图表数据结构。
使用 Redis 缓存报表结果（TTL 5分钟），避免重复计算。
"""
from collections import defaultdict
from statistics import mean, median
from typing import Any

import httpx

from app.core.config import settings
from app.core.cache import cache_get, cache_set

INTERNAL_HEADERS = {"x-internal-key": settings.INTERNAL_API_KEY}
CACHE_TTL = 300  # 5分钟


async def _fetch_scores(params: dict) -> list[dict]:
    """从 score-service 内部接口获取成绩列表"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{settings.SCORE_SERVICE_URL}/scores/internal",
            params=params,
            headers=INTERNAL_HEADERS,
            timeout=10.0,
        )
    resp.raise_for_status()
    return resp.json().get("items", [])


# ===== 学生个人报表 =====

async def get_student_report(student_id: str, semester_id: str | None) -> dict[str, Any]:
    cache_key = f"report:student:{student_id}:{semester_id or 'all'}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    params: dict = {"student_id": student_id, "page_size": 500}
    if semester_id:
        params["semester_id"] = semester_id
    scores = await _fetch_scores(params)

    subject_map: dict[str, dict] = {}
    rank_trend: list[dict] = []

    for s in scores:
        sid = s["subject_id"]
        subject_name = s.get("subject", {}).get("name", sid)
        sem = s.get("semester", {})
        sem_label = f"{sem.get('year', '')}年{sem.get('term', '')}学期"
        exam_date = s.get("exam_date") or ""
        exam_type = s.get("exam_type") or ""

        if sid not in subject_map:
            subject_map[sid] = {"name": subject_name, "data": [], "records": []}
        subject_map[sid]["data"].append({"semester": sem_label, "score": float(s["score"])})
        subject_map[sid]["records"].append({
            "date": exam_date,
            "exam_type": exam_type,
            "score": float(s["score"]),
            "semester": sem_label,
        })

        if s.get("rank_in_class"):
            rank_trend.append({"semester": sem_label, "rank": s["rank_in_class"]})

    line_chart = [
        {"subject": v["name"], "data": sorted(v["data"], key=lambda x: x["semester"])}
        for v in subject_map.values()
    ]
    avg_scores = [
        {"subject": v["name"], "avg": round(mean(d["score"] for d in v["data"]), 1)}
        for v in subject_map.values()
    ]
    radar = [
        {"subject": v["name"], "score": sorted(v["data"], key=lambda x: x["semester"])[-1]["score"]}
        for v in subject_map.values()
        if v["data"]
    ]
    subject_details = [
        {
            "subject": v["name"],
            "records": sorted(v["records"], key=lambda x: x["date"] or ""),
        }
        for v in subject_map.values()
    ]

    result = {
        "line_chart": line_chart,
        "avg_scores": avg_scores,
        "rank_trend": sorted(rank_trend, key=lambda x: x["semester"]),
        "subject_radar": radar,
        "subject_details": subject_details,
    }
    await cache_set(cache_key, result, CACHE_TTL)
    return result


# ===== 班级报表 =====

async def get_class_report(class_id: str, semester_id: str | None) -> dict[str, Any]:
    cache_key = f"report:class:{class_id}:{semester_id or 'all'}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    params: dict = {"class_id": class_id, "page_size": 1000}
    if semester_id:
        params["semester_id"] = semester_id
    scores = await _fetch_scores(params)

    subject_scores: dict[str, list[float]] = defaultdict(list)
    student_totals: dict[str, float] = defaultdict(float)

    for s in scores:
        subject_name = s.get("subject", {}).get("name", s["subject_id"])
        subject_scores[subject_name].append(float(s["score"]))
        student_totals[s["student_id"]] += float(s["score"])

    subject_avg = [
        {
            "subject": name,
            "avg": round(mean(vals), 1),
            "max": max(vals),
            "min": min(vals),
            "median": round(median(vals), 1),
        }
        for name, vals in subject_scores.items()
    ]

    all_totals = list(student_totals.values())
    distribution = _calc_distribution(all_totals)

    student_ranking = sorted(
        [{"student_id": k, "total": round(v, 1)} for k, v in student_totals.items()],
        key=lambda x: x["total"],
        reverse=True,
    )
    for i, item in enumerate(student_ranking, start=1):
        item["rank"] = i

    result = {
        "subject_avg": subject_avg,
        "score_distribution": distribution,
        "student_ranking": student_ranking,
    }
    await cache_set(cache_key, result, CACHE_TTL)
    return result


def _calc_distribution(scores: list[float]) -> list[dict]:
    if not scores:
        return []
    max_score = max(scores)
    full = 100 if max_score <= 100 else 150
    segments = [
        (f"90-{full}", full * 0.9, full + 1),
        ("75-89", full * 0.75, full * 0.9),
        ("60-74", full * 0.6, full * 0.75),
        ("0-59", 0, full * 0.6),
    ]
    return [{"range": label, "count": sum(1 for s in scores if low <= s < high)}
            for label, low, high in segments]
