<script setup lang="ts">
import { computed, ref, reactive, watch, onUnmounted } from "vue";
import { save } from "@tauri-apps/plugin-dialog";
import { ask, lang, error, type Task } from "./api";
import {
  history,
  t,
  last,
  langs,
  reportSource,
  hasResults,
  originName,
} from "./lab";
const task = ref<Task>(),
  elapsed = ref(0);
let timer: number | undefined;
onUnmounted(() => window.clearInterval(timer));
const percent = computed(() => {
  const s = task.value;
  if (!s) return 0;
  const weight = options.format.includes("pdf") ? 23 : 92;
  return Math.round(
    (
      {
        exportPrepare: 2,
        exportWrite: 4 + (weight * s.done) / s.total,
        exportPrint: 28 + (65 * s.done) / s.total,
        exportMerge: 95,
        exportSave: 99,
      } as Record<string, number>
    )[s.stage] || 0,
  );
});
function track(p: Task) {
  task.value = p;
}
const options = reactive({
  sources: [] as number[],
  languages: [lang.value],
  format: "html",
  cover: false,
  experiment: "",
  institution: "",
  operator: "",
  chart: true,
  include_details: true,
});
const preview = ref(""),
  outputs = ref<string[]>([]),
  pending = ref(false);
watch(
  last,
  () => {
    options.sources = reportSource.value
      ? [reportSource.value]
      : last.value?.[2].sources?.map((s: any) => s.id) || [];
    reportSource.value = 0;
  },
  { immediate: true },
);
watch(options, () => {
  preview.value = "";
  outputs.value = [];
});
async function generate(view = false) {
  pending.value = true;
  error.value = "";
  task.value = undefined;
  elapsed.value = 0;
  function start() {
    const begin = Date.now();
    timer = window.setInterval(
      () => (elapsed.value = Math.floor((Date.now() - begin) / 1000)),
      500,
    );
    track({ stage: "exportPrepare", done: 0, total: 1 });
  }
  outputs.value = [];
  try {
    const payload = {
      ...options,
      run: last.value[0],
      chart:
        options.chart && ["html", "html_pdf", "pdf"].includes(options.format),
    };
    if (view) {
      start();
      preview.value = await ask("preview", payload, track);
      return;
    }
    const ext = options.format.split("_")[0];
    const path = await save({
      defaultPath: `RandomnessLab-${payload.run.slice(0, 8)}.${ext}`,
      filters: [{ name: ext.toUpperCase(), extensions: [ext] }],
    });
    if (path) {
      start();
      outputs.value = await ask("export", { ...payload, path }, track);
    }
  } finally {
    window.clearInterval(timer);
    pending.value = false;
  }
}
</script>
<template>
  <section>
    <select class="w-full" v-model="last" :disabled="pending">
      <option v-for="x in history.filter((r) => hasResults(r[2]))" :value="x">
        {{ x[2].start }} · {{ x[2].sources[0].path.split(/[\\/]/).pop() }} ·
        {{ x[2].completed }} {{ t("sample") }}
        {{ x[2].t0 ? " · T0" : "" }}
      </option>
    </select>
    <p v-if="!hasResults(last?.[2])">{{ t("no_records") }}</p>
    <fieldset v-else :disabled="pending">
      <h2 class="mt-5">{{ t("data") }}</h2>
      <div class="scroller">
        <label v-for="s in last[2].sources" class="py-1 break-all"
          ><input type="checkbox" v-model="options.sources" :value="s.id" />D{{
            s.id
          }}
          · {{ s.path }} · {{ originName(s) }}
          {{ s.t0 ? " · T0 " + t(s.t0.state) : "" }}</label
        >
      </div>
      <h2 class="mt-5">{{ t("languages") }}</h2>
      <div class="row wrap">
        <label v-for="(l, i) in langs"
          ><input type="checkbox" v-model="options.languages" :value="i" />{{
            l
          }}</label
        >
      </div>
      <h2 class="mt-5">{{ t("output_format") }}</h2>
      <div class="row wrap">
        <button
          v-for="(name, key) in {
            html: 'HTML',
            pdf: 'PDF',
            html_pdf: 'HTML + PDF',
            docx: 'Word',
            csv: 'CSV',
          }"
          :class="{ primary: options.format === key }"
          @click="options.format = key"
        >
          {{ name }}
        </button>
      </div>
      <template v-if="options.format !== 'csv'"
        ><div class="row wrap my-5">
          <label
            ><input type="checkbox" v-model="options.cover" />{{
              t("cover")
            }}</label
          ><label v-if="options.format !== 'docx' && last[2].completed"
            ><input type="checkbox" v-model="options.chart" />{{
              t("chart")
            }}</label
          ><label
            ><input type="checkbox" v-model="options.include_details" />{{
              t("details")
            }}
            {{ options.format === "docx" ? "(CSV)" : "" }}</label
          >
        </div>
        <div class="grid3" v-if="options.cover">
          <input
            v-for="k in ['experiment', 'institution', 'operator'] as const"
            v-model="options[k]"
            :placeholder="t(k)"
            maxlength="140"
          /></div
      ></template>
      <div class="row mt-6">
        <button
          class="end"
          @click="generate(true)"
          :disabled="!options.sources.length || !options.languages.length"
        >
          {{ t("summaryPreview") }}</button><button
          class="primary"
          @click="generate()"
          :disabled="!options.sources.length || !options.languages.length"
        >
          {{ t(pending ? "status_generating" : "export_report") }}
        </button>
      </div>
    </fieldset>
    <div
      v-if="(pending && task) || outputs.length"
      role="status"
      class="export-progress"
    >
      <div class="row wrap">
        <b>{{ pending && task ? t(task.stage) : t("status_saved") }}</b>
        <span v-if="pending && task && task.total > 1"
          >{{ task.done }} / {{ task.total }}</span
        >
        <small class="end">{{ t("duration") }} {{ elapsed }} s</small>
        <b>{{ pending ? percent : 100 }}%</b>
      </div>
      <progress
        :aria-label="t('export_report')"
        max="100"
        :value="pending ? percent : 100"
      />
    </div>
    <p v-for="path in outputs">{{ t("status_saved") }} · {{ path }}</p>
  </section>
  <iframe
    v-if="preview"
    sandbox=""
    :srcdoc="preview"
    class="mt-4 w-full h-[75vh] rounded-xl"
  />
</template>
<style scoped>
.export-progress {
  padding: 12px 16px;
  margin-top: 12px;
  background: #eff6ff;
  color: #2254a4;
  border-radius: 10px;
  position: sticky;
  bottom: 0;
}
.export-progress progress {
  display: block;
  margin: 6px 0 0;
  height: 12px;
}
</style>
