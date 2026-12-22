<template>
  <v-chart class="w-full" :style="{ height }" :option="option" autoresize />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, MarkPointComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([LineChart, GridComponent, TooltipComponent, LegendComponent, MarkPointComponent, CanvasRenderer])

interface Record {
  date: string
  exam_type: string
  score: number
}

const props = withDefaults(defineProps<{
  records: Record[]
  height?: string
}>(), { height: 'clamp(220px, 60vw, 260px)' })

const option = computed(() => {
  const sorted = [...props.records].sort((a, b) => (a.date || '').localeCompare(b.date || ''))

  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: any) => {
        const idx = params[0].dataIndex
        const r = sorted[idx]
        return `${r.date || '—'}<br/>${r.exam_type || '考试'}: <b>${r.score}</b> 分`
      },
    },
    grid: { left: '3%', right: '4%', bottom: '12%', top: '16%', containLabel: true },
    xAxis: {
      type: 'category',
      data: sorted.map(r => r.date || '—'),
      boundaryGap: false,
      axisLabel: { rotate: 30, fontSize: 11 },
    },
    yAxis: { type: 'value', min: 0 },
    series: [
      {
        type: 'line',
        smooth: true,
        symbolSize: 8,
        data: sorted.map(r => r.score),
        label: {
          show: true,
          position: 'top',
          formatter: (params: any) => sorted[params.dataIndex].exam_type || '',
          fontSize: 11,
          color: '#666',
        },
        markPoint: {
          data: [
            { type: 'max', name: '最高分' },
            { type: 'min', name: '最低分' },
          ],
        },
        lineStyle: { width: 2 },
        areaStyle: { opacity: 0.08 },
      },
    ],
  }
})
</script>
