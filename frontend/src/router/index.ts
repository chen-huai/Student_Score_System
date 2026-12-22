import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { public: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: () => import('@/components/layout/AppLayout.vue'),
    children: [
      {
        path: '',
        redirect: '/dashboard',
      },
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/DashboardView.vue'),
      },
      // ===== 超管 / 学校管理员 =====
      {
        path: 'admin/schools',
        name: 'Schools',
        component: () => import('@/views/admin/SchoolsView.vue'),
        meta: { permissions: ['school:read'] },
      },
      {
        path: 'admin/subjects',
        name: 'Subjects',
        component: () => import('@/views/admin/SubjectsView.vue'),
        meta: { permissions: ['subject:read'] },
      },
      {
        path: 'admin/classes',
        name: 'AllClasses',
        component: () => import('@/views/admin/AllClassesView.vue'),
        meta: { permissions: ['class:read'] },
      },
      {
        path: 'admin/schools/:schoolId/classes',
        name: 'Classes',
        component: () => import('@/views/admin/ClassesView.vue'),
        meta: { permissions: ['class:read'] },
      },
      {
        path: 'admin/users',
        name: 'Users',
        component: () => import('@/views/admin/UsersView.vue'),
        meta: { permissions: ['user:read'] },
      },
      {
        path: 'admin/roles',
        name: 'Roles',
        component: () => import('@/views/admin/RolesView.vue'),
        meta: { permissions: ['role:read'] },
      },
      // ===== 教师 =====
      {
        path: 'teacher/scores',
        name: 'TeacherScores',
        component: () => import('@/views/teacher/ScoreInputView.vue'),
        meta: { permissions: ['score:create'] },
      },
      {
        path: 'teacher/class-scores',
        name: 'ClassScores',
        component: () => import('@/views/teacher/ClassScoresView.vue'),
        meta: { permissions: ['score:read'] },
      },
      {
        path: 'teacher/report/class',
        name: 'ClassReport',
        component: () => import('@/views/teacher/ClassReportView.vue'),
        meta: { permissions: ['report:read'] },
      },
      {
        path: 'teacher/report/student/:studentId',
        name: 'StudentReportTeacher',
        component: () => import('@/views/teacher/StudentReportView.vue'),
        meta: { permissions: ['report:read'] },
      },
      // ===== 学生 =====
      {
        path: 'student/scores',
        name: 'StudentScores',
        component: () => import('@/views/student/MyScoresView.vue'),
        meta: {},
      },
      {
        path: 'student/report',
        name: 'StudentReport',
        component: () => import('@/views/student/MyReportView.vue'),
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局守卫
router.beforeEach((to, _, next) => {
  const auth = useAuthStore()

  if (to.meta.public) return next()
  if (!auth.isLoggedIn) return next('/login')

  const required = (to.meta.permissions as string[]) || []
  if (required.length && !required.every((p) => auth.hasPermission(p))) {
    return next('/dashboard')  // 无权限跳首页
  }
  next()
})

export default router
