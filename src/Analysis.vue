<script setup lang="ts">
import { ref, computed, watch } from "vue";
import { last, t, page, reportSource, hasResults, originName } from "./lab";
import { ask } from "./api";
import Plot from "./Plot.vue";
const source = ref(0),
  test = ref(""),
  r = ref<any>(),
  sample = ref<any>(),
  idx = ref(0),
  detail = ref(false),
  fail = ref(false),
  search = ref(""),
  sort = ref(""),
  desc = ref(false),
  offset = ref(0);
const meta = computed(() => last.value?.[2]),
  fileName = (s: any) => s.path.split(/[\\/]/).pop();
let generation = 0;
watch(
  [last, source, test],
  async () => {
    const id = ++generation;
    r.value = null;
    sample.value = null;
    idx.value = 0;
    if (!last.value?.[2].completed) return;
    const data = await ask("results", {
      run: last.value[0],
      source: source.value,
      test: test.value,
    });
    if (id === generation) r.value = data;
  },
  { immediate: true },
);
watch([r, idx], async () => {
  const id = r.value?.ids[idx.value];
  if (id) {
    const val = await ask("sample", { run: last.value[0], sample: id });
    if (id === r.value?.ids[idx.value]) sample.value = val;
  }
});
const pct = (n: number, total: number) =>
  total ? Number(((100 * n) / total).toFixed(2)) : null;
