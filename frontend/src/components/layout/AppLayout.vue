<template>
  <el-container class="h-screen">
    <!-- PC 侧边栏 -->
    <el-aside v-if="!isMobile" width="220px" class="border-r">
      <SideMenu />
    </el-aside>

    <el-container direction="vertical">
      <!-- 顶部导航 -->
      <el-header class="flex items-center justify-between border-b px-4">
        <div class="flex items-center gap-2">
          <!-- 移动端汉堡菜单 -->
          <el-button v-if="isMobile" :icon="Menu" text @click="drawerVisible = true" />
          <span class="font-bold text-lg">学生成绩管理系统</span>
        </div>
        <div class="flex items-center gap-3">
          <span class="text-sm text-gray-500 hidden sm:block">{{ auth.userInfo?.username }}</span>
          <el-dropdown>
            <el-avatar :size="32" class="cursor-pointer">
              {{ auth.userInfo?.username?.[0]?.toUpperCase() }}
            </el-avatar>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="handleLogout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="overflow-auto bg-gray-50">
        <router-view />
      </el-main>
    </el-container>

    <!-- 移动端抽屉菜单 -->
    <el-drawer v-model="drawerVisible" direction="ltr" size="220px" :with-header="false">
      <SideMenu @navigate="drawerVisible = false" />
    </el-drawer>
  </el-container>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useBreakpoints, breakpointsTailwind } from '@vueuse/core'
import { Menu } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import SideMenu from './SideMenu.vue'

const auth = useAuthStore()
const router = useRouter()
const drawerVisible = ref(false)

const breakpoints = useBreakpoints(breakpointsTailwind)
const isMobile = breakpoints.smaller('md')

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>
