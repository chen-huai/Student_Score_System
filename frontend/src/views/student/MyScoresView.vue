<template>
  <div class="p-3 sm:p-4 space-y-4">
    <h2 class="text-lg sm:text-xl font-bold">我的成绩</h2>

    <div class="flex flex-wrap gap-2">
      <el-select v-model="selectedSemester" placeholder="全部学期" clearable class="w-full sm:w-44" @change="onFilterChange">
        <el-option v-for="s in semesters" :key="s.id" :label="semesterLabel(s.year, s.term)" :value="s.id" />
      </el-select>
      <el-select v-model="selectedSubject" placeholder="全部学科" clearable class="w-full sm:w-36" @change="onFilterChange">
        <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
      </el-select>
    </div>

    <el-table :data="scores" stripe v-loading="loading">
      <el-table-column label="学科">
        <template #default="{ row }">{{ row.subject?.name }}</template>
      </el-table-column>
      <el-table-column label="学期">
        <template #default="{ row }">{{ semesterLabel(row.semester?.year, row.semester?.term) }}</template>
      </el-table-column>
      <el-table-column prop="exam_type" label="类型" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.exam_type" size="small" type="info">{{ row.exam_type }}</el-tag>
          <span v-else class="text-gray-400">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="exam_date" label="考试日期" width="110" />
      <el-table-column prop="score" label="成绩" width="90">
        <template #default="{ row }">
          <el-tag :type="row.score >= 90 ? 'success' : row.score >= 60 ? 'warning' : 'danger'">
            {{ row.score }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="rank_in_class" label="班级排名" width="90" />
      <el-table-column prop="note" label="备注" show-overflow-tooltip />
    </el-table>

    <el-pagination
      v-model:current-page="page"
      :page-size="50"
      :total="total"
      layout="total, prev, pager, next"
      @current-change="fetchScores"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { scoreApi } from '@/api'
import { semesterLabel, pickDefaultSemesterId } from '@/utils/semester'

const auth = useAuthStore()
const scores = ref<any[]>([])
const semesters = ref<any[]>([])
const subjects = ref<any[]>([])
const loading = ref(false)
const selectedSemester = ref<string | null>(null)
const selectedSubject = ref<string | null>(null)
const page = ref(1)
const total = ref(0)

onMounted(async () => {
  const [semRes, subRes] = await Promise.allSettled([scoreApi.semesters(), scoreApi.subjects()])
  if (semRes.status === 'fulfilled') semesters.value = semRes.value.data
  if (subRes.status === 'fulfilled') subjects.value = subRes.value.data
  // 根据入学年份默认当前学期（如 2024 入学 -> 当前三年级上学期）
  selectedSemester.value = pickDefaultSemesterId(semesters.value, auth.userInfo?.enrollment_year)
  await fetchScores()
})

function onFilterChange() {
  page.value = 1
  fetchScores()
}

async function fetchScores() {
  loading.value = true
  try {
    const { data } = await scoreApi.studentScores(auth.userInfo!.id, {
      page: page.value,
      semester_id: selectedSemester.value || undefined,
      subject_id: selectedSubject.value || undefined,
    })
    scores.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}
</script>