const rate = (x: any) => pct(x?.pass || 0, (x?.pass || 0) + (x?.fail || 0));
const tests = computed<string[]>(() => r.value.testOrder);
const headers = computed(() =>
  detail.value
    ? ["test", "part", "stat", "p", "state", "params_note"]
    : [
        "test",
        "part",
        "length",
        "passed",
        "valid",
        "missing",
        "rate",
        "minimum",
        "uniformity",
        "state",
      ],
);
const table = computed(() => {
  const data: any[] = detail.value
    ? sample.value?.details || []
    : r.value?.summary || [];
  const rows = data
    .filter(
      (x) =>
        (!test.value || x.test === test.value) &&
        (!fail.value || x.state === "fail") &&
        [t(x.test), x.test, x.part, x.key]
          .join(" ")
          .toLowerCase()
          .includes(search.value.toLowerCase()),
    )
    .map((x) => ({
      ...x,
      standard: x.test.split(".")[0],
      test: t(x.test),
      part: x.part === "ALL" ? t("all_parts") : (x.part ?? x.key),
      valid: x.n,
      stat: x.statistic,
      rate: pct(x.passed, x.n),
      minimum: x.minimum == null ? null : pct(x.minimum, 1),
      params_note: detail.value
        ? [
            x.reason
              ? t(x.reason === "length" ? "length_reason" : x.reason)
              : "",
            JSON.stringify(x.params),
          ].join(" ")
        : "",
    }));
  if (sort.value)
    rows.sort((a, b) => {
      const x = a[sort.value],
        y = b[sort.value];
      return (
        (x === y ? 0 : x == null ? -1 : y == null ? 1 : x > y ? 1 : -1) *
        (desc.value ? -1 : 1)
      );
    });
  return rows;
});
watch([table, detail], () => (offset.value = 0));
function format(x: any, k: string) {
  if (x == null) return "—";
  if (k === "state") return t(x);
  if (["rate", "minimum"].includes(k)) return x + "%";
  return typeof x === "number" ? Number(x.toPrecision(9)) : x;
}
function order(k: string) {
  desc.value = k === sort.value && !desc.value;
  sort.value = k;
}
</script>
<template>
  <section v-if="!hasResults(meta)" class="empty">
    {{ t("no_records") }}
  </section>
  <template v-else>
    <div class="row wrap mb-4">
      <b>{{ t(last[1]) }}</b>{{ meta.start.slice(0, 19).replace("T", " ") }}
      <select class="end max-w-64" v-model="source">
        <option :value="0">{{ t("allSources") }}</option>
        <option v-for="s in meta.sources" :value="s.id">
          D{{ s.id }} · {{ fileName(s) }}
        </option></select
      ><select v-if="meta.completed" v-model="test" class="max-w-60">
        <option value="">{{ t("standards_title") }}</option>
        <option v-for="k in meta.tests" :value="k">
          {{ k.split(".")[0].toUpperCase() }} · {{ t(k) }}
        </option></select
      ><button
        @click="
          reportSource = source;
          page = 'report';
        "
      >
        {{ t("export_report") }}
      </button>
    </div>
    <section v-if="meta.t0" class="mb-4 screening">
      <h2>{{ t("t0") }}</h2>
      <p>{{ t("t0_note") }}</p>
      <div class="scroller">
        <table>
          <thead>
            <tr>
              <th>{{ t("dataset") }}</th>
              <th>{{ t("origin") }}</th>
              <th>{{ t("length") }}</th>
              <th>{{ t("repeats") }}</th>
              <th>{{ t("state") }}</th>
            </tr>
          </thead>
          <tbody>
            <template v-for="s in meta.sources" :key="s.id">
              <tr
                v-if="!source || source === s.id"
                :class="{ failed: s.t0.state === 'fail' }"
              >
                <td>D{{ s.id }} · {{ fileName(s) }}</td>
                <td>{{ originName(s) }}</td>
                <td>{{ s.bits.toLocaleString() }}</td>
                <td>{{ s.t0.duplicates ?? "—" }}</td>
                <td :class="s.t0.state">
                  {{ t(s.t0.state) }}
                  {{ s.t0.state === "na" ? " · " + t("length_reason") : "" }}
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
      <p v-if="meta.tests.length && !meta.completed">{{ t("noSegments") }}</p>
    </section>
    <template v-if="r"
      ><div class="stats">
        <div class="card" v-for="key in ['pass', 'fail', 'na', 'metricRate']">
          <span>{{ t(key) }}</span><b :class="key">{{
            key === "metricRate"
              ? format(rate(r.totals), "rate")
              : r.totals[key] || 0
          }}</b>
        </div>
      </div>
      <div class="grid2 my-4">
        <section>
          <h2>
            {{ t("distribution") }} · n =
            {{ r.histogram.reduce((a: number, b: number) => a + b, 0) }}
          </h2>
          <Plot
            :data="r.histogram"
            :labels="
              r.histogram.map((_: number, i: number) => (i / 10).toFixed(1))
            "
          />
        </section>
        <section>
          <h2>{{ t("metricRate") }}</h2>
          <Plot
            rate
            :data="tests.map((k) => rate(r.byTest[k]))"
            :labels="tests.map((k) => k.split('.')[0] + ' ' + t(k))"
          />
        </section>
        <section>
          <h2>{{ t("scatter") }}</h2>
          <Plot scatter :data="r.points" />
        </section>
        <section>
          <h2>{{ t("compare") }} · {{ t("metricRate") }}</h2>
          <Plot
            rate
            :data="meta.sources.map((s: any) => rate(r.byFile[s.id]))"
            :labels="
              meta.sources.map((s: any) => 'D' + s.id + ' ' + fileName(s))
            "
          />
        </section>
      </div>
      <section>
        <h2>{{ t("heat") }}</h2>
        <div class="scroller">
          <div v-for="(k, j) in tests" class="heat">
            <span>{{ k.split(".")[0] }} · {{ t(k) }}</span
            ><button
              v-for="(cells, i) in r.matrix"
              :class="cells[j]"
              :title="`#${+i + 1} · ${t(cells[j])}`"
              @click="
                idx = +i;
                detail = true;
              "
            />
          </div>
        </div>
        <p class="row">
          <span v-for="s in ['pass', 'fail', 'na']" :class="s"
            >■ {{ t(s) }}</span
          >
        </p>
      </section>
      <section>
        <div class="row wrap">
          <button
            v-for="flag in [false, true]"
            :class="{ primary: flag === detail }"
            @click="
              detail = flag;
              sort = '';
            "
          >
            {{ t(flag ? "detail_tab" : "batch_tab") }}</button><input
            class="end"
            type="search"
            :placeholder="t('search')"
            v-model="search"
          /><label
            ><input type="checkbox" v-model="fail" />{{ t("onlyFail") }}</label
          >
        </div>
        <template v-if="detail && sample"
          ><div class="row wrap my-3">
            {{ t("sample")
            }}<input
              type="number"
              min="1"
              :max="r.ids.length"
              :value="idx + 1"
              @change="
                idx =
                  Math.min(
                    r.ids.length,
                    Math.max(
                      1,
                      Math.floor(
                        Number(($event.target as HTMLInputElement).value),
                      ),
                    ),
                  ) - 1
              "
            />
            / {{ r.ids.length }} · #{{ sample.record.id }} ·
            {{ fileName(meta.sources[sample.record.file_id - 1]) }} ·
            {{ sample.record.offset }} + {{ sample.record.length }} bit
          </div>
          <p>SHA-256 · {{ sample.record.sha256 }}</p></template
        >
        <p v-else>{{ t("batch") }}</p>
        <div class="scroller">
          <table>
            <thead>
              <tr>
                <th v-for="k in headers" @click="order(k)">
                  {{ t(k) }} {{ sort === k ? (desc ? "↓" : "↑") : "" }}
                </th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="row in table.slice(offset, offset + 100)"
                :class="{ failed: row.state === 'fail' }"
              >
                <td
                  v-for="k in headers"
                  :class="k === 'state' ? row.state : ''"
                >
                  <small v-if="k === 'test'"
                    >{{ row.standard.toUpperCase() }} · </small
                  >{{ format(row[k], k) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="row mt-3">
          {{ offset + Number(!!table.length) }} –
          {{ Math.min(offset + 100, table.length) }} / {{ table.length
          }}<button class="end" :disabled="!offset" @click="offset -= 100">
            {{ t("previous") }}</button
          ><button
            :disabled="offset + 100 >= table.length"
            @click="offset += 100"
          >
            {{ t("following") }}
          </button>
        </div>
      </section></template
    ></template
  >
</template>
<style>
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 15px;
}
.stats b {
  display: block;
  font-size: 26px;
}
.stats span {
  color: var(--muted);
}
.pass {
  color: #078579;
}
.fail {
  color: #ad514c;
}
.na {
  color: #77889c;
}
.failed {
  background: #fff5f3;
}
.heat {
  display: flex;
  gap: 3px;
  align-items: center;
  padding: 2px 0;
  font-size: 12px;
}
.heat span {
  flex: 0 0 200px;
}
.heat button {
  width: 15px;
  flex-shrink: 0;
  height: 15px;
  padding: 0;
  border: none;
  border-radius: 3px;
  background: #53b8ac;
}
.heat button.fail {
  background: #cc8179;
}
.heat button.na {
  background: #c5cfdf;
}
table {
  width: 100%;
  font-size: 13px;
  text-align: left;
}
td,
th {
  padding: 10px 9px;
  border-bottom: 1px solid var(--line);
  min-width: 65px;
  overflow-wrap: anywhere;
}
th {
  position: sticky;
  top: 0;
  background: #ecf2fa;
  cursor: pointer;
  white-space: nowrap;
}
td:first-child {
  min-width: 160px;
}
td:last-child {
  min-width: 90px;
}
tr:hover {
  background: #f0f6ff;
}
</style>
