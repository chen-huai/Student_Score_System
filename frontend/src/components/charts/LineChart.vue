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

interface DataPoint {
  label?: string
  semester?: string
  score: number
}

interface SeriesData {
  subject: string
  data: DataPoint[]
}

const props = withDefaults(defineProps<{
  seriesList: SeriesData[]
  /** 指定横轴分类顺序；不传则按数据出现顺序推导 */
  categories?: string[]
  height?: string
}>(), { height: 'clamp(240px, 70vw, 320px)' })

const keyOf = (d: DataPoint) => d.label ?? d.semester ?? ''

const xCategories = computed<string[]>(() => {
  if (props.categories?.length) return props.categories
  const seen = new Set<string>()
  props.seriesList.forEach(s => s.data.forEach(d => seen.add(keyOf(d))))
  return Array.from(seen)
})

const option = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { type: 'scroll', data: props.seriesList.map(s => s.subject), bottom: 0 },
  grid: { left: '3%', right: '4%', bottom: '18%', containLabel: true },
  xAxis: {
    type: 'category',
    data: xCategories.value,
    boundaryGap: false,
    axisLabel: { rotate: xCategories.value.length > 6 ? 30 : 0, fontSize: 11, interval: 0 },
  },
  yAxis: { type: 'value', min: 0 },
  series: props.seriesList.map(s => ({
    name: s.subject,
    type: 'line',
    smooth: true,
    connectNulls: true,
    data: xCategories.value.map(key => {
      const found = s.data.find(d => keyOf(d) === key)
      return found?.score ?? null
    }),
  })),
}))
</script>
