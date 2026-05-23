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
