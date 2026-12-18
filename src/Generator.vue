<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { save, open } from "@tauri-apps/plugin-dialog";
import { Dices, FolderOutput, RotateCcw } from "lucide-vue-next";
import { ask, lang, error } from "./api";
import {
  files,
  generators,
  generating,
  busy,
  params,
  t,
  type Source,
} from "./lab";
const emit = defineEmits(["added"]);
const reference = ref(false),
  kind = ref("system"),
  bits = ref(1000000),
  seed = ref(""),
  count = ref(1),
  done = ref(0);
const quantity = computed(() => (reference.value ? 1 : count.value));
const countOK = computed(
  () =>
    Number.isInteger(quantity.value) &&
    quantity.value >= 1 &&
    quantity.value <= 1000,
);
const size = computed(() => {
  const bytes = (bits.value % 8 ? bits.value : bits.value / 8) * quantity.value;
  const power = Math.min(
    3,
    Math.floor(Math.log(Math.max(1, bytes)) / Math.log(1024)),
  );
  return (
    (bytes / 1024 ** power).toLocaleString(undefined, {
      maximumFractionDigits: 2,
    }) +
    " " +
    ["B", "KiB", "MiB", "GiB"][power]
  );
});
const choices = computed(() =>
  generators.value.filter((g) => g.reference === reference.value),
);
const spec = computed(() =>
  generators.value.find((g) => g.kind === kind.value)!,
);
const ext = computed(() => (bits.value % 8 ? "bits" : "bin"));
const valid = computed(
  () =>
    countOK.value &&
    Number.isInteger(bits.value) &&
    bits.value > 0 &&
    bits.value <= spec.value.limit &&
    (spec.value.seed === null || !!seed.value.trim()),
);
const latest = ref("");
watch([kind, bits, seed, quantity], () => (latest.value = ""));
watch(reference, () => (kind.value = choices.value[0].kind));
watch(kind, () => {
  seed.value = spec.value.seed ?? "";
  bits.value = Math.min(bits.value || 1000000, spec.value.limit);
});
async function create(choose = false) {
  if (!valid.value || generating.value || busy.value) return;
  generating.value = true;
  error.value = latest.value = "";
  try {
    const request = { kind: kind.value, bits: bits.value, seed: seed.value };
    done.value = 0;
    const batch = quantity.value > 1;
    const path =
      choose && batch
        ? await open({ directory: true, multiple: false })
        : choose
          ? await save({
              defaultPath:
                kind.value.split(":").pop() +
                "-" +
                bits.value +
                "." +
                ext.value,
              filters: [
                { name: ext.value.toUpperCase(), extensions: [ext.value] },
              ],
            })
          : null;
    if (choose && !path) return;
    const added: Source[] = batch
      ? await ask(
          "generate_batch",
          { ...request, count: quantity.value, directory: path },
          (p) => (done.value = p.done),
        )
      : [await ask("generate", { ...request, path })];
    const names = new Set(added.map((f) => f.path.toLowerCase()));
    files.value = [
      ...added,
      ...files.value.filter((f) => !names.has(f.path.toLowerCase())),
    ];
    latest.value = batch
      ? added[0].path.slice(0, -added[0].name.length)
      : added[0].path;
    emit("added");
  } finally {
    generating.value = false;
  }
}
</script>
<template>
  <fieldset v-if="spec" class="generator" :disabled="generating || busy">
    <div class="row wrap">
      <div class="tabs row">
        <button
          v-for="fixed in [false, true]"
          :aria-pressed="reference === fixed"
          @click="reference = fixed"
        >
          {{ t(fixed ? "reference" : "generators") }}
        </button>
      </div>
      <small class="end">{{
        reference ? "NIST STS 2.1.2" : t("localFile")
      }}</small>
    </div>
    <div class="fields">
      <label
        >{{ t("origin") }}
        <select v-model="kind">
          <option v-for="g in choices" :value="g.kind" :key="g.kind">
            {{ g.names[lang] }}
          </option>
        </select>
      </label>
      <label
        >{{ t("perFile")
        }}<input
          v-model.number="bits"
          type="number"
          min="1"
          :max="spec.limit"
          step="1"
      /></label>
      <label v-if="!reference"
        >{{ t("fileCount")
        }}<input
          id="file-count"
          type="number"
          min="1"
          max="1000"
          step="1"
          v-model.number="count"
      /></label>
      <label v-else
        >{{ t("limit") }}<b>{{ spec.limit.toLocaleString() }} bit</b></label
      >
    </div>
    <div class="row wrap presets">
      <button
        v-for="n in [1000000, 3145728, 10000000].filter((n) => n <= spec.limit)"
        @click="bits = n"
        :aria-pressed="n === bits"
      >
        {{ n === 3145728 ? "T0 · " : "" }}{{ n.toLocaleString() }}
      </button>
      <button
        v-if="reference && spec.limit !== 1000000"
        @click="bits = spec.limit"
      >
        {{ t("all") }}
      </button>
      <small v-if="!reference"
        >{{ t("limit") }} · {{ spec.limit.toLocaleString() }} bit</small
      >
    </div>
    <div class="row mt-3 seed" v-if="spec.seed !== null">
      <label for="lab-seed">{{ t("seed") }}</label>
      <div class="row grow">
        <input
          id="lab-seed"
          v-model="seed"
          maxlength="80"
          class="grow"
          :placeholder="spec.seed"
        />
        <button
          :title="t('preset')"
          :aria-label="t('preset')"
          @click="seed = spec.seed ?? ''"
        >
          <RotateCcw :size="16" />
        </button>
      </div>
    </div>
    <p v-if="!countOK" class="caution">{{ t("rangeError") }}</p>
    <p
      v-else-if="!Number.isInteger(bits) || bits < 1 || bits > spec.limit"
      class="caution"
    >
      1 – {{ spec.limit.toLocaleString() }} bit
    </p>
    <p v-if="reference || spec.seed">
      {{ spec.seed && quantity > 1 ? t("batchHelp") : "" }}
      {{ t(reference ? "fixedHelp" : spec.seed ? "seedHelp" : "genHelp") }}
    </p>
    <p v-if="params.t0 && bits < 3145728" class="caution">{{ t("t0short") }}</p>
    <p
      v-if="params.tests.length && !params.keep_tail && bits < params.length"
      class="caution"
    >
      {{ t("short") }}
    </p>
    <div class="row wrap">
      <b v-if="valid" class="total"
        >{{ quantity }} × {{ bits.toLocaleString() }} bit · .{{ ext }} ·
        {{ t("totalBytes") }} {{ size }}</b
      >
      <button class="end" :disabled="!valid" @click="create(true)">
        <FolderOutput :size="16" />{{ t("saveAs") }}
      </button>
      <button class="primary" :disabled="!valid" @click="create()">
        <Dices :size="16" />{{ t(generating ? "genBusy" : "genAdd") }}
      </button>
    </div>
    <div v-if="generating && quantity > 1" class="mt-3">
      {{ done }} / {{ quantity }}<progress :max="quantity" :value="done" />
    </div>
    <p v-if="latest" role="status">✓ {{ latest }}</p>
  </fieldset>
