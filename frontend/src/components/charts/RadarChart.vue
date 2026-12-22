<template>
  <v-chart class="w-full" :style="{ height }" :option="option" autoresize />
</template>

<script setup lang="ts">
import { computed } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { RadarChart } from 'echarts/charts'
import { RadarComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

use([RadarChart, RadarComponent, TooltipComponent, LegendComponent, CanvasRenderer])

const props = withDefaults(defineProps<{
  data: { subject: string; score: number }[]
  maxScore?: number
  height?: string
}>(), { maxScore: 100, height: 'clamp(240px, 70vw, 320px)' })

const option = computed(() => ({
  tooltip: {},
  radar: {
    radius: '62%',
    indicator: props.data.map(d => ({ name: d.subject, max: props.maxScore })),
    axisName: { fontSize: 11 },
  },
  series: [{
    type: 'radar',
    data: [{
      value: props.data.map(d => d.score),
      name: '综合成绩',
      areaStyle: { opacity: 0.3 },
    }],
  }],
}))
</script>
