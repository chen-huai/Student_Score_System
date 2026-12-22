<template>
  <div class="min-h-screen flex items-center justify-center bg-gray-50 px-4 py-6">
    <el-card class="w-full max-w-md shadow-lg auth-card">
      <template #header>
        <h2 class="text-center text-xl sm:text-2xl font-bold text-gray-800">注册账号</h2>
      </template>

      <el-form :model="form" :rules="rules" ref="formRef" label-position="top" @submit.prevent="handleRegister">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="3-50位字母、数字、下划线" size="large" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="your@email.com" size="large" />
        </el-form-item>
        <el-form-item label="手机号（选填）" prop="phone">
          <el-input v-model="form.phone" placeholder="11位手机号" size="large" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password size="large"
            placeholder="至少8位，含大写字母和数字" />
        </el-form-item>

        <el-button type="primary" native-type="submit" size="large" class="w-full mt-2" :loading="loading">
          注册
        </el-button>
        <div class="text-center mt-4 text-sm text-gray-500">
          已有账号？
          <router-link to="/login" class="text-blue-500 hover:underline">立即登录</router-link>
        </div>
        <p class="text-center mt-2 text-xs text-gray-400">注册后默认获得「学生」角色</p>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance } from 'element-plus'
import { authApi } from '@/api'
import { extractErrorMessage } from '@/utils/error'

const router = useRouter()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({ username: '', email: '', phone: '', password: '' })
const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { pattern: /^[a-zA-Z0-9_]{3,50}$/, message: '只能含字母数字下划线，3-50位', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 8, message: '密码至少8位', trigger: 'blur' },
  ],
}

async function handleRegister() {
  if (!await formRef.value?.validate().catch(() => false)) return
  loading.value = true
  try {
    await authApi.register({
      username: form.username,
      email: form.email,
      password: form.password,
      phone: form.phone || undefined,
    })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '注册失败'))
  } finally {
    loading.value = false
  }
}
</script>
