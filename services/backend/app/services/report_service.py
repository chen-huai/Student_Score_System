"""
报表服务：直接查询数据库聚合成绩数据，生成图表数据结构。
使用 Redis 缓存报表结果（TTL 5分钟），避免重复计算。
"""
import uuid
from collections import defaultdict
from datetime import date
from statistics import mean, median
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.cache import cache_get, cache_set
from app.models.score import Score

CACHE_TTL = 300  # 5分钟

GRADE_LABELS = {
    1: "一年级", 2: "二年级", 3: "三年级", 4: "四年级", 5: "五年级", 6: "六年级",
    7: "初一", 8: "初二", 9: "初三",
    10: "高一", 11: "高二", 12: "高三",
}


def _parse_uuid(value: str | None):
    if not value:
        return None
    try:
        return uuid.UUID(str(value))
    except ValueError:
        return None


def _parse_date(value: str | None):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


async def _fetch_scores(db: AsyncSession, params: dict) -> list[dict]:
    """直接从成绩表查询并序列化为报表所需结构"""
    query = select(Score).options(selectinload(Score.subject), selectinload(Score.semester))
    student_id = _parse_uuid(params.get("student_id"))
    class_id = _parse_uuid(params.get("class_id"))
    semester_id = _parse_uuid(params.get("semester_id"))
    subject_id = _parse_uuid(params.get("subject_id"))
    if student_id:
        query = query.where(Score.student_id == student_id)
    if class_id:
        query = query.where(Score.class_id == class_id)
    if semester_id:
        query = query.where(Score.semester_id == semester_id)
    if subject_id:
        query = query.where(Score.subject_id == subject_id)
    if params.get("exam_type"):
        query = query.where(Score.exam_type == params["exam_type"])
    sd = _parse_date(params.get("start_date"))
    ed = _parse_date(params.get("end_date"))
    if sd:
        query = query.where(Score.exam_date >= sd)
    if ed:
        query = query.where(Score.exam_date <= ed)
    page_size = int(params.get("page_size", 2000))
    query = query.order_by(Score.exam_date.asc().nulls_last(), Score.created_at.asc()).limit(page_size)
    result = await db.execute(query)
    scores = result.scalars().all()
    items = []
    for s in scores:
        items.append({
            "id": str(s.id),
            "student_id": str(s.student_id),
            "class_id": str(s.class_id),
            "subject_id": str(s.subject_id),
            "semester_id": str(s.semester_id),
            "score": float(s.score),
            "rank_in_class": s.rank_in_class,
            "exam_type": s.exam_type,
            "exam_date": s.exam_date.isoformat() if s.exam_date else None,
            "note": s.note,
            "subject": {"name": s.subject.name} if s.subject else None,
            "semester": {"year": s.semester.year, "term": s.semester.term} if s.semester else None,
        })
    return items


def _semester_label(sem: dict | None) -> str:
    if not sem:
        return ""
    year = sem.get("year")
    term = sem.get("term", "")
    grade = GRADE_LABELS.get(year, f"{year}年级")
    return f"{grade}{term}学期"


def _semester_order(sem: dict | None) -> tuple[int, int]:
    if not sem:
        return (99, 9)
    return (sem.get("year") or 99, 0 if sem.get("term") == "上" else 1)


# ===== 学生个人报表 =====

