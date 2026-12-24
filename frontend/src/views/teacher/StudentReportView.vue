<template>
  <div class="p-3 sm:p-4 space-y-4">
    <div class="flex items-center justify-between flex-wrap gap-2">
      <div class="flex items-center gap-2">
        <el-button text :icon="ArrowLeft" @click="router.back()" class="shrink-0">返回</el-button>
        <h2 class="text-lg sm:text-xl font-bold">学生个人报表</h2>
      </div>
    </div>

    <!-- 筛选条件 -->
    <el-card>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div>
          <div class="text-sm text-gray-500 mb-1">学期</div>
          <el-select v-model="selectedSemester" placeholder="全部学期" clearable class="w-full">
            <el-option v-for="s in semesters" :key="s.id" :label="semesterLabel(s.year, s.term)" :value="s.id" />
          </el-select>
        </div>
        <div>
          <div class="text-sm text-gray-500 mb-1">学科</div>
          <el-select v-model="selectedSubject" placeholder="全部学科" clearable class="w-full">
            <el-option v-for="s in subjects" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </div>
        <div>
          <div class="text-sm text-gray-500 mb-1">考试类型</div>
          <el-select v-model="selectedExamType" placeholder="全部类型" clearable class="w-full">
            <el-option v-for="t in EXAM_TYPES" :key="t" :label="t" :value="t" />
          </el-select>
        </div>
        <div class="sm:col-span-2">
          <div class="text-sm text-gray-500 mb-1">考试日期范围</div>
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            class="w-full"
          />
        </div>
      </div>
    </el-card>

    <template v-if="report">
      <el-row :gutter="16" class="mobile-row-gap">
        <el-col :xs="24" :md="16">
          <el-card>
            <template #header>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span>成绩趋势</span>
                <el-radio-group v-model="trendMode" size="small">
                  <el-radio-button value="exam">按考试</el-radio-button>
                  <el-radio-button value="semester">按学期</el-radio-button>
                </el-radio-group>
              </div>
            </template>
            <template v-if="trendMode === 'exam'">
              <LineChart
                v-if="report.exam_trend?.categories?.length"
                :categories="report.exam_trend.categories"
                :series-list="report.exam_trend.series"
              />
              <el-empty v-else description="当前条件下暂无数据" />
            </template>
            <template v-else>
              <LineChart v-if="report.line_chart?.length" :series-list="report.line_chart" />
              <el-empty v-else description="当前条件下暂无数据" />
            </template>
          </el-card>
        </el-col>
        <el-col :xs="24" :md="8">
          <el-card>
            <template #header>能力雷达</template>
            <RadarChart v-if="report.subject_radar?.length" :data="report.subject_radar" />
            <el-empty v-else />
          </el-card>
        </el-col>
      </el-row>

      <!-- 平均分 -->
      <el-card>
        <template #header>各科平均分</template>
        <el-table :data="report.avg_scores" stripe>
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
      <el-card v-if="report.subject_details?.length">
        <template #header>各学科成绩详情</template>
        <el-tabs type="border-card">
          <el-tab-pane
            v-for="sub in report.subject_details"
            :key="sub.subject"
            :label="sub.subject"
          >
            <SubjectLineChart :records="sub.records" />
            <el-table :data="sub.records" stripe class="mt-4" size="small">
              <el-table-column label="考试日期" width="120">
                <template #default="{ row }">{{ row.date || '—' }}</template>
              </el-table-column>
              <el-table-column label="考试类型" width="100">
                <template #default="{ row }">{{ row.exam_type || '—' }}</template>
              </el-table-column>
              <el-table-column prop="semester" label="所属学期" min-width="140" />
              <el-table-column label="成绩" width="100">
                <template #default="{ row }">
                  <el-tag :type="row.score >= 90 ? 'success' : row.score >= 60 ? 'warning' : 'danger'">
                    {{ row.score }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column label="备注" min-width="120" show-overflow-tooltip>
                <template #default="{ row }">{{ row.note || '—' }}</template>
              </el-table-column>
            </el-table>
          </el-tab-pane>
        </el-tabs>
      </el-card>
    </template>
    <el-empty v-else description="暂无成绩数据" />
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { reportApi, scoreApi } from '@/api'
import LineChart from '@/components/charts/LineChart.vue'
import RadarChart from '@/components/charts/RadarChart.vue'
import SubjectLineChart from '@/components/charts/SubjectLineChart.vue'
import { semesterLabel } from '@/utils/semester'

const EXAM_TYPES = ['小测', '月考', '期中考', '期末考', '模拟考', '联考']

const route = useRoute()
const router = useRouter()
const studentId = route.params.studentId as string
const report = ref<any>(null)
const semesters = ref<any[]>([])
const subjects = ref<any[]>([])
const selectedSemester = ref<string | null>(null)
const selectedSubject = ref<string | null>(null)
const selectedExamType = ref<string | null>(null)
const dateRange = ref<any>(null)
const trendMode = ref<'exam' | 'semester'>('exam')
let initialized = false

onMounted(async () => {
  const [semRes, subRes] = await Promise.allSettled([scoreApi.semesters(), scoreApi.subjects()])
  if (semRes.status === 'fulfilled') semesters.value = semRes.value.data
  if (subRes.status === 'fulfilled') subjects.value = subRes.value.data

  // 默认不筛选学期/学科/类型，展示全部数据

  initialized = true
  await fetchReport()
})

watch(
  [selectedSemester, selectedSubject, selectedExamType, dateRange],
  () => {
    if (initialized) fetchReport()
  },
  { deep: true }
)

async function fetchReport() {
  const params: Record<string, string> = {}
  if (selectedSemester.value) params.semester_id = selectedSemester.value
  if (selectedSubject.value) params.subject_id = selectedSubject.value
  if (selectedExamType.value) params.exam_type = selectedExamType.value
  if (dateRange.value?.[0]) params.start_date = dateRange.value[0]
  if (dateRange.value?.[1]) params.end_date = dateRange.value[1]
  const { data } = await reportApi.student(studentId, Object.keys(params).length ? params : undefined)
  report.value = data
}
</script>
