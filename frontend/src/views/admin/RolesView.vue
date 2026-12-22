<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <h2 class="text-lg sm:text-xl font-bold">角色权限管理</h2>
      <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增角色</el-button>
    </div>

    <el-row :gutter="16" class="mobile-row-gap">
      <!-- 角色列表 -->
      <el-col :xs="24" :md="8">
        <el-card>
          <template #header>角色列表</template>
          <el-menu :default-active="selectedRoleId" @select="onSelectRole">
            <el-menu-item v-for="role in roles" :key="role.id" :index="role.id">
              <div class="flex items-center justify-between w-full">
                <span>{{ role.display_name }}</span>
                <el-tag size="small" v-if="role.is_system" type="info">系统</el-tag>
                <el-button
                  v-else
                  text
                  type="danger"
                  size="small"
                  @click.stop="handleDeleteRole(role.id)"
                >删除</el-button>
              </div>
            </el-menu-item>
          </el-menu>
        </el-card>
      </el-col>

      <!-- 权限配置 -->
      <el-col :xs="24" :md="16">
        <el-card v-if="selectedRole">
          <template #header>
            <span>{{ selectedRole.display_name }} - 权限配置</span>
          </template>
          <div v-for="resource in groupedPermissions" :key="resource.name" class="mb-4">
            <p class="font-semibold mb-2 text-gray-700">{{ resource.name }}</p>
            <el-checkbox-group v-model="selectedPermIds">
              <el-checkbox
                v-for="perm in resource.perms"
                :key="perm.id"
                :value="perm.id"
                class="mr-4"
              >
                {{ perm.action }}
              </el-checkbox>
            </el-checkbox-group>
          </div>
          <el-button type="primary" :loading="saving" @click="savePermissions">保存权限</el-button>
        </el-card>
        <el-empty v-else description="请选择左侧角色进行权限配置" />
      </el-col>
    </el-row>

    <el-dialog v-model="createDialogVisible" title="新增角色" width="400px">
      <el-form :model="createForm" ref="createFormRef" label-width="80px">
        <el-form-item label="角色标识" prop="name" :rules="[{ required: true }]">
          <el-input v-model="createForm.name" placeholder="如：head_teacher" />
        </el-form-item>
        <el-form-item label="显示名称" prop="display_name" :rules="[{ required: true }]">
          <el-input v-model="createForm.display_name" placeholder="如：班主任" />
        </el-form-item>
        <el-form-item label="说明"><el-input v-model="createForm.description" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleCreateRole">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { roleApi } from '@/api'

const roles = ref<any[]>([])
const allPermissions = ref<any[]>([])
const selectedRoleId = ref<string | null>(null)
const selectedPermIds = ref<string[]>([])
const saving = ref(false)
const createDialogVisible = ref(false)
const createFormRef = ref<FormInstance>()
const createForm = reactive({ name: '', display_name: '', description: '' })

const selectedRole = computed(() => roles.value.find(r => r.id === selectedRoleId.value))

const groupedPermissions = computed(() => {
  const map: Record<string, any[]> = {}
  allPermissions.value.forEach(p => {
    if (!map[p.resource]) map[p.resource] = []
    map[p.resource].push(p)
  })
  return Object.entries(map).map(([name, perms]) => ({ name, perms }))
})

onMounted(async () => {
  const [rolesRes, permsRes] = await Promise.all([roleApi.list(), roleApi.permissions()])
  roles.value = rolesRes.data
  allPermissions.value = permsRes.data
})

function onSelectRole(id: string) {
  selectedRoleId.value = id
  const role = roles.value.find(r => r.id === id)
  selectedPermIds.value = role?.permissions.map((p: any) => p.id) || []
}

async function savePermissions() {
  if (!selectedRoleId.value) return
  saving.value = true
  try {
    await roleApi.updatePermissions(selectedRoleId.value, selectedPermIds.value)
    ElMessage.success('权限保存成功')
    const { data } = await roleApi.list()
    roles.value = data
  } finally {
    saving.value = false
  }
}

function openCreateDialog() {
  Object.assign(createForm, { name: '', display_name: '', description: '' })
  createDialogVisible.value = true
}

async function handleCreateRole() {
  if (!await createFormRef.value?.validate().catch(() => false)) return
  await roleApi.create(createForm)
  ElMessage.success('角色创建成功')
  createDialogVisible.value = false
  const { data } = await roleApi.list()
  roles.value = data
}

async function handleDeleteRole(id: string) {
  await ElMessageBox.confirm('确定删除该角色？', '提示', { type: 'warning' })
  await roleApi.delete(id)
  ElMessage.success('删除成功')
  const { data } = await roleApi.list()
  roles.value = data
  if (selectedRoleId.value === id) selectedRoleId.value = null
}
</script>
