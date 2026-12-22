<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <h2 class="text-lg sm:text-xl font-bold">用户管理</h2>
      <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增用户</el-button>
    </div>

    <el-input v-model="keyword" placeholder="搜索用户名/邮箱/姓名" clearable class="w-full sm:max-w-xs" @input="fetchUsers" />

    <el-table :data="users" stripe v-loading="loading">
      <el-table-column label="姓名 / 用户名" min-width="140">
        <template #default="{ row }">
          <div>
            <span class="font-medium">{{ row.real_name || row.username }}</span>
            <span v-if="row.real_name" class="text-gray-400 text-sm block">{{ row.username }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="邮箱" show-overflow-tooltip />
      <el-table-column label="级数" width="80">
        <template #default="{ row }">
          <span v-if="row.enrollment_year">{{ row.enrollment_year }}级</span>
          <span v-else class="text-gray-400">—</span>
        </template>
      </el-table-column>
      <el-table-column label="角色" min-width="140">
        <template #default="{ row }">
          <el-tag v-for="role in row.roles" :key="role.id" class="mr-1 mb-1" size="small">
            {{ role.display_name }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="70">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
            {{ row.is_active ? '正常' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-dropdown trigger="click" @command="(cmd: string) => handleCommand(cmd, row)">
            <el-button type="primary" text>
              操作<el-icon class="el-icon--right"><arrow-down /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑信息</el-dropdown-item>
                <el-dropdown-item command="roles">分配角色</el-dropdown-item>
                <el-dropdown-item command="class">分配班级（学生）</el-dropdown-item>
                <el-dropdown-item command="teacherClasses">管理带班（教师）</el-dropdown-item>
                <el-dropdown-item command="resetPwd">重置密码</el-dropdown-item>
                <el-dropdown-item command="toggle" :divided="true">
                  {{ row.is_active ? '禁用' : '启用' }}
                </el-dropdown-item>
                <el-dropdown-item command="delete">删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-model:current-page="page"
      :page-size="20"
      :total="total"
      layout="total, prev, pager, next"
      @current-change="fetchUsers"
    />

    <!-- 新增用户对话框 -->
    <el-dialog v-model="createVisible" title="新增用户" width="480px">
      <el-alert
        v-if="createError"
        :title="createError"
        type="error"
        show-icon
        :closable="false"
        class="mb-4"
      />
      <el-form :model="createForm" ref="createFormRef" label-width="90px">
        <el-form-item label="用户名" prop="username" :rules="[{ required: true, message: '请输入用户名' }]">
          <el-input v-model="createForm.username" />
        </el-form-item>
        <el-form-item label="真实姓名">
          <el-input v-model="createForm.real_name" placeholder="可选" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email" :rules="[{ required: true, message: '请输入邮箱' }, { type: 'email', message: '邮箱格式不正确' }]">
          <el-input v-model="createForm.email" />
        </el-form-item>
        <el-form-item label="密码" prop="password" :rules="[{ required: true, message: '请输入密码' }, { min: 6, message: '至少6位' }]">
          <el-input v-model="createForm.password" type="password" show-password />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="createForm.phone" />
        </el-form-item>
        <el-form-item label="入学年份">
          <el-input-number v-model="createForm.enrollment_year" :min="2000" :max="2100" placeholder="学生填写" class="w-full" controls-position="right" />
        </el-form-item>
        <el-form-item label="角色">
          <el-checkbox-group v-model="createForm.role_ids">
            <el-checkbox v-for="role in allRoles" :key="role.id" :value="role.id" class="mr-3">
              {{ role.display_name }}
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleCreate">确定</el-button>
      </template>
    </el-dialog>

    <!-- 编辑用户对话框 -->
    <el-dialog v-model="editVisible" title="编辑用户信息" width="480px">
      <el-alert
        v-if="editError"
        :title="editError"
        type="error"
        show-icon
        :closable="false"
        class="mb-4"
      />
      <el-form :model="editForm" ref="editFormRef" label-width="90px">
        <el-form-item label="真实姓名">
          <el-input v-model="editForm.real_name" placeholder="可选" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email" :rules="[{ type: 'email', message: '邮箱格式不正确' }]">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item label="手机号">
          <el-input v-model="editForm.phone" />
        </el-form-item>
        <el-form-item label="入学年份">
          <el-input-number v-model="editForm.enrollment_year" :min="2000" :max="2100" placeholder="学生填写" class="w-full" controls-position="right" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleEdit">保存</el-button>
      </template>
    </el-dialog>

    <!-- 分配角色对话框 -->
    <el-dialog v-model="roleDialogVisible" title="分配角色" width="400px">
      <el-checkbox-group v-model="selectedRoleIds">
        <el-checkbox v-for="role in allRoles" :key="role.id" :value="role.id" class="block mb-2">
          {{ role.display_name }}（{{ role.name }}）
        </el-checkbox>
      </el-checkbox-group>
      <template #footer>
        <el-button @click="roleDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleAssignRoles">确定</el-button>
      </template>
    </el-dialog>

    <!-- 重置密码对话框 -->
    <el-dialog v-model="pwdDialogVisible" title="重置密码" width="380px">
      <el-form :model="pwdForm" ref="pwdFormRef" label-width="90px">
        <el-form-item label="新密码" prop="new_password" :rules="[{ required: true, message: '请输入新密码' }, { min: 6, message: '至少6位' }]">
          <el-input v-model="pwdForm.new_password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pwdDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleResetPassword">确定</el-button>
      </template>
    </el-dialog>

    <!-- 分配班级（学生）对话框 -->
    <el-dialog v-model="classDialogVisible" title="管理所属班级（学生）" width="520px">
      <div class="space-y-3">
        <div class="flex items-center gap-2 flex-wrap">
          <el-select v-model="selectedSchoolId" placeholder="选择学校" class="w-full sm:w-44" @change="onSchoolChange">
            <el-option v-for="s in schools" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
          <el-select v-model="selectedClassId" placeholder="选择班级" class="w-full sm:w-52" :loading="classLoading">
            <el-option v-for="c in schoolClasses" :key="c.id" :label="classLabel(c)" :value="c.id" />
          </el-select>
          <el-button type="primary" :disabled="!selectedClassId" :loading="submitting" @click="handleAssignClass">添加</el-button>
        </div>
        <div>
          <p class="text-sm text-gray-500 mb-2">已分配班级：</p>
          <el-tag
            v-for="c in studentBoundClasses"
            :key="c.id"
            closable
            class="mr-2 mb-2"
            @close="handleRemoveStudentClass(c.id)"
          >
            {{ c.school_name }} · {{ classLabel(c) }}
          </el-tag>
          <span v-if="!studentBoundClasses.length" class="text-gray-400 text-sm">暂未分配班级</span>
        </div>
      </div>
      <template #footer>
        <el-button @click="classDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 管理带班（教师）对话框 -->
    <el-dialog v-model="teacherClassDialogVisible" title="管理带班（教师）" width="520px">
      <div class="space-y-3">
        <div class="flex items-center gap-2 flex-wrap">
          <el-select v-model="tcSelectedSchoolId" placeholder="选择学校" class="w-full sm:w-44" @change="onTcSchoolChange">
            <el-option v-for="s in schools" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
          <el-select v-model="tcSelectedClassId" placeholder="选择班级" class="w-full sm:w-52" :loading="classLoading">
            <el-option v-for="c in tcSchoolClasses" :key="c.id" :label="classLabel(c)" :value="c.id" />
          </el-select>
          <el-button type="primary" :disabled="!tcSelectedClassId" @click="handleBindTeacherClass">添加</el-button>
        </div>
        <div>
          <p class="text-sm text-gray-500 mb-2">已带班级：</p>
          <el-tag
            v-for="c in teacherBoundClasses"
            :key="c.id"
            closable
            class="mr-2 mb-2"
            @close="handleUnbindTeacherClass(c.id)"
          >
            {{ classLabel(c) }}
          </el-tag>
          <span v-if="!teacherBoundClasses.length" class="text-gray-400 text-sm">暂无带班</span>
        </div>
      </div>
      <template #footer>
        <el-button @click="teacherClassDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive, watch } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance } from 'element-plus'
import { Plus, ArrowDown } from '@element-plus/icons-vue'
import { userApi, roleApi, schoolApi } from '@/api'
import { classLabel } from '@/utils/semester'
import { extractErrorMessage } from '@/utils/error'

const users = ref<any[]>([])
const allRoles = ref<any[]>([])
const schools = ref<any[]>([])
const schoolClasses = ref<any[]>([])
const tcSchoolClasses = ref<any[]>([])
const teacherBoundClasses = ref<any[]>([])
const loading = ref(false)
const classLoading = ref(false)
const keyword = ref('')
const page = ref(1)
const total = ref(0)
const submitting = ref(false)
const editingUserId = ref<string | null>(null)

// 新增用户
const createVisible = ref(false)
const createError = ref('')
const createFormRef = ref<FormInstance>()
const createForm = reactive({
  username: '',
  real_name: '',
  email: '',
  password: '',
  phone: '',
  enrollment_year: null as number | null,
  role_ids: [] as string[],
})

// 编辑用户
const editVisible = ref(false)
const editError = ref('')
const editFormRef = ref<FormInstance>()
const editForm = reactive({
  real_name: '',
  email: '',
  phone: '',
  enrollment_year: null as number | null,
})

watch(createForm, () => { createError.value = '' }, { deep: true })
watch(editForm, () => { editError.value = '' }, { deep: true })

// 分配角色
const roleDialogVisible = ref(false)
const selectedRoleIds = ref<string[]>([])

// 重置密码
const pwdDialogVisible = ref(false)
const pwdFormRef = ref<FormInstance>()
const pwdForm = reactive({ new_password: '' })

// 分配班级（学生）
const classDialogVisible = ref(false)
const selectedSchoolId = ref<string | null>(null)
const selectedClassId = ref<string | null>(null)
const studentBoundClasses = ref<any[]>([])

// 管理带班（教师）
const teacherClassDialogVisible = ref(false)
const tcSelectedSchoolId = ref<string | null>(null)
const tcSelectedClassId = ref<string | null>(null)

onMounted(async () => {
  await Promise.all([fetchUsers(), fetchRoles(), fetchSchools()])
})

async function fetchUsers() {
  loading.value = true
  try {
    const { data } = await userApi.list({ page: page.value, keyword: keyword.value || undefined })
    users.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

async function fetchRoles() {
  const { data } = await roleApi.list()
  allRoles.value = data
}

async function fetchSchools() {
  const { data } = await schoolApi.list()
  schools.value = data.items
}

function handleCommand(cmd: string, row: any) {
  editingUserId.value = row.id
  if (cmd === 'edit') {
    editError.value = ''
    Object.assign(editForm, {
      real_name: row.real_name || '',
      email: row.email || '',
      phone: row.phone || '',
      enrollment_year: row.enrollment_year || null,
    })
    editVisible.value = true
  } else if (cmd === 'roles') {
    selectedRoleIds.value = row.roles.map((r: any) => r.id)
    roleDialogVisible.value = true
  } else if (cmd === 'resetPwd') {
    pwdForm.new_password = ''
    pwdDialogVisible.value = true
  } else if (cmd === 'class') {
    selectedSchoolId.value = null
    selectedClassId.value = null
    schoolClasses.value = []
    loadStudentBoundClasses(row.id)
    classDialogVisible.value = true
  } else if (cmd === 'teacherClasses') {
    tcSelectedSchoolId.value = null
    tcSelectedClassId.value = null
    tcSchoolClasses.value = []
    loadTeacherBoundClasses(row.id)
    teacherClassDialogVisible.value = true
  } else if (cmd === 'toggle') {
    toggleActive(row)
  } else if (cmd === 'delete') {
    handleDelete(row.id)
  }
}

function openCreateDialog() {
  Object.assign(createForm, { username: '', real_name: '', email: '', password: '', phone: '', enrollment_year: null, role_ids: [] })
  createError.value = ''
  createVisible.value = true
}

async function handleCreate() {
  if (!await createFormRef.value?.validate().catch(() => false)) return
  submitting.value = true
  createError.value = ''
  try {
    await userApi.create({
      username: createForm.username,
      real_name: createForm.real_name || undefined,
      email: createForm.email,
      password: createForm.password,
      phone: createForm.phone || undefined,
      enrollment_year: createForm.enrollment_year || undefined,
      role_ids: createForm.role_ids,
    })
    ElMessage.success('用户创建成功')
    createVisible.value = false
    fetchUsers()
  } catch (e: any) {
    createError.value = extractErrorMessage(e, '创建用户失败')
  } finally {
    submitting.value = false
  }
}

async function handleEdit() {
  if (!await editFormRef.value?.validate().catch(() => false)) return
  if (!editingUserId.value) return
  submitting.value = true
  editError.value = ''
  try {
    await userApi.update(editingUserId.value, {
      real_name: editForm.real_name || undefined,
      email: editForm.email || undefined,
      phone: editForm.phone || undefined,
      enrollment_year: editForm.enrollment_year || undefined,
    })
    ElMessage.success('保存成功')
    editVisible.value = false
    fetchUsers()
  } catch (e: any) {
    editError.value = extractErrorMessage(e, '保存用户信息失败')
  } finally {
    submitting.value = false
  }
}

async function handleAssignRoles() {
  if (!editingUserId.value) return
  submitting.value = true
  try {
    await userApi.assignRoles(editingUserId.value, selectedRoleIds.value)
    ElMessage.success('角色分配成功')
    roleDialogVisible.value = false
    fetchUsers()
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  } finally {
    submitting.value = false
  }
}

async function handleResetPassword() {
  if (!await pwdFormRef.value?.validate().catch(() => false)) return
  if (!editingUserId.value) return
  submitting.value = true
  try {
    await userApi.resetPassword(editingUserId.value, pwdForm.new_password)
    ElMessage.success('密码重置成功')
    pwdDialogVisible.value = false
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  } finally {
    submitting.value = false
  }
}

async function loadStudentBoundClasses(studentId: string) {
  const { data } = await schoolApi.studentClasses(studentId)
  studentBoundClasses.value = data
}

async function onSchoolChange(schoolId: string) {
  selectedClassId.value = null
  classLoading.value = true
  try {
    const { data } = await schoolApi.classes(schoolId)
    schoolClasses.value = data
  } finally {
    classLoading.value = false
  }
}

async function handleAssignClass() {
  if (!editingUserId.value || !selectedClassId.value) return
  submitting.value = true
  try {
    await schoolApi.addStudent(selectedClassId.value, editingUserId.value)
    ElMessage.success('添加成功')
    selectedClassId.value = null
    await loadStudentBoundClasses(editingUserId.value)
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  } finally {
    submitting.value = false
  }
}

async function handleRemoveStudentClass(classId: string) {
  if (!editingUserId.value) return
  await schoolApi.removeStudent(classId, editingUserId.value)
  ElMessage.success('移除成功')
  await loadStudentBoundClasses(editingUserId.value)
}

async function loadTeacherBoundClasses(teacherId: string) {
  const { data } = await schoolApi.teacherClasses(teacherId)
  teacherBoundClasses.value = data
}

async function onTcSchoolChange(schoolId: string) {
  tcSelectedClassId.value = null
  classLoading.value = true
  try {
    const { data } = await schoolApi.classes(schoolId)
    tcSchoolClasses.value = data
  } finally {
    classLoading.value = false
  }
}

async function handleBindTeacherClass() {
  if (!editingUserId.value || !tcSelectedClassId.value) return
  try {
    await schoolApi.bindTeacherClass(editingUserId.value, tcSelectedClassId.value)
    ElMessage.success('添加成功')
    tcSelectedClassId.value = null
    await loadTeacherBoundClasses(editingUserId.value)
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  }
}

async function handleUnbindTeacherClass(classId: string) {
  if (!editingUserId.value) return
  await schoolApi.unbindTeacherClass(editingUserId.value, classId)
  ElMessage.success('移除成功')
  await loadTeacherBoundClasses(editingUserId.value)
}

async function toggleActive(row: any) {
  await userApi.update(row.id, { is_active: !row.is_active })
  ElMessage.success('操作成功')
  fetchUsers()
}

async function handleDelete(id: string) {
  await ElMessageBox.confirm('确定删除该用户？此操作不可恢复', '提示', { type: 'warning' })
  try {
    await userApi.delete(id)
    ElMessage.success('删除成功')
    fetchUsers()
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '删除失败'))
  }
}
</script>
