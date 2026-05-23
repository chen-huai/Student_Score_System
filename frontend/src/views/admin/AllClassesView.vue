<template>
  <div class="p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <h2 class="text-xl font-bold">班级管理</h2>
      <div class="flex items-center gap-2 flex-wrap">
        <el-select v-model="selectedSchool" placeholder="选择学校" class="w-48" clearable @change="fetchClasses">
          <el-option v-for="s in schools" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button type="primary" :icon="Plus" :disabled="!selectedSchool" @click="openDialog()">新增班级</el-button>
      </div>
    </div>

    <el-table :data="classes" stripe v-loading="loading">
      <el-table-column label="届次" width="80">
        <template #default="{ row }">{{ row.year }}届</template>
      </el-table-column>
      <el-table-column prop="school_type" label="学段" width="70" />
      <el-table-column prop="name" label="班级名称" min-width="120" />
      <el-table-column label="操作" width="120">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="handleDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-empty v-if="!selectedSchool" description="请先选择学校" />

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑班级' : '新增班级'" width="440px">
      <el-form :model="form" ref="formRef" label-width="90px">
        <el-form-item
          label="届次年份"
          prop="year"
          :rules="[{ required: true, message: '请输入届次年份' }]"
        >
          <el-input-number v-model="form.year" :min="2000" :max="2050" class="w-full" controls-position="right" />
          <div class="text-xs text-gray-400 mt-1">该届学生入读当前学段的年份，如 2024（2024年9月入学）</div>
        </el-form-item>
        <el-form-item label="学段" prop="school_type" :rules="[{ required: true }]">
          <el-radio-group v-model="form.school_type">
            <el-radio-button value="小学">小学</el-radio-button>
            <el-radio-button value="初中">初中</el-radio-button>
            <el-radio-button value="高中">高中</el-radio-button>
          </el-radio-group>
          <div class="text-xs text-gray-400 mt-1">
            {{ schoolTypeHint }}
          </div>
        </el-form-item>
        <el-form-item label="班级名称" prop="name" :rules="[{ required: true, message: '请输入班级名称' }]">
          <el-input v-model="form.name" placeholder="如：二班、实验班" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive, computed } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { schoolApi } from '@/api'

const SCHOOL_TYPE_YEARS: Record<string, number> = { 小学: 6, 初中: 3, 高中: 3 }

const schools = ref<any[]>([])
const classes = ref<any[]>([])
const loading = ref(false)
const selectedSchool = ref<string | null>(null)
const dialogVisible = ref(false)
const submitting = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const form = reactive({ name: '', year: new Date().getFullYear(), school_type: '小学' })

const schoolTypeHint = computed(() => {
  const y = SCHOOL_TYPE_YEARS[form.school_type]
  return `${form.school_type}共 ${y} 年，该班级使用期间无需新建，学期变化时自动区分年级`
})

onMounted(async () => {
  const { data } = await schoolApi.list()
  schools.value = data.items
  if (schools.value.length > 0) {
    selectedSchool.value = schools.value[0].id
    fetchClasses()
  }
})

async function fetchClasses() {
  if (!selectedSchool.value) { classes.value = []; return }
  loading.value = true
  try {
    const { data } = await schoolApi.classes(selectedSchool.value)
    classes.value = data
  } finally {
    loading.value = false
  }
}

function openDialog(row?: any) {
  editingId.value = row?.id ?? null
  Object.assign(form, {
    name: row?.name || '',
    year: row?.year || new Date().getFullYear(),
    school_type: row?.school_type || '小学',
  })
  dialogVisible.value = true
}

async function handleSubmit() {
  if (!await formRef.value?.validate().catch(() => false)) return
  submitting.value = true
  try {
    if (editingId.value) {
      await schoolApi.updateClass(editingId.value, form)
    } else {
      await schoolApi.createClass(selectedSchool.value!, form)
    }
    ElMessage.success('操作成功')
    dialogVisible.value = false
    fetchClasses()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id: string) {
  await ElMessageBox.confirm('确定删除该班级？删除后该班级的所有成绩记录也将失效', '提示', { type: 'warning' })
  await schoolApi.deleteClass(id)
  ElMessage.success('删除成功')
  fetchClasses()
}
</script>
