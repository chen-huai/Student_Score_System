import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
})

// 请求拦截：附加 Token
api.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`
  }
  return config
})

// 响应拦截：Token 过期自动刷新
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    const original = error.config
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true
      const auth = useAuthStore()
      try {
        await auth.refreshToken()
        original.headers.Authorization = `Bearer ${auth.accessToken}`
        return api(original)
      } catch {
        auth.logout()
        router.push('/login')
      }
    }
    return Promise.reject(error)
  }
)

export default api

// ===== Auth =====
export const authApi = {
  login: (data: { username: string; password: string }) =>
    api.post('/auth/auth/login', data),
  register: (data: { username: string; email: string; password: string; phone?: string }) =>
    api.post('/auth/auth/register', data),
  refresh: (refresh_token: string) =>
    api.post('/auth/auth/refresh', { refresh_token }),
  logout: (refresh_token: string) =>
    api.post('/auth/auth/logout', { refresh_token }),
  me: () => api.get('/auth/auth/me'),
  updateMe: (data: object) => api.put('/auth/auth/me', data),
}

// ===== 用户管理 =====
export const userApi = {
  list: (params?: object) => api.get('/auth/users', { params }),
  create: (data: object) => api.post('/auth/users', data),
  update: (id: string, data: object) => api.put(`/auth/users/${id}`, data),
  delete: (id: string) => api.delete(`/auth/users/${id}`),
  assignRoles: (id: string, role_ids: string[]) =>
    api.post(`/auth/users/${id}/roles`, { role_ids }),
  resetPassword: (id: string, new_password: string) =>
    api.post(`/auth/users/${id}/reset-password`, { new_password }),
  batchInfo: (ids: string[]) =>
    api.get('/auth/users/info', { params: { ids: ids.join(',') } }),
}

// ===== 角色权限 =====
export const roleApi = {
  list: () => api.get('/auth/roles'),
  create: (data: object) => api.post('/auth/roles', data),
  updatePermissions: (id: string, permission_ids: string[]) =>
    api.put(`/auth/roles/${id}/permissions`, { permission_ids }),
  delete: (id: string) => api.delete(`/auth/roles/${id}`),
  permissions: () => api.get('/auth/roles/permissions'),
}

// ===== 学校管理 =====
export const schoolApi = {
  list: (params?: object) => api.get('/school/schools', { params }),
  create: (data: object) => api.post('/school/schools', data),
  update: (id: string, data: object) => api.put(`/school/schools/${id}`, data),
  delete: (id: string) => api.delete(`/school/schools/${id}`),
  classes: (schoolId: string, params?: object) =>
    api.get(`/school/schools/${schoolId}/classes`, { params }),
  createClass: (schoolId: string, data: object) =>
    api.post(`/school/schools/${schoolId}/classes`, data),
  updateClass: (classId: string, data: object) =>
    api.put(`/school/classes/${classId}`, data),
  deleteClass: (classId: string) =>
    api.delete(`/school/classes/${classId}`),
  classStudents: (classId: string) =>
    api.get(`/school/classes/${classId}/students`),
  addStudent: (classId: string, student_id: string) =>
    api.post(`/school/classes/${classId}/students`, { student_id }),
  removeStudent: (classId: string, studentId: string) =>
    api.delete(`/school/classes/${classId}/students/${studentId}`),
  studentClasses: (studentId: string) =>
    api.get(`/school/students/${studentId}/classes`),
  teacherSchools: (teacherId: string) =>
    api.get(`/school/teachers/${teacherId}/schools`),
  bindTeacherSchool: (teacherId: string, data: object) =>
    api.post(`/school/teachers/${teacherId}/schools`, data),
  teacherClasses: (teacherId: string) =>
    api.get(`/school/teachers/${teacherId}/classes`),
  bindTeacherClass: (teacherId: string, class_id: string) =>
    api.post(`/school/teachers/${teacherId}/classes`, { class_id }),
  unbindTeacherClass: (teacherId: string, classId: string) =>
    api.delete(`/school/teachers/${teacherId}/classes/${classId}`),
}

// ===== 成绩管理 =====
export const scoreApi = {
  subjects: () => api.get('/score/subjects'),
  createSubject: (data: object) => api.post('/score/subjects', data),
  updateSubject: (id: string, data: object) => api.put(`/score/subjects/${id}`, data),
  deleteSubject: (id: string) => api.delete(`/score/subjects/${id}`),
  semesters: () => api.get('/score/semesters'),
  createSemester: (data: object) => api.post('/score/semesters', data),
  studentScores: (studentId: string, params?: object) =>
    api.get(`/score/scores/student/${studentId}`, { params }),
  classScores: (classId: string, params?: object) =>
    api.get(`/score/scores/class/${classId}`, { params }),
  exportClassScores: (classId: string, params?: object) =>
    api.get(`/score/scores/class/${classId}/export`, { params, responseType: 'blob' }),
  create: (data: object) => api.post('/score/scores', data),
  batchCreate: (scores: object[]) => api.post('/score/scores/batch', { scores }),
  update: (id: string, data: object) => api.put(`/score/scores/${id}`, data),
  delete: (id: string) => api.delete(`/score/scores/${id}`),
  importTemplate: () =>
    api.get('/score/scores/import-template', { responseType: 'blob' }),
  importScores: (formData: FormData) =>
    api.post('/score/scores/import', formData, { timeout: 60000 }),
}

// ===== 报表 =====
export const reportApi = {
  student: (studentId: string, params?: object) =>
    api.get(`/report/reports/student/${studentId}`, { params }),
  class: (classId: string, params?: object) =>
    api.get(`/report/reports/class/${classId}`, { params }),
}
