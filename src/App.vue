<script setup lang="ts">
import { onMounted, ref, computed, watch, defineAsyncComponent } from "vue";
import {
  LayoutDashboard,
  Database,
  Activity,
  ChartNoAxesCombined,
  History,
  FileText,
  BookOpen,
  Settings2,
  Languages,
  ShieldCheck,
  Plus,
  ArrowUpRight,
  FolderClock,
  Dices,
  X,
} from "lucide-vue-next";
import Testing from "./Testing.vue";
const Analysis = defineAsyncComponent(() => import("./Analysis.vue"));
import HistoryList from "./History.vue";
import Report from "./Report.vue";
import Guide from "./Guide.vue";
import { ask, error, lang } from "./api";
import {
  catalog,
  t,
  langs,
  init,
  page,
  ready,
  busy,
  files,
  history,
  keys,
  labOpen,
} from "./lab";
import "./style.css";
const icons = {
  home: LayoutDashboard,
  data: Database,
  run: Activity,
  analysis: ChartNoAxesCombined,
  history: History,
  report: FileText,
  guide: BookOpen,
  settings: Settings2,
};
const waves = Array.from({ length: 24 }, (_, j) =>
  Array.from(
    { length: 161 },
    (_, i) =>
      `${i * 3},${92 + Math.sin(i / 19 + j / 12) * 45 + Math.cos(i / 14 - j / 11) * 23 + j * 0.8}`,
  ).join(" "),
);
const showLoad = ref(localStorage.getItem("systemLoad") !== "off");
const load = ref<{ cpu: number | null; ram: number }>();
const counts = computed(() => ({
  library: files.value.length,
  runsCount: history.value.length,
  sampleCount: history.value.reduce((n, r) => n + r[2].completed, 0),
}));
watch(showLoad, (v) => localStorage.setItem("systemLoad", v ? "on" : "off"));
async function poll() {
  if (ready.value && showLoad.value && !document.hidden) {
    try {
      load.value = await ask("system");
    } catch {
      load.value = undefined;
    }
  }
  setTimeout(poll, 3000);
}
onMounted(async () => {
  await init();
  poll();
});
</script>
<template>
  <header>
    <label class="row"
      ><Languages :size="17" /><select v-model="lang">
        <option v-for="(l, i) in langs" :value="i">{{ l }}</option>
      </select></label
    ><strong>{{ t("app_title") }}</strong
    ><code>v{{ catalog.version }}</code>
  </header>
  <div class="frame">
    <aside>
      <div class="brand">Randomness<span>Lab</span></div>
      <template v-for="(icon, key) in icons"
        ><small v-if="key === 'home' || key === 'guide'">{{
          t(key === "home" ? "workspace" : "resources")
        }}</small
        ><button :class="{ current: page === key }" @click="page = key">
          <component :is="icon" :size="18" />{{ t(key)
          }}<i v-if="key === 'run' && busy" /></button
      ></template>
      <div class="engine">
        <b class="row"
          ><i :class="{ dim: !ready }" />{{
            ready ? t(busy ? "status_testing" : "ready") : "…"
          }}</b
        >
        <div class="row"><ShieldCheck :size="15" />{{ t("offline") }}</div>
        <div v-if="showLoad && load">
          CPU {{ load.cpu ?? "—" }}% · RAM {{ load.ram }}%
        </div>
      </div>
    </aside>
    <main>
      <div class="container">
        <div v-if="error" class="row alert">
          {{ error
          }}<button @click="error = ''" class="end"><X :size="16" /></button>
        </div>
        <div class="row heading">
          <h1>{{ t(page) }}</h1>
          <button
            class="primary end"
            v-if="page !== 'run'"
            @click="page = 'run'"
          >
            <Plus :size="17" />{{ t("new") }}
          </button>
        </div>
        <template v-if="page === 'home'">
          <section class="hero">
            <svg viewBox="0 0 480 200" preserveAspectRatio="none">
              <polyline
                v-for="(points, i) in waves"
                :points="points"
                fill="none"
                :stroke="i < 14 ? '#3474ed' : '#13aaa9'"
                stroke-width="1.2"
                opacity=".55"
              />
            </svg>
            <template v-if="history.length"
              ><div class="row wrap mb-4">
                <div v-for="(n, key) in counts" class="mr-6">
                  <b class="block text-2xl">{{ n.toLocaleString() }}</b><span
                    class="muted"
                    >{{ t(String(key)) }}</span
                  >
                </div>
              </div></template
            >
            <template v-else
              ><h2>{{ t("intro") }}</h2>
              <p>{{ t("hint") }}</p></template
            >
            <div class="row wrap">
              <button
                class="primary"
                @click="
                  labOpen = false;
                  page = 'data';
                "
              >
                {{ t("goData") }} <ArrowUpRight :size="17" />
              </button>
              <button
                :disabled="!ready || busy"
                @click="
                  labOpen = true;
                  page = 'data';
                "
              >
                <Dices :size="17" /> {{ t("lab") }}
              </button>
            </div>
          </section>
          <div class="grid3">
            <button
              class="card family"
              v-for="(name, f) in catalog.standards"
              @click="page = 'guide'"
            >
              <b>{{ f === "gm" ? "GM/T" : String(f).toUpperCase() }}</b><span>{{
                name
              }}</span
              ><small>{{ keys(String(f)).length }} {{ t("items") }}</small
              ><ArrowUpRight :size="17" />
            </button>
          </div>
          <HistoryList />
        </template>
        <Testing v-else-if="page === 'run' || page === 'data'" />
        <Analysis v-else-if="page === 'analysis'" />
        <HistoryList v-else-if="page === 'history'" />

        <Guide v-else-if="page === 'guide'" />
        <section v-else-if="page === 'settings'">
          <h2>{{ t("language") }}</h2>
          <div class="row">
            <button
              v-for="(l, i) in langs"
              :class="{ primary: lang === i }"
              @click="lang = i"
            >
              {{ l }}
            </button>
          </div>
          <label class="my-5"
            ><input type="checkbox" v-model="showLoad" />{{
              t("machine")
            }}</label
          >
          <h2>{{ t("storage") }}</h2>
          <p>{{ catalog.db }}</p>
        </section>
        <KeepAlive><Report v-if="page === 'report'" /></KeepAlive>
      </div>
    </main>
  </div>
</template>
