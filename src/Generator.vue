<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { save } from "@tauri-apps/plugin-dialog";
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
  seed = ref("");
const choices = computed(() =>
  generators.value.filter((g) => g.reference === reference.value),
);
const spec = computed(() =>
  generators.value.find((g) => g.kind === kind.value)!,
);
const ext = computed(() => (bits.value % 8 ? "bits" : "bin"));
const valid = computed(
  () =>
    Number.isInteger(bits.value) &&
    bits.value > 0 &&
    bits.value <= spec.value.limit &&
    (spec.value.seed === null || !!seed.value.trim()),
);
const latest = ref("");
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
    const path = choose
      ? await save({
          defaultPath:
            kind.value.split(":").pop() + "-" + bits.value + "." + ext.value,
          filters: [{ name: ext.value.toUpperCase(), extensions: [ext.value] }],
        })
      : null;
    if (choose && !path) return;
    const f: Source = await ask("generate", { ...request, path });
    const index = files.value.findIndex(
      (x) => x.path.toLowerCase() === f.path.toLowerCase(),
    );
    if (index >= 0) files.value.splice(index, 1);
    files.value.unshift(f);
    latest.value = f.path;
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
      <small class="end"
        >{{ reference ? "NIST STS 2.1.2" : "Python" }} · MSB</small
      >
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
        >{{ t("length")
        }}<input
          v-model.number="bits"
          type="number"
          min="1"
          :max="spec.limit"
          step="1"
      /></label>
      <div v-if="spec.seed !== null">
        <label for="lab-seed">{{ t("seed") }}</label>
        <div class="row">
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
      <div v-else class="muted">
        {{ t("limit") }}<b>{{ spec.limit.toLocaleString() }} bit</b>
      </div>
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
      <small v-if="spec.seed !== null"
        >{{ t("limit") }} · {{ spec.limit.toLocaleString() }} bit</small
      >
      <b class="end" v-if="valid"
        >{{ (bits % 8 ? bits : bits / 8).toLocaleString() }} B · .{{ ext }}</b
      >
    </div>
    <p>{{ t(reference ? "fixedHelp" : spec.seed ? "seedHelp" : "genHelp") }}</p>
    <p v-if="params.t0 && bits < 3145728" class="caution">{{ t("t0short") }}</p>
    <p
      v-if="params.tests.length && !params.keep_tail && bits < params.length"
      class="caution"
    >
      {{ t("short") }}
    </p>
    <div class="row wrap">
      <small>{{ t("localFile") }}</small>
      <button class="end" :disabled="!valid" @click="create(true)">
        <FolderOutput :size="16" />{{ t("saveAs") }}
      </button>
      <button class="primary" :disabled="!valid" @click="create()">
        <Dices :size="16" />{{ t(generating ? "genBusy" : "genAdd") }}
      </button>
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
  grid-template-columns: 1.2fr 0.8fr 1.1fr;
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
.caution {
  color: #995625;
}
p[role="status"] {
  color: #007565;
  margin-bottom: 0;
}
</style>
