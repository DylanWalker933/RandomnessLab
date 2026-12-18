<script setup lang="ts">
import { computed, ref, onUnmounted } from "vue";
import {
  FilePlus2,
  FolderPlus,
  Play,
  ChevronRight,
  Trash2,
  Dices,
} from "lucide-vue-next";
import {
  page,
  catalog,
  keys,
  launch,
  params,
  control,
  progress as p,
  busy,
  chosen,
  t,
  files,
  mode,
  pick,
  generating,
  labOpen,
  originName,
  type Source,
} from "./lab";
import { ask } from "./api";
import Generator from "./Generator.vue";
const formats = ["auto", "raw", "bits", "hex"],
  group = ref(""),
  scanning = ref("");
const visible = computed(() =>
  files.value.filter((f) => !group.value || f.group === group.value),
);
const now = ref(Date.now()),
  timer = setInterval(() => (now.value = Date.now()), 500);
onUnmounted(() => clearInterval(timer));
const elapsed = computed(() =>
  Math.max(0, Math.floor((now.value - p.start) / 1000)),
);
async function inspect(file: Source) {
  scanning.value = file.path;
  try {
    file.info = await ask("inspect", { path: file.path, format: file.format });
  } finally {
    scanning.value = "";
  }
}
function selectFamily(f: string, select: boolean) {
  if (f === "bsi") params.t0 = select;
  const all = keys(f);
  params.tests = params.tests.filter((k) => !all.includes(k));
  if (select) params.tests.push(...all);
}
function familyState(f: string) {
  const selected = keys(f).map((k) => params.tests.includes(k));
  if (f === "bsi") selected.push(params.t0);
  return {
    checked: selected.every(Boolean),
    indeterminate: selected.some(Boolean) && !selected.every(Boolean),
  };
}
</script>
<template>
  <section v-if="busy">
    <h2>
      {{
        t(
          p.stopping
            ? "status_stopping"
            : p.paused
              ? "status_paused"
              : p.total
                ? "status_testing"
                : "status_preparing",
        )
      }}
    </h2>
    <progress :value="p.done" :max="p.total || 1" />
    <div class="row wrap">
      <b>{{ p.done }} / {{ p.total }} {{ t("sample") }}</b> ·
      {{ t("duration") }} {{ elapsed }} s · {{ t("eta") }}
      {{
        p.done && !p.paused
          ? Math.ceil((elapsed * (p.total - p.done)) / p.done)
          : "—"
      }}
      s · {{ t("cachedCount") }} {{ p.cached }}
    </div>
    <p>{{ p.sample || "" }} {{ t(p.item) }}</p>
    <div class="row">
      <button
        :disabled="p.stopping"
        @click="control(p.paused ? 'resume' : 'pause')"
      >
        {{ t(p.paused ? "continue" : "pause") }}</button><button
        :disabled="p.stopping"
        @click="control('stop')"
      >
        {{ t("stop") }}
      </button>
    </div>
  </section>
  <template v-else
    ><section>
      <div class="row wrap">
        <h2 class="mb-0">
          {{ t("data") }} · {{ chosen.length }} / {{ files.length }}
        </h2>
        <select class="end" v-model="mode" :aria-label="t('input_format')">
          <option v-for="m in formats" :value="m">
            {{ t("format_" + m) }}
          </option>
        </select>
        <button
          :aria-expanded="labOpen"
          :class="{ primary: labOpen }"
          @click="labOpen = !labOpen"
          :disabled="generating"
        >
          <Dices :size="16" />{{ t("lab") }}
        </button>
        <button @click="pick(true)">
          <FolderPlus :size="16" />{{ t("folder") }}</button
        ><button :class="{ primary: !labOpen }" @click="pick()">
          <FilePlus2 :size="16" />{{ t("add_files") }}
        </button>
      </div>
      <Generator v-if="labOpen" @added="group = ''" />
      <button v-if="!files.length && !labOpen" class="drop" @click="pick()">
        {{ t("drop") }}
      </button>
      <template v-else-if="files.length"
        ><div class="row wrap my-3">
          <button @click="visible.forEach((f) => (f.selected = true))">
            {{ t("select_all") }}</button><button
            @click="visible.forEach((f) => (f.selected = false))"
          >
            {{ t("clear") }}</button
          ><select v-model="group">
            <option value="">{{ t("group") }}</option>
            <option
              v-for="g in new Set(files.map((f) => f.group).filter(Boolean))"
            >
              {{ g }}
            </option></select
          ><button v-if="page === 'data'" class="end" @click="page = 'run'">
            {{ t("run") }}<ChevronRight :size="15" />
          </button>
        </div>
        <div class="scroller">
          <div v-for="f in visible" :key="f.path" class="source">
            <div class="row">
              <label class="grow min-w-0"
                ><input type="checkbox" v-model="f.selected" /><b
                  class="truncate"
                  :title="f.path"
                  >{{ f.name }}</b
                ></label
              ><small>{{ f.size.toLocaleString() }} B</small
              ><select
                v-model="f.format"
                :disabled="!!f.generated"
                @change="f.info = undefined"
              >
                <option v-for="m in formats" :value="m">
                  {{ t("format_" + m) }}
                </option></select
              ><button @click="inspect(f)" :disabled="!!scanning">
                {{ scanning === f.path ? "…" : t("inspect") }}</button
              ><button
                :title="t('remove')"
                @click="files.splice(files.indexOf(f), 1)"
              >
                <Trash2 :size="15" />
              </button>
            </div>
            <p v-if="f.generated" class="source-kind">
              {{ originName(f) }} · {{ f.generated.bits.toLocaleString() }} bit
              <span v-if="f.generated.seed">
                · {{ t("seed") }} = {{ f.generated.seed }}</span
              >
            </p>
            <template v-if="page === 'data'"
              ><p>{{ f.path }}</p>
              <div class="row">
                <input v-model="f.name" :placeholder="t('datasetName')" /><input
                  v-model.lazy="f.group"
                  :placeholder="t('group')"
                /><input
                  class="grow"
                  v-model="f.memo"
                  :placeholder="t('memo')"
                /></div
            ></template>
            <div v-if="f.info" class="info">
              <b
                >{{ f.info.bits.toLocaleString() }} bit · {{ t("oneRatio") }}
                {{ ((100 * f.info.ones) / f.info.bits).toFixed(4) }}% · 0 ×
                {{ f.info.bits - f.info.ones }} · 1 × {{ f.info.ones }}</b
              >
              <strong
                v-if="files.some((x) => x !== f && x.info?.sha === f.info?.sha)"
                >{{ t("duplicate") }}</strong
              >
              <p>SHA-256 · {{ f.info.sha }}</p>
              <p>HEX · {{ f.info.hex }}</p>
              <p>BIN · {{ f.info.binary }}</p>
            </div>
          </div>
        </div></template
      >
    </section>
    <template v-if="page === 'run'"
      ><section>
        <div class="row wrap">
          <h2 class="mb-0">
            {{ t("standards_title") }} ·
            {{ params.tests.length + Number(params.t0) }} /
            {{ Object.keys(catalog.tests).length + 1 }}
          </h2>
          <button
            class="end"
            @click="
              params.tests = Object.keys(catalog.tests);
              params.t0 = true;
            "
          >
            {{ t("select_all") }}</button><button
            @click="
              params.tests = [];
              params.t0 = false;
            "
          >
            {{ t("clear") }}
          </button>
        </div>
        <div class="grid3 mt-4">
          <div v-for="(name, f) in catalog.standards">
            <label class="familyTitle"
              ><input
                type="checkbox"
                v-bind="familyState(String(f))"
                @change="
                  selectFamily(
                    String(f),
                    ($event.target as HTMLInputElement).checked,
                  )
                "
              />{{ f === "bsi" ? "BSI AIS 20/31" : name }}</label
            >
            <template v-if="f === 'bsi'">
              <div class="t0-card" :class="{ active: params.t0 }">
                <label :title="t('t0_note')"
                  ><input
                    type="checkbox"
                    :aria-label="t('t0')"
                    v-model="params.t0"
                  /><b>{{ t("t0ShortName") }}</b></label
                >
                <p>{{ t("t0Scope") }}</p>
                <div class="row wrap">
                  <small>AIS 31 · 2011</small
                  ><button
                    class="end"
                    @click="
                      params.t0 = true;
                      params.tests = [];
                    "
                  >
                    {{ t("onlyT0") }}
                  </button>
                </div>
                <p
                  v-if="
                    params.t0 &&
                    chosen.some(
                      (f) =>
                        (f.generated?.bits ??
                          f.info?.bits ??
                          (f.format === 'raw' ? f.size * 8 : Infinity)) <
                        3145728,
                    )
                  "
                  class="caution"
                >
                  {{ t("t0short") }}
                </p>
              </div>
              <small class="block mx-2 mt-3 mb-1">{{ name }}</small>
            </template>
            <label class="test" v-for="k in keys(String(f))"
              ><input type="checkbox" v-model="params.tests" :value="k" />{{
                t(k)
              }}</label
            >
          </div>
        </div>
      </section>
      <section v-if="params.tests.length">
        <h2>{{ t("config") }}</h2>
        <div class="grid3">
          <div v-for="key in ['length', 'workers', 'alpha'] as const">
            {{ t(key === "length" ? "bits_per_sample" : key)
            }}<input
              class="block w-full mt-2"
              type="number"
              :step="key === 'alpha' ? 0.001 : 1"
              v-model.number="params[key]"
            />
          </div>
        </div>
        <div class="row wrap mt-4">
          <label
            ><input type="checkbox" v-model="params.keep_tail" />{{
              t("keep_tail")
            }}</label
          ><label
            ><input type="checkbox" v-model="params.preview" />{{
              t("preview")
            }}</label
          >
        </div>
      </section>
      <div class="dock row wrap">
        <span
          >{{ t("files") }} {{ chosen.length }} · {{ t("items") }}
          {{ params.tests.length }} {{ params.t0 ? "+ T0" : "" }}</span
        ><button
          class="primary end"
          @click="launch"
          :disabled="
            !chosen.length ||
            (!params.tests.length && !params.t0) ||
            !!scanning ||
            generating
          "
        >
          <Play :size="16" />{{ t("start_tests") }}
        </button>
      </div></template
    ></template
  >
</template>
