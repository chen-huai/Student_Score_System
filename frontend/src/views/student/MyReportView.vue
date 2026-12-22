<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <h2 class="text-lg sm:text-xl font-bold">我的成绩报表</h2>
      <el-select v-model="selectedSemester" placeholder="选择学期" clearable class="w-full sm:w-48">
        <el-option v-for="s in semesters" :key="s.id" :label="`${s.year}年${s.term}学期`" :value="s.id" />
      </el-select>
    </div>

    <el-row :gutter="16">
      <!-- 折线图 -->
      <el-col :xs="24" :md="16">
        <el-card>
          <template #header>成绩趋势（按学期）</template>
          <LineChart v-if="report?.line_chart?.length" :series-list="report.line_chart" />
          <el-empty v-else description="暂无数据" />
        </el-card>
      </el-col>

      <!-- 雷达图 -->
      <el-col :xs="24" :md="8">
        <el-card>
          <template #header>综合能力雷达图</template>
          <RadarChart v-if="report?.subject_radar?.length" :data="report.subject_radar" />
          <el-empty v-else description="暂无数据" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 平均分 -->
    <el-card>
      <template #header>各科平均分</template>
      <el-table :data="report?.avg_scores || []" stripe>
        <el-table-column prop="subject" label="学科" />
        <el-table-column prop="avg" label="平均分">
          <template #default="{ row }">
            <el-tag :type="row.avg >= 90 ? 'success' : row.avg >= 60 ? 'warning' : 'danger'">
              {{ row.avg }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 各学科成绩详情 -->
    <el-card v-if="report?.subject_details?.length">
      <template #header>各学科成绩详情</template>
      <el-tabs type="border-card">
        <el-tab-pane
          v-for="sub in report.subject_details"
          :key="sub.subject"
          :label="sub.subject"
        >
          <SubjectLineChart :records="sub.records" />
          <el-table :data="sub.records" stripe class="mt-4" size="small">
            <el-table-column prop="date" label="考试日期" width="120" />
            <el-table-column prop="exam_type" label="考试类型" width="100" />
            <el-table-column prop="semester" label="所属学期" min-width="140" />
            <el-table-column label="成绩" width="100">
              <template #default="{ row }">
                <el-tag :type="row.score >= 90 ? 'success' : row.score >= 60 ? 'warning' : 'danger'">
                  {{ row.score }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 排名趋势 -->
    <el-card v-if="report?.rank_trend?.length">
      <template #header>班级排名趋势</template>
      <BarChart
        :categories="report.rank_trend.map((r: any) => r.semester)"
        :series="[{ name: '排名', data: report.rank_trend.map((r: any) => r.rank) }]"
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { reportApi, scoreApi } from '@/api'
import LineChart from '@/components/charts/LineChart.vue'
import RadarChart from '@/components/charts/RadarChart.vue'
import BarChart from '@/components/charts/BarChart.vue'
import SubjectLineChart from '@/components/charts/SubjectLineChart.vue'

const auth = useAuthStore()
const report = ref<any>(null)
const semesters = ref<any[]>([])
const selectedSemester = ref<string | null>(null)

onMounted(async () => {
  const { data } = await scoreApi.semesters()
  semesters.value = data
  await fetchReport()
})

watch(selectedSemester, fetchReport)

async function fetchReport() {
  const { data } = await reportApi.student(
    auth.userInfo!.id,
    selectedSemester.value ? { semester_id: selectedSemester.value } : undefined
  )
  report.value = data
}
</script>
