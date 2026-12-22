<template>
  <div class="p-3 sm:p-4 space-y-4">
    <h2 class="text-lg sm:text-xl font-bold">班级成绩查询</h2>

    <!-- 筛选栏 -->
    <el-card>
      <el-row :gutter="12" class="mobile-row-gap">
        <el-col :xs="24" :sm="12" :md="6">
          <div class="text-sm text-gray-500 mb-1">班级</div>
          <el-select v-model="selectedClass" placeholder="选择班级" class="w-full" @change="onClassChange">
            <el-option v-for="c in classes" :key="c.id"
              :label="c.school_name ? `${c.school_name} · ${classLabel(c)}` : classLabel(c)"
              :value="c.id" />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <div class="text-sm text-gray-500 mb-1">学期</div>
          <el-select v-model="selectedSemester" placeholder="全部学期" clearable class="w-full" @change="fetchScores">
            <el-option v-for="s in semesters" :key="s.id" :label="semesterLabel(s.year, s.term)" :value="s.id" />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <div class="text-sm text-gray-500 mb-1">学科</div>
          <el-select v-model="selectedSubject" placeholder="全部学科" clearable class="w-full" @change="fetchScores">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-col>
        <el-col :xs="24" :sm="12" :md="6">
          <div class="text-sm text-gray-500 mb-1">搜索学生</div>
          <el-input v-model="studentKeyword" placeholder="输入姓名/用户名" clearable />
        </el-col>
      </el-row>
    </el-card>

    <!-- 学科汇总（按学生×学科的网格） -->
    <el-card v-if="selectedClass && subjectGrid.length">
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span>学生成绩汇总（各科平均分）</span>
          <el-radio-group v-model="gridMode" size="small">
            <el-radio-button value="avg">均分</el-radio-button>
            <el-radio-button value="count">次数</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <el-table :data="filteredGrid" stripe border size="small" max-height="360">
        <el-table-column label="姓名" min-width="100" fixed>
          <template #default="{ row }">
            <el-button text type="primary" size="small"
              @click="router.push(`/teacher/report/student/${row.student_id}`)">
              {{ row.name }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column
          v-for="sub in allSubjects"
          :key="sub"
          :label="sub"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <template v-if="row.subjects[sub] !== undefined">
              <el-tag
                v-if="gridMode === 'avg'"
                :type="row.subjects[sub].avg >= 90 ? 'success' : row.subjects[sub].avg >= 60 ? 'warning' : 'danger'"
                size="small"
              >{{ row.subjects[sub].avg }}</el-tag>
              <span v-else class="text-gray-500 text-xs">{{ row.subjects[sub].count }}次</span>
            </template>
            <span v-else class="text-gray-300">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 成绩明细列表 -->
    <el-card v-if="selectedClass">
      <template #header>
        <div class="flex items-center justify-between">
          <span>成绩明细（{{ filteredScores.length }} 条）</span>
        </div>
      </template>
      <el-empty v-if="!filteredScores.length && !loadingScores" description="暂无成绩数据" />
      <el-table v-else :data="pagedScores" stripe v-loading="loadingScores" size="small">
        <el-table-column label="学生" min-width="110">
          <template #default="{ row }">
            <el-button text type="primary" size="small"
              @click="router.push(`/teacher/report/student/${row.student_id}`)">
              {{ studentNameMap[row.student_id] || '—' }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column label="学科" width="80">
          <template #default="{ row }">{{ row.subject?.name }}</template>
        </el-table-column>
        <el-table-column label="学期" min-width="130">
          <template #default="{ row }">{{ semesterLabel(row.semester?.year, row.semester?.term) }}</template>
        </el-table-column>
        <el-table-column prop="exam_type" label="考试类型" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.exam_type" size="small" type="info">{{ row.exam_type }}</el-tag>
            <span v-else class="text-gray-400">—</span>
          </template>
        </el-table-column>
        <el-table-column prop="exam_date" label="考试日期" width="110" />
        <el-table-column label="成绩" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.score >= 90 ? 'success' : row.score >= 60 ? 'warning' : 'danger'">
              {{ row.score }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="rank_in_class" label="排名" width="70" align="center" />
        <el-table-column label="操作" width="70" fixed="right">
          <template #default="{ row }">
            <el-button text type="danger" size="small" @click="handleDelete(row.id)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="detailPage"
        :page-size="pageSize"
        :total="filteredScores.length"
        layout="total, prev, pager, next"
        class="mt-3"
      />
    </el-card>

    <el-empty v-if="!selectedClass" description="请先选择班级" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { schoolApi, scoreApi, userApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import { semesterLabel, classLabel } from '@/utils/semester'

const router = useRouter()
const auth = useAuthStore()

const classes = ref<any[]>([])
const subjects = ref<any[]>([])
const semesters = ref<any[]>([])
const allScores = ref<any[]>([])
const studentNameMap = ref<Record<string, string>>({})
const loadingScores = ref(false)

const selectedClass = ref<string | null>(null)
const selectedSemester = ref<string | null>(null)
const selectedSubject = ref<string | null>(null)
const studentKeyword = ref('')
const gridMode = ref<'avg' | 'count'>('avg')
const detailPage = ref(1)
const pageSize = 50

onMounted(async () => {
  const [subRes, semRes] = await Promise.all([scoreApi.subjects(), scoreApi.semesters()])
  subjects.value = subRes.data
  semesters.value = semRes.data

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
      classes.value = teacherClassesRes.data.map((c: any) => ({ ...c, school_name: schoolMap[c.school_id] || '' }))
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

async function onClassChange() {
  allScores.value = []
  studentNameMap.value = {}
  detailPage.value = 1
  await fetchScores()
}

async function fetchScores() {
  if (!selectedClass.value) return
  loadingScores.value = true
  try {
    const { data } = await scoreApi.classScores(selectedClass.value, {
      page_size: 2000,
      semester_id: selectedSemester.value || undefined,
      subject_id: selectedSubject.value || undefined,
    })
    allScores.value = data.items

    // 批量拉取学生姓名
    const ids = [...new Set(data.items.map((s: any) => s.student_id))] as string[]
    if (ids.length) {
      const { data: users } = await userApi.batchInfo(ids)
      const map: Record<string, string> = {}
      for (const u of users) map[u.id] = u.real_name || u.username
      studentNameMap.value = map
    }
  } finally {
    loadingScores.value = false
  }
}

// 按学生名称过滤
const filteredScores = computed(() => {
  if (!studentKeyword.value) return allScores.value
  const kw = studentKeyword.value.toLowerCase()
  return allScores.value.filter(s => {
    const name = (studentNameMap.value[s.student_id] || '').toLowerCase()
    return name.includes(kw)
  })
})

const pagedScores = computed(() => {
  const start = (detailPage.value - 1) * pageSize
  return filteredScores.value.slice(start, start + pageSize)
})

// 学生×学科 网格数据
const allSubjects = computed(() => {
  const set = new Set<string>()
  allScores.value.forEach(s => { if (s.subject?.name) set.add(s.subject.name) })
  return Array.from(set).sort()
})

const subjectGrid = computed(() => {
  const studentMap: Record<string, { student_id: string; name: string; subjects: Record<string, { scores: number[]; avg: number; count: number }> }> = {}
  for (const s of allScores.value) {
    const sid = s.student_id
    const subName = s.subject?.name
    if (!subName) continue
    if (!studentMap[sid]) {
      studentMap[sid] = { student_id: sid, name: studentNameMap.value[sid] || sid, subjects: {} }
    }
    if (!studentMap[sid].subjects[subName]) {
      studentMap[sid].subjects[subName] = { scores: [], avg: 0, count: 0 }
    }
    studentMap[sid].subjects[subName].scores.push(parseFloat(s.score))
  }
  // 计算均分
  for (const row of Object.values(studentMap)) {
    for (const sub of Object.values(row.subjects)) {
      sub.count = sub.scores.length
      sub.avg = Math.round((sub.scores.reduce((a, b) => a + b, 0) / sub.count) * 10) / 10
    }
  }
  return Object.values(studentMap).sort((a, b) => a.name.localeCompare(b.name, 'zh'))
})

const filteredGrid = computed(() => {
  if (!studentKeyword.value) return subjectGrid.value
  const kw = studentKeyword.value.toLowerCase()
  return subjectGrid.value.filter(r => r.name.toLowerCase().includes(kw))
})

async function handleDelete(scoreId: string) {
  await ElMessageBox.confirm('确定删除该条成绩？', '提示', { type: 'warning' })
  await scoreApi.delete(scoreId)
  ElMessage.success('删除成功')
  await fetchScores()
}
</script>
