<template>
  <div class="p-3 sm:p-4 space-y-4">
    <h2 class="text-lg sm:text-xl font-bold">欢迎，{{ auth.userInfo?.username }}</h2>

    <el-row :gutter="16" class="mobile-row-gap">
      <el-col :xs="24" :sm="12" :md="6" v-for="card in statCards" :key="card.label">
        <el-card shadow="hover" class="text-center py-4">
          <p class="text-gray-500 text-sm">{{ card.label }}</p>
          <p class="text-2xl font-bold mt-2 text-blue-600">{{ card.value }}</p>
        </el-card>
      </el-col>
    </el-row>

    <el-card>
      <template #header>快捷操作</template>
      <div
        v-if="quickActions.length"
        class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3"
      >
        <el-button
          v-for="action in quickActions"
          :key="action.path"
          type="primary"
          plain
          class="!m-0 !h-auto w-full !py-3 whitespace-normal"
          @click="router.push(action.path)"
        >
          <span class="flex flex-col items-center gap-1 w-full">
            <el-icon :size="20"><component :is="action.icon" /></el-icon>
            <span class="text-sm leading-tight">{{ action.label }}</span>
          </span>
        </el-button>
      </div>
      <el-empty v-else description="暂无可用操作" :image-size="60" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

const statCards = computed(() => {
  const cards: { label: string; value: string }[] = []
  if (auth.hasRole('super_admin') || auth.hasRole('school_admin')) {
    cards.push({ label: '学校管理', value: '→' })
    cards.push({ label: '用户管理', value: '→' })
  }
  if (auth.hasPermission('score:create')) {
    cards.push({ label: '成绩录入', value: '→' })
    cards.push({ label: '班级报表', value: '→' })
  }
  if (auth.hasRole('student')) {
    cards.push({ label: '我的成绩', value: '→' })
    cards.push({ label: '我的报表', value: '→' })
  }
  return cards
})

const quickActions = computed(() => {
  const actions: { label: string; path: string; icon: string }[] = []
  const isStudent = auth.hasRole('student')

  if (!isStudent) {
    if (auth.hasPermission('school:read')) actions.push({ label: '学校管理', path: '/admin/schools', icon: 'School' })
    if (auth.hasPermission('subject:read')) actions.push({ label: '学科管理', path: '/admin/subjects', icon: 'Collection' })
    if (auth.hasPermission('user:read')) actions.push({ label: '用户管理', path: '/admin/users', icon: 'User' })
    if (auth.hasPermission('score:create')) actions.push({ label: '录入成绩', path: '/teacher/scores', icon: 'EditPen' })
    if (auth.hasPermission('score:read')) actions.push({ label: '班级成绩查询', path: '/teacher/class-scores', icon: 'Document' })
    if (auth.hasPermission('report:read')) actions.push({ label: '班级报表', path: '/teacher/report/class', icon: 'TrendCharts' })
  } else {
    actions.push({ label: '我的成绩', path: '/student/scores', icon: 'Document' })
    actions.push({ label: '我的报表', path: '/student/report', icon: 'DataAnalysis' })
    if (auth.hasPermission('score:read')) actions.push({ label: '班级成绩查询', path: '/teacher/class-scores', icon: 'Tickets' })
    if (auth.hasPermission('report:read')) actions.push({ label: '班级报表', path: '/teacher/report/class', icon: 'TrendCharts' })
  }
  return actions
})
</script>
