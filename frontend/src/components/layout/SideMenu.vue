<template>
  <el-menu
    :default-active="route.path"
    router
    class="h-full border-none"
    @select="emit('navigate')"
  >
    <div class="p-4 font-bold text-base border-b mb-2">
      📊 成绩管理
    </div>

    <el-menu-item index="/dashboard">
      <el-icon><DataAnalysis /></el-icon>
      <span>首页</span>
    </el-menu-item>

    <!-- 管理员菜单 -->
    <el-sub-menu v-if="auth.hasPermission('school:read')" index="admin">
      <template #title>
        <el-icon><School /></el-icon>
        <span>系统管理</span>
      </template>
      <el-menu-item v-if="auth.hasPermission('school:read')" index="/admin/schools">学校管理</el-menu-item>
      <el-menu-item v-if="auth.hasPermission('subject:read')" index="/admin/subjects">学科管理</el-menu-item>
      <el-menu-item v-if="auth.hasPermission('class:read')" index="/admin/classes">班级管理</el-menu-item>
      <el-menu-item v-if="auth.hasPermission('user:read')" index="/admin/users">用户管理</el-menu-item>
      <el-menu-item v-if="auth.hasPermission('role:read')" index="/admin/roles">角色权限</el-menu-item>
    </el-sub-menu>

    <!-- 报表菜单（管理员 + 教师） -->
    <el-sub-menu v-if="auth.hasPermission('report:read')" index="report">
      <template #title>
        <el-icon><TrendCharts /></el-icon>
        <span>统计报表</span>
      </template>
      <el-menu-item index="/teacher/report/class">班级报表</el-menu-item>
    </el-sub-menu>

    <!-- 教师菜单 -->
    <el-sub-menu v-if="auth.hasPermission('score:create') || auth.hasPermission('score:read')" index="teacher">
      <template #title>
        <el-icon><Edit /></el-icon>
        <span>教学管理</span>
      </template>
      <el-menu-item v-if="auth.hasPermission('score:create')" index="/teacher/scores">成绩录入</el-menu-item>
      <el-menu-item v-if="auth.hasPermission('score:read')" index="/teacher/class-scores">班级成绩查询</el-menu-item>
    </el-sub-menu>

    <!-- 学生菜单 -->
    <el-menu-item v-if="auth.hasRole('student')" index="/student/scores">
      <el-icon><Document /></el-icon>
      <span>我的成绩</span>
    </el-menu-item>
    <el-menu-item v-if="auth.hasRole('student')" index="/student/report">
      <el-icon><DataAnalysis /></el-icon>
      <span>我的报表</span>
    </el-menu-item>
  </el-menu>
</template>

<script setup lang="ts">
import { useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { DataAnalysis, Edit, Document, School, TrendCharts } from '@element-plus/icons-vue'

const route = useRoute()
const auth = useAuthStore()
const emit = defineEmits<{ navigate: [] }>()
</script>
