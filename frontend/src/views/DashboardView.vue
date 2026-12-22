<template>
  <div class="p-3 sm:p-4 space-y-4">
    <h2 class="text-lg sm:text-xl font-bold">欢迎，{{ auth.userInfo?.username }}</h2>

    <el-row :gutter="16">
      <el-col :xs="24" :sm="12" :md="6" v-for="card in statCards" :key="card.label">
        <el-card shadow="hover" class="text-center py-4">
          <p class="text-gray-500 text-sm">{{ card.label }}</p>
          <p class="text-2xl font-bold mt-2 text-blue-600">{{ card.value }}</p>
        </el-card>
      </el-col>
    </el-row>

    <el-card>
      <template #header>快捷操作</template>
      <div class="flex flex-wrap gap-3">
        <el-button
          v-for="action in quickActions"
          :key="action.label"
          type="primary"
          plain
          @click="router.push(action.path)"
        >
          {{ action.label }}
        </el-button>
      </div>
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
  const actions: { label: string; path: string }[] = []
  if (auth.hasPermission('school:read')) actions.push({ label: '学校管理', path: '/admin/schools' })
  if (auth.hasPermission('user:read')) actions.push({ label: '用户管理', path: '/admin/users' })
  if (auth.hasPermission('score:create')) actions.push({ label: '录入成绩', path: '/teacher/scores' })
  if (auth.hasPermission('report:read') && auth.hasRole('student')) actions.push({ label: '查看报表', path: '/student/report' })
  return actions
})
</script>
