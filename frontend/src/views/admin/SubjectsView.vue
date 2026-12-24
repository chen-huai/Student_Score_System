<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between gap-2">
      <div class="min-w-0">
        <h2 class="text-lg sm:text-xl font-bold">学科管理</h2>
        <p class="text-xs sm:text-sm text-gray-400 mt-1">维护成绩录入时可选用的学科</p>
      </div>
      <el-button type="primary" :icon="Plus" class="shrink-0" @click="openDialog()">新增学科</el-button>
    </div>

    <!-- 移动端卡片列表 -->
    <div v-loading="loading" class="md:hidden">
      <div v-if="subjects.length" class="space-y-3">
        <div v-for="row in subjects" :key="row.id" class="class-card">
          <div class="flex items-start justify-between gap-3">
            <div class="min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold text-base text-gray-800">{{ row.name }}</span>
                <el-tag v-if="row.category" size="small" effect="plain">{{ row.category }}</el-tag>
              </div>
              <div class="mt-1.5 text-xs text-gray-500">适用年级：{{ gradeText(row.applicable_grades) }}</div>
              <div v-if="row.description" class="mt-1 text-xs text-gray-400 break-words">{{ row.description }}</div>
            </div>
            <div class="flex items-center shrink-0 -mr-2">
              <el-button text type="primary" size="small" @click="openDialog(row)">编辑</el-button>
              <el-button text type="danger" size="small" @click="handleDelete(row.id)">删除</el-button>
            </div>
          </div>
        </div>
      </div>
      <el-empty v-else-if="!loading" description="暂无学科" :image-size="90">
        <el-button type="primary" :icon="Plus" @click="openDialog()">新增学科</el-button>
      </el-empty>
    </div>

    <!-- 桌面端表格 -->
    <el-table v-if="subjects.length" class="hidden md:block" :data="subjects" stripe v-loading="loading">
      <el-table-column prop="name" label="学科名称" width="140" />
      <el-table-column label="分类" width="100">
        <template #default="{ row }">
          <el-tag v-if="row.category" size="small" effect="plain">{{ row.category }}</el-tag>
          <span v-else class="text-gray-400">—</span>
        </template>
      </el-table-column>
      <el-table-column label="适用年级" min-width="160">
        <template #default="{ row }">{{ gradeText(row.applicable_grades) }}</template>
      </el-table-column>
      <el-table-column prop="description" label="说明" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">{{ row.description || '—' }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button text type="primary" size="small" @click="openDialog(row)">编辑</el-button>
          <el-button text type="danger" size="small" @click="handleDelete(row.id)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-empty v-if="!loading && !subjects.length" class="hidden md:flex" description="暂无学科" :image-size="90">
      <el-button type="primary" :icon="Plus" @click="openDialog()">新增学科</el-button>
    </el-empty>

    <el-dialog v-model="dialogVisible" :title="editingId ? '编辑学科' : '新增学科'" width="460px">
      <el-form :model="form" ref="formRef" label-width="90px">
        <el-form-item label="学科名称" prop="name" :rules="[{ required: true, message: '请输入学科名称', trigger: 'blur' }]">
          <el-input v-model="form.name" placeholder="如：语文、数学" maxlength="50" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" placeholder="请选择（可选）" clearable class="w-full">
            <el-option label="文科" value="文科" />
            <el-option label="理科" value="理科" />
            <el-option label="综合" value="综合" />
          </el-select>
        </el-form-item>
        <el-form-item label="适用年级">
          <el-select
            v-model="form.applicable_grades"
            multiple
            collapse-tags
            collapse-tags-tooltip
            clearable
            placeholder="不选表示全部年级"
            class="w-full"
          >
            <el-option v-for="n in 12" :key="n" :label="`${n}年级`" :value="n" />
          </el-select>
        </el-form-item>
        <el-form-item label="说明">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="可选" maxlength="200" show-word-limit />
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
import { ref, onMounted, reactive } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { scoreApi } from '@/api'
import { extractErrorMessage } from '@/utils/error'

const subjects = ref<any[]>([])
const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const editingId = ref<string | null>(null)
const formRef = ref<FormInstance>()
const form = reactive<{
  name: string
  category: string
  applicable_grades: number[]
  description: string
}>({ name: '', category: '', applicable_grades: [], description: '' })

onMounted(fetchSubjects)

async function fetchSubjects() {
  loading.value = true
  try {
    const { data } = await scoreApi.subjects()
    subjects.value = data
  } finally {
    loading.value = false
  }
}

function gradeText(grades?: number[] | null) {
  if (!grades || !grades.length) return '全部年级'
  const sorted = [...grades].sort((a, b) => a - b)
  const parts: string[] = []
  let start = sorted[0]
  let prev = sorted[0]
  for (let i = 1; i <= sorted.length; i++) {
    const cur = sorted[i]
    if (cur === prev + 1) {
      prev = cur
      continue
    }
    parts.push(start === prev ? `${start}年级` : `${start}-${prev}年级`)
    start = prev = cur
  }
  return parts.join('、')
}

function openDialog(row?: any) {
  editingId.value = row?.id ?? null
  form.name = row?.name || ''
  form.category = row?.category || ''
  form.applicable_grades = row?.applicable_grades ? [...row.applicable_grades] : []
  form.description = row?.description || ''
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

async function handleSubmit() {
  if (!await formRef.value?.validate().catch(() => false)) return
  submitting.value = true
  try {
    const payload = {
      name: form.name.trim(),
      category: form.category || null,
      applicable_grades: form.applicable_grades.length ? form.applicable_grades : null,
      description: form.description || null,
    }
    if (editingId.value) {
      await scoreApi.updateSubject(editingId.value, payload)
    } else {
      await scoreApi.createSubject(payload)
    }
    ElMessage.success('操作成功')
    dialogVisible.value = false
    fetchSubjects()
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '操作失败'))
  } finally {
    submitting.value = false
  }
}

async function handleDelete(id: string) {
  try {
    await ElMessageBox.confirm('确定删除该学科？若已有成绩使用该学科将无法删除', '提示', { type: 'warning' })
  } catch {
    return
  }
  try {
    await scoreApi.deleteSubject(id)
    ElMessage.success('删除成功')
    fetchSubjects()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '删除失败，该学科可能已被成绩记录引用')
  }
}
</script>
