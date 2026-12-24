<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <h2 class="text-lg sm:text-xl font-bold">班级报表</h2>
      <div class="flex flex-wrap gap-2 w-full sm:w-auto">
        <el-select v-model="selectedClass" placeholder="选择班级" class="w-full sm:w-64" @change="onClassChange">
          <el-option v-for="c in classes" :key="c.id" :label="classOptionLabel(c)" :value="c.id" />
        </el-select>
        <el-select v-model="selectedSemester" placeholder="全部学期" clearable class="w-full sm:w-44" @change="fetchReport">
          <el-option v-for="s in semesters" :key="s.id" :label="semesterLabel(s.year, s.term)" :value="s.id" />

        </el-select>
      </div>
    </div>

    <template v-if="report">
      <!-- 各科平均分 -->
      <el-card>
        <template #header>各科平均分对比</template>
        <BarChart
          :categories="report.subject_avg.map((s: any) => s.subject)"
          :series="[
            { name: '平均分', data: report.subject_avg.map((s: any) => s.avg) },
            { name: '最高分', data: report.subject_avg.map((s: any) => s.max) },
            { name: '最低分', data: report.subject_avg.map((s: any) => s.min) },
          ]"
        />
      </el-card>

      <el-row :gutter="16">
        <!-- 成绩分布 -->
        <el-col :xs="24" :md="10">
          <el-card>
            <template #header>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span>成绩分布（按学科）</span>
                <el-select
                  v-if="distributionOptions.length"
                  v-model="distSubject"
                  size="small"
                  class="w-32"
                >
                  <el-option
                    v-for="d in distributionOptions"
                    :key="d.subject"
                    :label="d.subject"
                    :value="d.subject"
                  />
                </el-select>
              </div>
            </template>
            <div v-if="currentDistribution" class="text-sm text-gray-500 mb-2">
              {{ currentDistribution.subject }} · 共 {{ currentDistribution.total }} 条成绩
            </div>
            <el-table :data="currentDistribution?.ranges || []" stripe>
              <el-table-column prop="range" label="分数段" />
              <el-table-column prop="count" label="数量" />
              <el-table-column label="占比" width="90">
                <template #default="{ row }">
                  {{ currentDistribution?.total ? ((row.count / currentDistribution.total) * 100).toFixed(1) + '%' : '0%' }}
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>

        <!-- 综合排名 -->
        <el-col :xs="24" :md="14">
          <el-card>
            <template #header>综合排名（前20）</template>
            <el-table :data="report.student_ranking.slice(0, 20)" stripe>
              <el-table-column prop="rank" label="排名" width="70" />
              <el-table-column label="姓名" min-width="120">
                <template #default="{ row }">
                  <el-button
                    text
                    type="primary"
                    size="small"
                    @click="router.push(`/teacher/report/student/${row.student_id}`)"
                  >
                    {{ studentNameMap[row.student_id] || '—' }}
                  </el-button>
                </template>
              </el-table-column>
              <el-table-column prop="total" label="总分" width="90" />
            </el-table>
          </el-card>
        </el-col>
      </el-row>
    </template>
    <el-empty v-else description="请选择班级查看报表" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { schoolApi, scoreApi, reportApi, userApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import BarChart from '@/components/charts/BarChart.vue'
import { semesterLabel, classLabel, pickDefaultSemesterId } from '@/utils/semester'

const router = useRouter()

const auth = useAuthStore()
const classes = ref<any[]>([])
const semesters = ref<any[]>([])
const selectedClass = ref<string | null>(null)
const selectedSemester = ref<string | null>(null)
const report = ref<any>(null)
const studentNameMap = ref<Record<string, string>>({})
const distSubject = ref<string | null>(null)

const distributionOptions = computed(() => report.value?.score_distribution || [])
const currentDistribution = computed(() => {
  const list = distributionOptions.value
  if (!list.length) return null
  return list.find((d: any) => d.subject === distSubject.value) || list[0]
})

function classOptionLabel(c: any): string {
  return c.school_name ? `${c.school_name} · ${classLabel(c)}` : classLabel(c)
}

onMounted(async () => {
  try {
    semesters.value = (await scoreApi.semesters()).data
  } catch {}

  if (auth.hasRole('student')) {
    // 学生只显示自己所在的班级，并默认选中班级和当前学期
    try {
      const { data } = await schoolApi.studentClasses(auth.userInfo!.id)
      classes.value = data.map((c: any) => ({ ...c, school_name: c.school_name || '' }))
    } catch {}
    selectedSemester.value = pickDefaultSemesterId(semesters.value, auth.userInfo?.enrollment_year)
    if (classes.value.length) {
      selectedClass.value = classes.value[0].id
      await fetchReport()
    }
    return
  }

  if (auth.hasRole('super_admin') || auth.hasRole('school_admin')) {
    const schoolsRes = await schoolApi.list()
    for (const school of schoolsRes.data.items) {
      const { data } = await schoolApi.classes(school.id)
      classes.value.push(...data.map((c: any) => ({ ...c, school_name: school.name })))
    }
  } else {
    // 优先显示教师带领的班级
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

async function onClassChange() {
  report.value = null
  studentNameMap.value = {}
  distSubject.value = null
  await fetchReport()
}

async function fetchReport() {
  if (!selectedClass.value) return
  const { data } = await reportApi.class(
    selectedClass.value,
    selectedSemester.value ? { semester_id: selectedSemester.value } : undefined
  )
  report.value = data
  const dist = data.score_distribution || []
  if (!dist.some((d: any) => d.subject === distSubject.value)) {
    distSubject.value = dist[0]?.subject || null
  }

  // 获取排名学生姓名
  if (data.student_ranking?.length > 0) {
    const ids = data.student_ranking.slice(0, 20).map((r: any) => r.student_id)
    try {
      const { data: userInfos } = await userApi.batchInfo(ids)
      const map: Record<string, string> = {}
      for (const u of userInfos) map[u.id] = u.real_name || u.username
      studentNameMap.value = map
    } catch {}
  }
}
</script>
