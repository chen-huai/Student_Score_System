<template>
  <v-chart class="w-full" :style="{ height }" :option="option" autoresize />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([BarChart, GridComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const props = withDefaults(defineProps<{
  categories: string[]
  series: { name: string; data: number[] }[]
  height?: string
}>(), { height: 'clamp(240px, 70vw, 320px)' })

const option = computed(() => ({
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: { type: 'scroll', data: props.series.map(s => s.name) },
  grid: { left: '3%', right: '4%', bottom: '14%', containLabel: true },
  xAxis: { type: 'category', data: props.categories },
  yAxis: { type: 'value' },
  series: props.series.map(s => ({
    name: s.name,
    type: 'bar',
    data: s.data,
    barMaxWidth: 60,
  })),
}))
</script>