</template>
<style scoped>
.generator {
  margin: 17px 0;
  padding: 17px;
  border: 1px solid #d4e4f8;
  border-radius: 12px;
  background: linear-gradient(110deg, #f2f7ff, #f7fbff);
  font-size: 13px;
}
.fields {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr) minmax(0, 0.7fr);
  gap: 16px;
  margin: 16px 0 10px;
}
.fields > * {
  display: grid;
  align-content: start;
  gap: 5px;
  min-width: 0;
}
.fields b {
  line-height: 36px;
  color: #254f8d;
}
.tabs {
  gap: 3px;
  background: #e1ecfb;
  border-radius: 9px;
  padding: 3px;
}
.tabs button,
.presets button {
  background: transparent;
  border: none;
  font-size: 12px;
  padding: 6px 10px;
}
.tabs button[aria-pressed="true"] {
  background: white;
  color: var(--blue);
  box-shadow: 0 2px 5px #26395b13;
  font-weight: 600;
}
.presets button {
  background: #e6effc;
  padding: 4px 9px;
  color: #345884;
}
.presets button:hover,
.presets button[aria-pressed="true"] {
  color: var(--blue);
  background: #d6e7ff;
}
.presets {
  margin-bottom: 16px;
  gap: 6px;
}
.total {
  color: #215391;
}
.seed .row {
  min-width: 0;
  max-width: 480px;
}
.caution {
  color: #995625;
}
p[role="status"] {
  color: #007565;
  margin-bottom: 0;
}
</style>
