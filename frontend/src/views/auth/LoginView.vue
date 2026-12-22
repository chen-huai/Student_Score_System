<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-6">
    <el-card class="w-full max-w-md shadow-lg auth-card">
      <template #header>
        <h2 class="text-center text-xl sm:text-2xl font-bold text-gray-800">学生成绩管理系统</h2>
        <p class="text-center text-gray-500 text-sm mt-1">登录您的账号</p>
      </template>

      <el-form :model="form" :rules="rules" ref="formRef" label-position="top" @submit.prevent="handleLogin">
        <el-form-item label="账号" prop="username">
          <el-input
            v-model="form.username"
            placeholder="用户名 / 邮箱 / 手机号"
            :prefix-icon="User"
            size="large"
          />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input
            v-model="form.password"
            type="password"
            placeholder="请输入密码"
            :prefix-icon="Lock"
            show-password
            size="large"
          />
        </el-form-item>

        <el-button
          type="primary"
          native-type="submit"
          size="large"
          class="w-full mt-2"
          :loading="loading"
        >
          登录
        </el-button>

        <div class="text-center mt-4 text-sm text-gray-500">
          没有账号？
          <router-link to="/register" class="text-blue-500 hover:underline">立即注册</router-link>
        </div>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { extractErrorMessage } from '@/utils/error'

const router = useRouter()
const auth = useAuthStore()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  if (!await formRef.value?.validate().catch(() => false)) return
  loading.value = true
  try {
    await auth.login(form.username, form.password)
    router.push('/')
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '登录失败'))
  } finally {
    loading.value = false
  }
}
</script>
