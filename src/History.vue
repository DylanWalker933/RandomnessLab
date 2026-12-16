<script setup lang="ts">
import { computed, ref } from "vue";
import { page, t, history, last, params, files, busy, hasResults } from "./lab";
import { ask } from "./api";
import { FolderClock } from "lucide-vue-next";
const q = ref(""),
  compare = ref<string[]>([]),
  rows = ref<any[]>([]);
const selected = computed(() =>
  page.value === "home"
    ? history.value.slice(0, 4)
    : history.value.filter((x) =>
        [
          x[2].start,
          x[2].t0 ? "BSI AIS 31 T0" : "",
          ...x[2].tests,
          ...x[2].sources.map((s: any) => s.path),
        ]
          .join(" ")
          .toLowerCase()
          .includes(q.value.toLowerCase()),
      ),
);
async function restore(meta: any) {
  const sources = await ask("files", {
    paths: meta.sources.map((s: any) => s.path),
  });
  if (sources.length !== meta.sources.length)
    throw Error(t("error_need_input"));
  files.value.forEach((x) => (x.selected = false));
  sources.forEach((f: any, i: number) => {
    const old = files.value.find((x) => x.path === f.path);
    const row = old || f;
    row.format = meta.sources[i].format;
    row.generated = meta.sources[i].generated;
    row.selected = true;
    row.info = undefined;
    if (!old) files.value.push(row);
  });
  Object.assign(params, {
    length: meta.length,
    workers: meta.workers,
    alpha: meta.alpha,
    preview: meta.preview,
    t0: !!meta.t0,
    keep_tail: meta.keep_tail,
    tests: [...meta.tests],
  });
  page.value = "run";
}
async function compareRuns() {
  rows.value = await Promise.all(
    compare.value.map(async (run) => ({
      name: history.value.find((x) => x[0] === run)[2].start,
      totals: (await ask("results", { run })).totals,
    })),
  );
}
</script>
<template>
  <section>
    <div v-if="page === 'home'" class="row">
      <h2>{{ t("recent") }}</h2>
      <button class="end" @click="page = 'history'">
        {{ t("history") }} →
      </button>
    </div>
    <div class="row" v-else>
      <input
        type="search"
        class="grow"
        :placeholder="t('query')"
        v-model="q"
      /><button @click="compareRuns" :disabled="compare.length < 2">
        {{ t("compareRun") }} · {{ compare.length }}
      </button>
    </div>
    <div class="empty" v-if="!selected.length">
      <FolderClock :size="34" />{{ t("empty") }}
    </div>
    <div class="info" v-if="rows.length">
      <p v-for="row in rows">
        {{ row.name }} ·
        <span v-for="s in ['pass', 'fail', 'na']" :class="s">
          {{ t(s) }} {{ row.totals[s] || 0 }}
        </span>
      </p>
    </div>
    <div class="row source wrap" v-for="row in selected">
      <input
        type="checkbox"
        v-if="page === 'history'"
        v-model="compare"
        :value="row[0]"
        :disabled="!row[2].completed"
        @change="rows = []"
      />
      <div class="grow min-w-0">
        <b
          >{{ row[2].start.slice(0, 19).replace("T", " ") }} ·
          {{ t(row[1]) }}</b
        >
        <p>
          {{ row[2].sources[0]?.path.split(/[\\/]/).pop() || row[2].error }} ·
          {{ row[2].sources.length }} {{ t("files") }} ·
          {{ row[2].completed }} / {{ row[2].total }} {{ t("sample") }} ·
          {{ row[2].tests.length }} {{ t("items") }}
          <span v-if="row[2].t0"> · T0</span>
        </p>
      </div>
      <button
        @click="restore(row[2])"
        :disabled="busy || !row[2].sources.length"
      >
        {{ t("restore") }}</button><button
        v-for="key in ['analysis', 'report']"
        @click="
          last = row;
          page = key;
        "
        :disabled="!hasResults(row[2])"
      >
        {{ t(key) }}
      </button>
    </div>
  </section>
</template>
