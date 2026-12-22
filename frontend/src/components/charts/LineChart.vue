<template>
  <v-chart class="w-full" :style="{ height }" :option="option" autoresize />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

interface SeriesData {
  subject: string
  data: { semester: string; score: number }[]
}

const props = withDefaults(defineProps<{
  seriesList: SeriesData[]
  height?: string
}>(), { height: 'clamp(240px, 70vw, 320px)' })

const option = computed(() => {
  const semesterSet = new Set<string>()
  props.seriesList.forEach(s => s.data.forEach(d => semesterSet.add(d.semester)))
  const semesters = Array.from(semesterSet).sort()

  return {
    tooltip: { trigger: 'axis' },
    legend: { type: 'scroll', data: props.seriesList.map(s => s.subject), bottom: 0 },
    grid: { left: '3%', right: '4%', bottom: '18%', containLabel: true },
    xAxis: { type: 'category', data: semesters, boundaryGap: false },
    yAxis: { type: 'value', min: 0 },
    series: props.seriesList.map(s => ({
      name: s.subject,
      type: 'line',
      smooth: true,
      data: semesters.map(sem => {
        const found = s.data.find(d => d.semester === sem)
        return found?.score ?? null
      }),
    })),
  }
})
</script>
