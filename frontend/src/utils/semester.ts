export const GRADE_NAMES: Record<number, string> = {
  1: '一年级', 2: '二年级', 3: '三年级', 4: '四年级', 5: '五年级', 6: '六年级',
  7: '初一', 8: '初二', 9: '初三',
  10: '高一', 11: '高二', 12: '高三',
}

export function semesterLabel(year: number, term: string): string {
  return `${GRADE_NAMES[year] ?? `${year}年级`}${term}学期`
}

export function gradeLabel(grade: number): string {
  return GRADE_NAMES[grade] ?? `${grade}年级`
}

/** 班级完整标签：2024届·小学·二班 */
export function classLabel(cls: { name: string; year?: number; school_type?: string }): string {
  const parts: string[] = []
  if (cls.year) parts.push(`${cls.year}届`)
  if (cls.school_type) parts.push(cls.school_type)
  parts.push(cls.name)
  return parts.join(' · ')
}

/**
 * 根据入学年份和当前日期推算当前所在学期（年级编号 1-12 + 上/下）
 * 例：2024 年入学，2026 年 12 月 -> 三年级上学期
 */
export function currentSemesterForEnrollment(
  enrollmentYear: number | null | undefined,
  now: Date = new Date()
): { year: number; term: '上' | '下' } | null {
  if (!enrollmentYear) return null
  const month = now.getMonth() + 1
  const academicStartYear = month >= 9 ? now.getFullYear() : now.getFullYear() - 1
  const term: '上' | '下' = (month >= 9 || month <= 1) ? '上' : '下'
  const grade = academicStartYear - enrollmentYear + 1
  if (grade < 1 || grade > 12) return null
  return { year: grade, term }
}

/** 在学期列表中按入学年份选出默认学期 ID */
export function pickDefaultSemesterId(
  semesters: { id: string; year: number; term: string }[],
  enrollmentYear: number | null | undefined,
  now: Date = new Date()
): string | null {
  const target = currentSemesterForEnrollment(enrollmentYear, now)
  if (!target) return null
  const found = semesters.find(s => s.year === target.year && s.term === target.term)
  return found?.id ?? null
}
