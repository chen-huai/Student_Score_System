<template>
  <div class="p-3 sm:p-4 space-y-4">
    <h2 class="text-lg sm:text-xl font-bold">成绩录入</h2>

    <!-- 批次信息（班级、学科、学期、考试类型、考试日期） -->
    <el-card>
      <el-row :gutter="12" class="mb-3 mobile-row-gap">
        <el-col :xs="24" :sm="12" :md="8">
          <div class="text-sm text-gray-500 mb-1">班级</div>
          <el-select v-model="selectedClass" placeholder="选择班级" class="w-full" @change="fetchClassStudents">
            <el-option
              v-for="c in classes"
              :key="c.id"
              :label="c.school_name ? `${c.school_name} · ${classLabel(c)}` : classLabel(c)"
              :value="c.id"
            />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <div class="text-sm text-gray-500 mb-1">学科</div>
          <el-select v-model="selectedSubject" placeholder="选择学科" class="w-full">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <div class="text-sm text-gray-500 mb-1">学期</div>
          <el-select v-model="selectedSemester" placeholder="选择学期" class="w-full">
            <el-option v-for="s in semesters" :key="s.id" :label="semesterLabel(s.year, s.term)" :value="s.id" />
          </el-select>
        </el-col>
      </el-row>
      <el-row :gutter="12" class="mobile-row-gap">
        <el-col :xs="24" :sm="12" :md="8">
          <div class="text-sm text-gray-500 mb-1">考试类型 <span class="text-red-500">*</span></div>
          <el-select v-model="selectedExamType" placeholder="选择考试类型" class="w-full">
            <el-option label="小测" value="小测" />
            <el-option label="月考" value="月考" />
            <el-option label="期中考" value="期中考" />
            <el-option label="期末考" value="期末考" />
            <el-option label="模拟考" value="模拟考" />
            <el-option label="联考" value="联考" />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="8">
          <div class="text-sm text-gray-500 mb-1">考试日期 <span class="text-red-500">*</span></div>
          <el-date-picker
            v-model="selectedExamDate"
            type="date"
            placeholder="选择日期"
            class="w-full"
            format="YYYY-MM-DD"
            value-format="YYYY-MM-DD"
          />
        </el-col>
      </el-row>
      <div class="flex flex-wrap items-center gap-2 mt-3">
        <el-button size="small" @click="downloadTemplate">下载导入模板</el-button>
        <el-upload
          :show-file-list="false"
          accept=".xlsx,.xlsm"
          :http-request="handleImport"
          :disabled="importing"
        >
          <el-button type="success" size="small" :loading="importing" :disabled="importing">
            Excel 导入成绩
          </el-button>
        </el-upload>
        <span class="text-xs text-gray-400">
          模板含可导入学生名单，用户名/班级/学科/学期/考试类型支持下拉选择；每行可填不同学科/学期/考试，留空列使用上方当前选择
        </span>
      </div>
    </el-card>

    <!-- 成绩录入表格 -->
    <el-card v-if="selectedClass && selectedSubject && selectedSemester && selectedExamType && selectedExamDate">
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span>
            批量录入 · {{ selectedExamType }} · {{ selectedExamDate }} · {{ students.length }} 名学生
          </span>
          <el-button type="primary" :loading="submitting" class="w-full sm:w-auto" @click="handleBatchSubmit">提交所有成绩</el-button>
        </div>
      </template>

      <el-empty v-if="students.length === 0 && !loadingStudents" description="该班级暂无学生，请先在用户管理中分配班级" />
      <div v-else-if="loadingStudents" class="text-center py-8 text-gray-400">加载学生中...</div>

      <el-table v-else :data="students" stripe>
        <el-table-column label="姓名" min-width="110">
          <template #default="{ row }">
            <span class="font-medium">{{ row.real_name || row.username }}</span>
            <span v-if="row.real_name" class="text-gray-400 text-xs ml-1">({{ row.username }})</span>
          </template>
        </el-table-column>
        <el-table-column label="级数" width="70">
          <template #default="{ row }">
            <span v-if="row.enrollment_year" class="text-sm">{{ row.enrollment_year }}级</span>
            <span v-else class="text-gray-400">—</span>
          </template>
        </el-table-column>
        <el-table-column label="成绩" width="170">
          <template #default="{ row }">
            <el-input-number
              v-model="scoreMap[row.student_id]"
              :min="0"
              :max="150"
              :precision="1"
              controls-position="right"
              class="w-full"
            />
          </template>
        </el-table-column>
        <el-table-column label="备注">
          <template #default="{ row }">
            <el-input v-model="noteMap[row.student_id]" placeholder="备注（选填）" />
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-empty v-else description="请填写班级、学科、学期、考试类型和考试日期后录入成绩" />

    <!-- 导入结果弹窗 -->
    <el-dialog v-model="importResultVisible" title="导入结果" width="560px">
      <div class="mb-3 text-sm">
        共处理 {{ importResult.total }} 行：新增
        <span class="text-green-600 font-semibold">{{ importResult.created }}</span> 条，更新
        <span class="text-blue-600 font-semibold">{{ importResult.updated }}</span> 条，失败
        <span class="text-red-600 font-semibold">{{ importResult.errors.length }}</span> 条
      </div>
      <el-table v-if="importResult.errors.length" :data="importResult.errors" size="small" max-height="280" border>
        <el-table-column prop="row" label="Excel 行号" width="100" />
        <el-table-column prop="message" label="失败原因" />
      </el-table>
      <template #footer>
        <el-button type="primary" @click="importResultVisible = false">知道了</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { schoolApi, scoreApi, userApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { semesterLabel, classLabel } from '@/utils/semester'
import { extractErrorMessage } from '@/utils/error'

const auth = useAuthStore()
const classes = ref<any[]>([])
const subjects = ref<any[]>([])
const semesters = ref<any[]>([])
const students = ref<any[]>([])
const selectedClass = ref<string | null>(null)
const selectedSubject = ref<string | null>(null)
const selectedSemester = ref<string | null>(null)
const selectedExamType = ref<string | null>(null)
const selectedExamDate = ref<string | null>(null)
const scoreMap = reactive<Record<string, number>>({})
const noteMap = reactive<Record<string, string>>({})
const submitting = ref(false)
const loadingStudents = ref(false)
const importing = ref(false)
const importResultVisible = ref(false)
const importResult = ref<{
  total: number
  created: number
  updated: number
  errors: { row: number; message: string }[]
}>({ total: 0, created: 0, updated: 0, errors: [] })

onMounted(async () => {
  const [subjectsRes, semestersRes] = await Promise.allSettled([
    scoreApi.subjects(),
    scoreApi.semesters(),
  ])
  if (subjectsRes.status === 'fulfilled') subjects.value = subjectsRes.value.data
  if (semestersRes.status === 'fulfilled') semesters.value = semestersRes.value.data

  if (auth.hasRole('super_admin') || auth.hasRole('school_admin')) {
    const schoolsRes = await schoolApi.list()
    for (const school of schoolsRes.data.items) {
      const { data } = await schoolApi.classes(school.id)
      classes.value.push(...data.map((c: any) => ({ ...c, school_name: school.name })))
    }
  } else {
    const teacherClassesRes = await schoolApi.teacherClasses(auth.userInfo!.id)
    if (teacherClassesRes.data.length > 0) {
      let schoolMap: Record<string, string> = {}
      try {
        const schoolsRes = await schoolApi.teacherSchools(auth.userInfo!.id)
        for (const s of schoolsRes.data) schoolMap[s.id] = s.name
      } catch {}
      classes.value = teacherClassesRes.data.map((c: any) => ({
        ...c,
        school_name: schoolMap[c.school_id] || '',
      }))
    } else {
      try {
        const schoolsRes = await schoolApi.teacherSchools(auth.userInfo!.id)
        for (const school of schoolsRes.data) {
          const { data } = await schoolApi.classes(school.id)
          classes.value.push(...data.map((c: any) => ({ ...c, school_name: school.name })))
        }
      } catch {}
    }
  }
})

async function fetchClassStudents() {
  if (!selectedClass.value) return
  students.value = []
  loadingStudents.value = true
  try {
    const { data } = await schoolApi.classStudents(selectedClass.value)
    if (!data.length) return

    const ids = data.map((s: any) => s.student_id)
    const infoRes = await userApi.batchInfo(ids)
    const infoMap: Record<string, any> = {}
    for (const u of infoRes.data) infoMap[u.id] = u

    students.value = data.map((s: any) => ({
      student_id: s.student_id,
      username: infoMap[s.student_id]?.username || s.student_id,
      real_name: infoMap[s.student_id]?.real_name || null,
      enrollment_year: infoMap[s.student_id]?.enrollment_year || null,
    }))
  } finally {
    loadingStudents.value = false
  }
}

async function handleBatchSubmit() {
  const scores = students.value
    .filter((s: any) => scoreMap[s.student_id] !== undefined)
    .map((s: any) => ({
      student_id: s.student_id,
      class_id: selectedClass.value,
      subject_id: selectedSubject.value,
      semester_id: selectedSemester.value,
      score: scoreMap[s.student_id],
      exam_type: selectedExamType.value,
      exam_date: selectedExamDate.value,
      note: noteMap[s.student_id] || null,
    }))

  if (!scores.length) {
    ElMessage.warning('请至少填写一名学生的成绩')
    return
  }

  submitting.value = true
  try {
    await scoreApi.batchCreate(scores)
    ElMessage.success(`成功录入 ${scores.length} 条成绩`)
    Object.keys(scoreMap).forEach(k => delete scoreMap[k])
    Object.keys(noteMap).forEach(k => delete noteMap[k])
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '录入失败'))
  } finally {
    submitting.value = false
  }
}

