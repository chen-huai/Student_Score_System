<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <h2 class="text-lg sm:text-xl font-bold">学校管理</h2>
      <el-button type="primary" :icon="Plus" @click="openDialog()">新增学校</el-button>
    </div>

    <el-table :data="schools" stripe v-loading="loading">
      <el-table-column prop="name" label="学校名称" min-width="120" />
      <el-table-column prop="code" label="学校编码" width="120" />
      <el-table-column prop="address" label="地址" min-width="150" show-overflow-tooltip />
      <el-table-column prop="phone" label="联系电话" width="130" />
      <el-table-column label="状态" width="80">
        <template #default="{ row }">
          <el-tag :type="row.is_active ? 'success' : 'danger'">
            {{ row.is_active ? '正常' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-dropdown trigger="click" @command="(cmd: string) => handleSchoolCommand(cmd, row)">
            <el-button type="primary" text>
              操作<el-icon class="el-icon--right"><arrow-down /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑</el-dropdown-item>
                <el-dropdown-item command="classes">班级管理</el-dropdown-item>
                <el-dropdown-item command="delete">删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </template>
      </el-table-column>
    </el-table>

    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑学校' : '新增学校'" width="500px">
      <el-form :model="form" ref="formRef" label-width="80px">
        <el-form-item label="学校名称" prop="name" :rules="[{ required: true, message: '请输入学校名称' }]">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="学校编码"><el-input v-model="form.code" /></el-form-item>
        <el-form-item label="地址"><el-input v-model="form.address" /></el-form-item>
        <el-form-item label="联系电话"><el-input v-model="form.phone" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance } from 'element-plus'
import { Plus, ArrowDown } from '@element-plus/icons-vue'
import { schoolApi } from '@/api'
import { extractErrorMessage } from '@/utils/error'

const router = useRouter()
const schools = ref<any[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const form = reactive({ name: '', code: '', address: '', phone: '' })

onMounted(fetchSchools)

async function fetchSchools() {
  loading.value = true
  try {
    const { data } = await schoolApi.list()
    schools.value = data.items
  } finally {
    loading.value = false
  }
}

function openDialog(row?: any) {
  editingId.value = row?.id ?? null
  Object.assign(form, { name: row?.name || '', code: row?.code || '', address: row?.address || '', phone: row?.phone || '' })
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!await formRef.value?.validate().catch(() => false)) return
  submitting.value = true
  try {
    if (editingId.value) {
      await schoolApi.update(editingId.value, form)
    } else {
      await schoolApi.create(form)
    }
    ElMessage.success('操作成功')
    dialogVisible.value = false
    fetchSchools()
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id: string) {
  await ElMessageBox.confirm('确定删除该学校？', '提示', { type: 'warning' })
  await schoolApi.delete(id)
  ElMessage.success('删除成功')
  fetchSchools()
}

function goClasses(schoolId: string) {
  router.push(`/admin/schools/${schoolId}/classes`)
}

function handleSchoolCommand(cmd: string, row: any) {
  if (cmd === 'edit') openDialog(row)
  else if (cmd === 'classes') goClasses(row.id)
  else if (cmd === 'delete') handleDelete(row.id)
}
</script>
