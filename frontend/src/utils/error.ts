const FIELD_LABELS: Record<string, string> = {
  username: '用户名',
  email: '邮箱',
  password: '密码',
  new_password: '新密码',
  real_name: '真实姓名',
  phone: '手机号',
  enrollment_year: '入学年份',
  name: '名称',
  display_name: '显示名称',
  role_ids: '角色',
  year: '届次年份',
  school_type: '学段',
  address: '地址',
  subject: '学科',
  category: '分类',
  applicable_grades: '适用年级',
  score: '成绩',
  exam_type: '考试类型',
  exam_date: '考试日期',
  class_id: '班级',
  subject_id: '学科',
  semester_id: '学期',
  student_id: '学生',
}

function translateValidationMessage(loc: unknown[], msg: string): string {
  const field = [...(loc || [])]
    .reverse()
    .find((x) => typeof x === 'string' && x !== 'body' && x !== 'query')
  const label = field ? FIELD_LABELS[String(field)] || String(field) : ''
  const text = (msg || '').toLowerCase()
  let cn = msg

  if (text.includes('valid email')) {
    cn = '邮箱格式不正确'
  } else if (text.includes('field required')) {
    cn = '不能为空'
  } else if (text.includes('valid integer')) {
    cn = '必须是整数'
  } else if (text.includes('at least') && text.includes('character')) {
    const m = msg.match(/at least (\d+)/)
    cn = `长度不能少于 ${m?.[1] ?? ''} 位`
  } else if (text.includes('at most') && text.includes('character')) {
    const m = msg.match(/at most (\d+)/)
    cn = `长度不能超过 ${m?.[1] ?? ''} 位`
  } else if (text.includes('input should be a valid string')) {
    cn = '格式不正确'
  }

  return label ? `${label}：${cn}` : cn
}

/**
 * 从接口异常中提取具体、可读的错误信息
 */
export function extractErrorMessage(e: any, fallback = '操作失败'): string {
  const detail = e?.response?.data?.detail

  if (typeof detail === 'string' && detail.trim()) return detail

  if (Array.isArray(detail) && detail.length) {
    const msgs = detail
      .map((d: any) => translateValidationMessage(d?.loc || [], d?.msg || ''))
      .filter(Boolean)
    if (msgs.length) return msgs.join('；')
  }

  if (e?.code === 'ECONNABORTED') return '请求超时，请检查网络后重试'
  if (e?.response?.status === 500) return '服务器内部错误，请稍后重试'
  if (!e?.response) return '无法连接服务器，请检查网络'
  return fallback
}
