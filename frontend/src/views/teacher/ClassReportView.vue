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
            <template #header>成绩分布</template>
            <el-table :data="report.score_distribution" stripe>
              <el-table-column prop="range" label="分数段" />
              <el-table-column prop="count" label="人数" />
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
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { schoolApi, scoreApi, reportApi, userApi } from '@/api'
import { useAuthStore } from '@/stores/auth'
import BarChart from '@/components/charts/BarChart.vue'
import { semesterLabel, classLabel } from '@/utils/semester'

const router = useRouter()

const auth = useAuthStore()
const classes = ref<any[]>([])
const semesters = ref<any[]>([])
const selectedClass = ref<string | null>(null)
const selectedSemester = ref<string | null>(null)
const report = ref<any>(null)
const studentNameMap = ref<Record<string, string>>({})

function classOptionLabel(c: any): string {
  return c.school_name ? `${c.school_name} · ${classLabel(c)}` : classLabel(c)
}

onMounted(async () => {
  semesters.value = (await scoreApi.semesters()).data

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
  await fetchReport()
}

async function fetchReport() {
  if (!selectedClass.value) return
  const { data } = await reportApi.class(
    selectedClass.value,
    selectedSemester.value ? { semester_id: selectedSemester.value } : undefined
  )
  report.value = data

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
