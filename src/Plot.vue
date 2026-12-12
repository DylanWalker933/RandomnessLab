<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from "vue";
import { use, init, type ECharts } from "echarts/core";
import { BarChart, ScatterChart } from "echarts/charts";
import { TooltipComponent, GridComponent } from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
use([BarChart, ScatterChart, TooltipComponent, GridComponent, CanvasRenderer]);
const props = defineProps<{
  data: any[];
  labels?: string[];
  scatter?: boolean;
  rate?: boolean;
}>();
const el = ref<HTMLDivElement>();
let chart: ECharts;
const resize = new ResizeObserver(() => chart?.resize());
function draw() {
  chart.setOption(
    {
      animation: false,
      grid: { top: 16, left: 48, right: 16, bottom: props.rate ? 68 : 30 },
      tooltip: { renderMode: "richText", trigger: "item", confine: true },
      xAxis: {
        type: props.scatter ? "value" : "category",
        data: props.labels,
        min: props.scatter ? 0 : undefined,
        axisLabel: {
          rotate: props.rate ? 35 : 0,
          width: 85,
          overflow: "truncate",
          color: "#60728b",
        },
      },
      yAxis: {
        type: "value",
        max: props.rate ? 100 : props.scatter ? 1 : undefined,
        axisLabel: { formatter: props.rate ? "{value}%" : "{value}" },
        splitLine: { lineStyle: { color: "#e9eef5" } },
      },
      series: [
        {
          type: props.scatter ? "scatter" : "bar",
          data: props.data,
          symbolSize: 6,
          barMaxWidth: 34,
          itemStyle: {
            color: props.rate ? "#129a96" : "#4179dc",
            borderRadius: [4, 4, 0, 0],
            opacity: 0.9,
          },
        },
      ],
    },
    true,
  );
}
onMounted(() => {
  chart = init(el.value!);
  resize.observe(el.value!);
  draw();
});
watch(props, draw);
onUnmounted(() => {
  resize.disconnect();
  chart.dispose();
});
</script>
<template><div ref="el" style="height: 240px; width: 100%" /></template>