async function downloadTemplate() {
  try {
    const res = await scoreApi.importTemplate()
    const blob = new Blob([res.data], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = '成绩导入模板.xlsx'
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '模板下载失败'))
  }
}

async function handleImport(options: any) {
  const file: File | undefined = options?.file
  if (!file) return

  const formData = new FormData()
  formData.append('file', file)
  // 页面已选的批次信息作为默认值，Excel 中对应列留空时使用
  if (selectedClass.value) formData.append('class_id', selectedClass.value)
  if (selectedSubject.value) formData.append('subject_id', selectedSubject.value)
  if (selectedSemester.value) formData.append('semester_id', selectedSemester.value)
  if (selectedExamType.value) formData.append('exam_type', selectedExamType.value)
  if (selectedExamDate.value) formData.append('exam_date', selectedExamDate.value)

  importing.value = true
  try {
    const { data } = await scoreApi.importScores(formData)
    importResult.value = {
      total: data.total ?? 0,
      created: data.created ?? 0,
      updated: data.updated ?? 0,
      errors: data.errors ?? [],
    }
    importResultVisible.value = true
    if (importResult.value.created || importResult.value.updated) {
      ElMessage.success(`导入完成：新增 ${importResult.value.created} 条，更新 ${importResult.value.updated} 条`)
    }
  } catch (e: any) {
    ElMessage.error(extractErrorMessage(e, '导入失败'))
  } finally {
    importing.value = false
  }
}
</script>