async def get_student_report(
    student_id: str,
    semester_id: str | None,
    subject_id: str | None = None,
    exam_type: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    db: AsyncSession | None = None,
) -> dict[str, Any]:
    cache_key = (
        f"report:student:v2:{student_id}:{semester_id or 'all'}:{subject_id or 'all'}:"
        f"{exam_type or 'all'}:{start_date or ''}:{end_date or ''}"
    )
    cached = await cache_get(cache_key)
    if cached:
        return cached

    params: dict = {"student_id": student_id, "page_size": 2000}
    if semester_id:
        params["semester_id"] = semester_id
    if subject_id:
        params["subject_id"] = subject_id
    if exam_type:
        params["exam_type"] = exam_type
    if start_date:
        params["start_date"] = start_date
    if end_date:
        params["end_date"] = end_date
    scores = await _fetch_scores(db, params)

    subject_map: dict[str, dict] = {}
    rank_points: dict[str, tuple] = {}  # semester_label -> (order, sort_key, rank)

    for s in scores:
        sid = s["subject_id"]
        subject_name = s.get("subject", {}).get("name", sid)
        sem = s.get("semester")
        sem_label = _semester_label(sem)
        sem_order = _semester_order(sem)
        exam_date = s.get("exam_date") or ""
        exam_type_value = s.get("exam_type") or ""
        score_value = float(s["score"])

        if exam_date:
            point_label = f"{exam_date} {exam_type_value}".strip()
            point_key = (0, exam_date, exam_type_value)
        else:
            point_label = f"{sem_label} {exam_type_value}".strip() or "未标注日期"
            point_key = (1, f"{sem_order[0]:02d}-{sem_order[1]}", exam_type_value)

        if sid not in subject_map:
            subject_map[sid] = {
                "name": subject_name,
                "records": [],
            }
        subject_map[sid]["records"].append({
            "date": exam_date,
            "exam_type": exam_type_value,
            "score": score_value,
            "semester": sem_label,
            "note": s.get("note") or "",
            "label": point_label,
            "_sort_key": point_key,
            "_sem_label": sem_label,
            "_sem_order": sem_order,
        })

        if s.get("rank_in_class"):
            sk = point_key
            current = rank_points.get(sem_label)
            if current is None or sk >= current[1]:
                rank_points[sem_label] = (sem_order, sk, s["rank_in_class"])

    # 按学期汇总（同科同学期多次考试取均值）
    subj_sem_scores: dict[str, dict[str, list[float]]] = {}
    # 按考试点汇总（同科同日期同类型取均值）
    subj_point_scores: dict[str, dict[str, list[float]]] = {}
    point_keys: dict[str, tuple] = {}
    point_order: list[str] = []

    for sid, info in subject_map.items():
        sem_bucket: dict[str, list[float]] = defaultdict(list)
        point_bucket: dict[str, list[float]] = defaultdict(list)
        for r in info["records"]:
            sem_bucket[r["_sem_label"]].append(r["score"])
            point_bucket[r["label"]].append(r["score"])
            if r["label"] not in point_keys:
                point_keys[r["label"]] = r["_sort_key"]
                point_order.append(r["label"])
            elif r["_sort_key"] < point_keys[r["label"]]:
                point_keys[r["label"]] = r["_sort_key"]
        subj_sem_scores[sid] = sem_bucket
        subj_point_scores[sid] = point_bucket

    # 学期顺序
    sem_order_map: dict[str, tuple[int, int]] = {}
    for info in subject_map.values():
        for r in info["records"]:
            sem_order_map[r["_sem_label"]] = r["_sem_order"]
    semester_labels = sorted(sem_order_map, key=lambda x: sem_order_map[x])

    line_chart = []
    avg_scores = []
    radar = []
    subject_details = []
    for sid, info in subject_map.items():
        records = sorted(info["records"], key=lambda x: x["_sort_key"])
        line_chart.append({
            "subject": info["name"],
            "data": [
                {
                    "semester": sem,
                    "score": round(mean(subj_sem_scores[sid][sem]), 1),
                }
                for sem in semester_labels
                if sem in subj_sem_scores[sid]
            ],
        })
        all_scores = [r["score"] for r in records]
        avg_scores.append({
            "subject": info["name"],
            "avg": round(mean(all_scores), 1),
        })
        radar.append({"subject": info["name"], "score": records[-1]["score"]})
        subject_details.append({
            "subject": info["name"],
            "records": [
                {
                    "date": r["date"],
                    "exam_type": r["exam_type"],
                    "score": r["score"],
                    "semester": r["semester"],
                    "note": r["note"],
                }
                for r in records
            ],
        })

    # 按考试点的趋势图（可跨学期，以考试日期/学期 + 考试类型为横轴）
    point_categories = sorted(point_order, key=lambda lbl: point_keys[lbl])
    exam_series = []
    for sid, info in subject_map.items():
        exam_series.append({
            "subject": info["name"],
            "data": [
                {
                    "label": lbl,
                    "score": round(mean(subj_point_scores[sid][lbl]), 1),
                }
                for lbl in point_categories
                if lbl in subj_point_scores[sid]
            ],
        })

    rank_trend = [
        {"semester": label, "rank": val[2]}
        for label, val in sorted(rank_points.items(), key=lambda kv: kv[1][0])
    ]

    result = {
        "line_chart": line_chart,
        "exam_trend": {
            "categories": point_categories,
            "series": exam_series,
        },
        "avg_scores": avg_scores,
        "rank_trend": rank_trend,
        "subject_radar": radar,
        "subject_details": subject_details,
    }
    await cache_set(cache_key, result, CACHE_TTL)
    return result


# ===== 班级报表 =====

async def get_class_report(class_id: str, semester_id: str | None, db: AsyncSession | None = None) -> dict[str, Any]:
    cache_key = f"report:class:v2:{class_id}:{semester_id or 'all'}"
    cached = await cache_get(cache_key)
    if cached:
        return cached

    params: dict = {"class_id": class_id, "page_size": 2000}
    if semester_id:
        params["semester_id"] = semester_id
    scores = await _fetch_scores(db, params)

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
            "count": len(vals),
        }
        for name, vals in subject_scores.items()
    ]

    # 成绩分布按学科分别统计（使用原始成绩，而非跨学科总分）
    distribution = [
        {
            "subject": name,
            "total": len(vals),
            "ranges": _calc_distribution(vals),
        }
        for name, vals in subject_scores.items()
    ]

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
