<script setup lang="ts">
import { t, keys, catalog } from "./lab";
import { lang } from "./api";
const explanations: Record<string, string[]> = {
  frequency: [
    "检查 0 与 1 的总体平衡",
    "Check the balance of zeros and ones",
    "Vérifier l’équilibre des bits",
    "n ≥ 100 · z = (2Σx − n) / √n",
  ],
  block: [
    "比较分块后的局部比例",
    "Compare local proportions",
    "Comparer les proportions locales",
    "χ² = 4M Σ(πᵢ − ½)² · M = 128 (NIST), 100 (GM/T)",
  ],
  runs: [
    "统计连续相同比特段数",
    "Count constant runs",
    "Compter les suites constantes",
    "V = 1 + Σ[xᵢ ≠ xᵢ₊₁]",
  ],
  longest: [
    "统计块内最长连续 1",
    "Longest run of ones per block",
    "Plus longue suite de 1 par bloc",
    "max ℓ : 1ℓ",
  ],
  rank: [
    "检查线性相关性",
    "Check linear dependence",
    "Dépendance linéaire",
    "rank GF(2) · 32 × 32",
  ],
  dft: [
    "查找周期性峰值",
    "Detect periodic peaks",
    "Détecter les pics périodiques",
    "|FFT(2x−1)| · √(n ln 20)",
  ],
  nonoverlap: [
    "统计不重叠的模板出现次数",
    "Count disjoint matches",
    "Compter les motifs disjoints",
    "m = 9 · 148",
  ],
  overlap: [
    "允许模板匹配位置重叠",
    "Include overlapping matches",
    "Inclure les chevauchements",
    "111111111",
  ],
  universal: [
    "分析重复字的间距",
    "Distances between repeated words",
    "Distances entre mots répétés",
    "mean(log₂ Dᵢ)",
  ],
  linear: [
    "分析最短线性反馈移位寄存器长度",
    "Shortest linear feedback shift register",
    "Longueur minimale du registre à rétroaction linéaire",
    "Berlekamp–Massey · M = 500",
  ],
  serial: [
    "比较重叠字的分布",
    "Compare overlapping word counts",
    "Comparer les mots chevauchants",
    "m = 16 (NIST), 2 / 5 (GM/T)",
  ],
  entropy: [
    "比较相邻阶模式的熵",
    "Compare adjacent pattern entropies",
    "Comparer les entropies de motifs",
    "ApEn = Φₘ − Φₘ₊₁",
  ],
  cusum: [
    "观察累积偏移",
    "Measure cumulative drift",
    "Mesurer la dérive cumulée",
    "max |Σ(2xᵢ−1)|",
  ],
  excursions: [
    "按回零周期统计状态访问次数",
    "State visits per cycle",
    "Visites par cycle",
    "±1 … ±4",
  ],
  excursions_variant: [
    "统计各状态的总访问次数",
    "Total visits per state",
    "Total des visites par état",
    "±1 … ±9",
  ],
  poker: [
    "统计非重叠字的频数",
    "Count non-overlapping words",
    "Fréquences des mots disjoints",
    "m = 4 / 8",
  ],
  runs_distribution: [
    "比较不同长度的游程数量",
    "Compare run lengths",
    "Comparer les longueurs de suites",
    "χ²",
  ],
  derivative: [
    "逐阶对相邻比特异或",
    "Iterate adjacent XOR",
    "Itérer le XOR adjacent",
    "Δxᵢ = xᵢ ⊕ xᵢ₊₁ · k = 3 / 7",
  ],
  autocorrelation: [
    "比较延迟后的比特差异",
    "Compare lagged bits",
    "Comparer les bits décalés",
    "Σ(xᵢ ⊕ xᵢ₊d) · d = 1, 2, 8, 16",
  ],
  raw: [
    "条件频数差与延迟相关",
    "Conditional frequencies and lags",
    "Fréquences conditionnelles et décalages",
    "n ≥ 200000 · Δ ≤ 0.04 / 0.025 · |z| < 4",
  ],
  internal: [
    "检查 1 的数量及扑克统计量",
    "Count ones and check poker statistic",
    "Nombre de 1 et statistique du poker",
    "n ≥ 20000 · 9655 ≤ Σx ≤ 10345 · 1.03 ≤ χ² ≤ 57.4",
  ],
  coron: [
    "通过重复间距估计熵",
    "Estimate entropy from recurrence",
    "Estimer l’entropie par récurrence",
    "n ≥ 225280 · L = 8 · Q = 2560",
  ],
};
</script>
<template>
  <section>
    <p>{{ t("batch") }}</p>
    <p>{{ t("meaning") }}</p>
    <b>NIST / Coron · P ≥ α &nbsp; GM/T · P ≥ 0.01</b>
  </section>
  <section>
    <h2>{{ t("t0") }}</h2>
    <p>{{ t("t0_note") }}</p>
    <code>AIS 20/31 · 2011 · §189 · 65,536 × 48 bit</code>
  </section>
  <section v-for="(title, f) in catalog.standards">
    <h2>{{ title }}</h2>
    <div v-for="k in keys(String(f))" class="source">
      <b>{{ t(k) }}</b> · {{ explanations[k.split(".")[1]]?.[lang] }}
      <p>
        <code>{{ explanations[k.split(".")[1]]?.[3] }}</code>
      </p>
    </div>
  </section>
</template>
