<template>
  <el-container class="h-screen w-full overflow-hidden">
    <!-- PC 侧边栏 -->
    <el-aside v-if="!isMobile" width="220px" class="border-r">
      <SideMenu />
    </el-aside>

    <el-container direction="vertical" class="min-w-0">
      <!-- 顶部导航 -->
      <el-header class="app-header flex items-center justify-between border-b px-3 sm:px-4">
        <div class="flex items-center gap-1 sm:gap-2 min-w-0">
          <!-- 移动端汉堡菜单 -->
          <el-button v-if="isMobile" :icon="Menu" text class="shrink-0" @click="drawerVisible = true" />
          <span class="font-bold text-base sm:text-lg truncate">学生成绩管理系统</span>
        </div>
        <div class="flex items-center gap-2 sm:gap-3 shrink-0">
          <span class="text-sm text-gray-500 hidden sm:block">{{ auth.userInfo?.real_name || auth.userInfo?.username }}</span>
          <el-dropdown trigger="click">
            <el-avatar :size="32" class="cursor-pointer">
              {{ (auth.userInfo?.real_name || auth.userInfo?.username)?.[0]?.toUpperCase() }}
            </el-avatar>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="openProfile">个人信息</el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 主内容区 -->
      <el-main class="overflow-auto bg-gray-50 min-w-0 p-3 sm:p-5">
        <router-view />
      </el-main>
    </el-container>

    <!-- 移动端抽屉菜单 -->
    <el-drawer v-model="drawerVisible" direction="ltr" size="240px" :with-header="false" class="mobile-drawer">
      <SideMenu @navigate="drawerVisible = false" />
    </el-drawer>

    <!-- 个人信息编辑弹窗 -->
    <el-dialog v-model="profileVisible" title="个人信息" width="460px">
      <el-alert
        v-if="profileError"
        :title="profileError"
        type="error"
        show-icon
        :closable="false"
        class="mb-4"
      />
      <el-form :model="profileForm" ref="profileFormRef" label-width="90px">
        <el-form-item label="用户名">
          <el-input :model-value="auth.userInfo?.username" disabled />
        </el-form-item>
        <el-form-item label="真实姓名">
          <el-input v-model="profileForm.real_name" placeholder="请输入真实姓名" />
        </el-form-item>
        <el-form-item
          label="邮箱"
          prop="email"
          :rules="[{ required: true, message: '请输入邮箱', trigger: 'blur' }, { type: 'email', message: '邮箱格式不正确', trigger: 'blur' }]"
        >
          <el-input v-model="profileForm.email" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="profileForm.phone" placeholder="选填" />
        </el-form-item>
        <el-form-item label="入学年份">
          <el-input-number
            v-model="profileForm.enrollment_year"
            :min="2000"
            :max="2100"
            placeholder="学生填写"
            class="w-full"
            controls-position="right"
          />
        </el-form-item>
        <el-form-item label="角色">
          <div class="flex flex-wrap gap-1">
            <el-tag v-for="r in auth.userInfo?.roles" :key="r" size="small" effect="plain">{{ roleLabel(r) }}</el-tag>
            <span v-if="!auth.userInfo?.roles?.length" class="text-gray-400 text-sm">未分配</span>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="profileVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingProfile" @click="saveProfile">保存</el-button>
      </template>
    </el-dialog>
  </el-container>
</template>

<script setup lang="ts">
import { ref, reactive, watch } from 'vue'
import { useBreakpoints, breakpointsTailwind } from '@vueuse/core'
import { Menu } from '@element-plus/icons-vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { authApi } from '@/api'
import { extractErrorMessage } from '@/utils/error'
import SideMenu from './SideMenu.vue'

const auth = useAuthStore()
const router = useRouter()
const drawerVisible = ref(false)

const ROLE_LABELS: Record<string, string> = {
  super_admin: '超级管理员',
  school_admin: '学校管理员',
  teacher: '教师',
  student: '学生',
}
function roleLabel(role: string) {
  return ROLE_LABELS[role] || role
}

const profileVisible = ref(false)
const profileError = ref('')
const savingProfile = ref(false)
const profileFormRef = ref<FormInstance>()
const profileForm = reactive({
  real_name: '',
  email: '',
  phone: '',
  enrollment_year: null as number | null,
})

watch(profileForm, () => { profileError.value = '' }, { deep: true })

function openProfile() {
  profileError.value = ''
  profileForm.real_name = auth.userInfo?.real_name || ''
  profileForm.email = auth.userInfo?.email || ''
  profileForm.phone = auth.userInfo?.phone || ''
  profileForm.enrollment_year = auth.userInfo?.enrollment_year ?? null
  profileVisible.value = true
  profileFormRef.value?.clearValidate()
}

async function saveProfile() {
  if (!await profileFormRef.value?.validate().catch(() => false)) return
  savingProfile.value = true
  profileError.value = ''
  try {
    await authApi.updateMe({
      real_name: profileForm.real_name.trim() || null,
      email: profileForm.email.trim(),
      phone: profileForm.phone.trim() || null,
      enrollment_year: profileForm.enrollment_year ?? null,
    })
    await auth.fetchMe()
    ElMessage.success('个人信息已更新')
    profileVisible.value = false
  } catch (e: any) {
    profileError.value = extractErrorMessage(e, '保存失败')
  } finally {
    savingProfile.value = false
  }
}

const breakpoints = useBreakpoints(breakpointsTailwind)
const isMobile = breakpoints.smaller('md')

function handleLogout() {
  auth.logout()
  router.push('/login')
}
</script>
