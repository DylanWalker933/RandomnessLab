import { ref, watch, reactive, computed } from "vue";
import { getCurrentWebview } from "@tauri-apps/api/webview";
import { open } from "@tauri-apps/plugin-dialog";
import { ask, connect, error, lang } from "./api";
export const words: Record<string, string[]> = {
  machine: ["显示系统负载", "Show system load", "Afficher la charge système"],
  runsCount: ["累计任务", "Total runs", "Tests lancés"],
  library: ["数据集", "Datasets", "Jeux de données"],
  lab: ["生成实验室", "Generator lab", "Génération"],
  generators: ["随机数生成器", "Generators", "Générateurs"],
  reference: ["NIST 参考样本", "NIST references", "Références NIST"],
  genAdd: ["生成并加入数据集", "Generate and add", "Générer et ajouter"],
  fileCount: ["文件数量", "Files", "Fichiers"],
  perFile: ["每个文件的位数", "Bits per file", "Bits par fichier"],
  totalBytes: ["预计占用", "Estimated size", "Taille estimée"],
  rangeError: [
    "文件数需为 1–1,000 的整数",
    "Enter 1–1,000 whole files",
    "Saisissez un entier de 1 à 1 000",
  ],
  batchHelp: [
    "首份使用所填种子，后续文件自动派生种子。",
    "The first file uses this seed. Later seeds are derived automatically.",
    "La première graine est celle saisie. Les suivantes sont dérivées automatiquement.",
  ],
  t0ShortName: [
    "T0 不相交性检验",
    "T0 disjointness test",
    "T0 · Test de disjonction",
  ],
  t0Scope: [
    "每个文件前 3,145,728 位",
    "First 3,145,728 bits per file",
    "3 145 728 premiers bits par fichier",
  ],
  exportPrepare: ["准备报告", "Preparing report", "Préparation du rapport"],
  exportWrite: ["整理报告内容", "Preparing content", "Préparation du contenu"],
  exportPrint: [
    "渲染 PDF 分段",
    "Rendering PDF sections",
    "Rendu des parties PDF",
  ],
  exportMerge: [
    "合并并校验 PDF",
    "Merging and checking PDF",
    "Fusion et vérification du PDF",
  ],
  exportSave: ["保存文件", "Saving files", "Enregistrement des fichiers"],
  genBusy: ["正在生成…", "Generating…", "Génération…"],
  localFile: [
    "自动保存到本版数据目录",
    "Save in this version’s data folder",
    "Enregistrer dans le dossier de cette version",
  ],
  saveAs: ["选择保存位置", "Choose location", "Choisir le dossier"],
  genHelp: [
    "每次从操作系统获取新数据，无法用种子复现。",
    "Fresh system data on every run. No replay seed.",
    "Nouvelles données système à chaque génération, sans graine de reproduction.",
  ],
  seedHelp: [
    "相同种子可复现实验。种子会写入历史和报告，请勿输入敏感信息。",
    "The same seed reproduces the stream. Seeds appear in history and reports. Use public test values only.",
    "La graine reproduit la séquence et figure dans l’historique et les rapports. Utilisez une valeur publique.",
  ],
  fixedHelp: [
    "截取原样本的前 N 位，不循环填充。固定序列仅用于对照实验。",
    "Takes the first N bits without repetition. Fixed data for comparison only.",
    "Les N premiers bits sont extraits sans répétition. Données fixes à titre de comparaison.",
  ],
  limit: ["可用上限", "Maximum", "Maximum"],
  preset: ["恢复默认种子", "Reset seed", "Graine par défaut"],
  short: [
    "不足一段，可调小切分长度或保留尾段",
    "Shorter than a sample. Reduce the sample length or keep the tail.",
    "Réduisez la longueur des échantillons ou conservez la fin.",
  ],
  t0short: [
    "长度不足，T0 将标记为不可判定",
    "Too short for T0. Result will be inconclusive.",
    "Longueur insuffisante pour T0. Résultat non concluant.",
  ],
  onlyT0: ["仅选 T0", "Select T0 only", "Sélectionner T0 seul"],
  noSegments: [
    "没有可检测的完整样本，已保存文件预检结果。",
    "No complete samples. File screening results saved.",
    "Aucun échantillon complet. Résultats du prétest enregistrés.",
  ],
  sampleCount: ["已检测样本", "Samples tested", "Échantillons testés"],
  storage: ["本地数据库", "Local database", "Base de données locale"],
  goData: ["管理数据集", "Manage datasets", "Gérer les données"],
  allSources: ["全部数据集", "All datasets", "Tous les jeux"],
  restore: ["复用设置", "Reuse settings", "Réutiliser"],
  query: [
    "按文件、日期或标准搜索",
    "Search file, date or standard",
    "Fichier, date ou norme",
  ],
  summaryPreview: [
    "预览 HTML 摘要",
    "Preview HTML summary",
    "Aperçu du résumé HTML",
  ],
  compareRun: ["对比批次", "Compare runs", "Comparer les lots"],
  distribution: [
    "P 值分布",
    "P-value distribution",
    "Distribution des valeurs p",
  ],
  scatter: [
    "P 值散点 · 前 4,000 个",
    "P-values · first 4,000",
    "Valeurs p · 4 000 premières",
  ],
  compare: ["数据集对比", "Compare datasets", "Comparaison des jeux"],
  heat: [
    "检测热力图 · 前 100 个样本",
    "Heatmap · first 100 samples",
    "Carte · 100 premiers échantillons",
  ],
  search: [
    "搜索检测项或子项",
    "Search tests or subtests",
    "Chercher un test ou sous-test",
  ],
  onlyFail: ["仅未通过", "Failures only", "Échecs uniquement"],
  metricRate: [
    "子项通过率",
    "Subtest pass rate",
    "Taux de réussite des sous-tests",
  ],
  previous: ["上一页", "Previous", "Précédent"],
  following: ["下一页", "Next", "Suivant"],
  folder: ["导入文件夹", "Import folder", "Importer un dossier"],
  group: ["分组", "Group", "Groupe"],
  memo: ["备注", "Notes", "Notes"],
  inspect: ["预览", "Inspect", "Aperçu"],
  duplicate: ["重复内容", "Duplicate", "Doublon"],
  drop: [
    "拖入文件或文件夹，或点击导入文件",
    "Drop files or folders, or click Add files",
    "Déposez des fichiers ou dossiers ou cliquez sur Ajouter des fichiers",
  ],
  config: ["检测参数", "Parameters", "Paramètres"],
  duration: ["用时", "Elapsed", "Durée"],
  eta: ["预计剩余", "Remaining", "Temps restant"],
  cachedCount: ["缓存命中", "Cache hits", "En cache"],
  remove: ["移出列表", "Remove from list", "Retirer de la liste"],
  datasetName: ["名称", "Name", "Nom"],
  oneRatio: ["1 的占比", "Ratio of ones", "Proportion de 1"],
  home: ["工作台", "Overview", "Accueil"],
  data: ["数据集管理", "Datasets", "Jeux de données"],
  run: ["随机性检测", "Testing", "Tests"],
  analysis: ["结果分析", "Analysis", "Analyse"],
  history: ["历史记录", "History", "Historique"],
  report: ["报告中心", "Reports", "Rapports"],
  guide: ["标准说明", "Standards", "Normes"],
  settings: ["系统设置", "Settings", "Préférences"],
  offline: ["本地离线模式", "Local processing", "Traitement local"],
  ready: ["引擎就绪", "Engine ready", "Moteur prêt"],
  new: ["新建检测", "New test", "Nouveau test"],
  recent: ["最近检测", "Recent runs", "Tests récents"],
  empty: ["还没有检测记录", "No runs yet", "Aucun test enregistré"],
  intro: [
    "从一组数据开始",
    "Start with a dataset",
    "Commencez par vos données",
  ],
  hint: [
    "导入本地文件，或生成随机序列与 NIST 参考样本。",
    "Import files, generate random bits or use NIST reference data.",
    "Importez vos fichiers, générez des bits ou utilisez les références NIST.",
  ],
  quick: ["快速检测", "Quick test", "Test rapide"],
  items: ["检测项", "tests", "tests"],
  soon: ["此模块尚在开发中", "Under development", "En développement"],
  workspace: ["工作空间", "Workspace", "Espace de travail"],
  resources: ["资源", "Resources", "Ressources"],
};
export const catalog = ref<{
  version: string;
  db: string;
  labels: Record<string, string[]>;
  standards: Record<string, string>;
  tests: Record<string, string[]>;
}>({ version: "", db: "", labels: {}, standards: {}, tests: {} });
export const t = (k: string) =>
  (words[k] || catalog.value.labels[k] || catalog.value.tests[k])?.[
    lang.value
  ] ?? k;
export const langs = ["简体中文", "English", "Français"];
export const page = ref("home"),
  ready = ref(false),
  busy = ref(false),
  last = ref<any>(null);
export const history = ref<any[]>([]);
export const hasResults = (meta: any) =>
  !!(meta?.completed || (meta?.t0 && meta.sources?.some((s: any) => s.t0)));
export const reportSource = ref(0);
export async function refresh() {
  history.value = await ask("history");
  if (!last.value) last.value = history.value.find((x) => hasResults(x[2]));
}
export const keys = (f: string) =>
  Object.keys(catalog.value.tests).filter((k) => k.startsWith(f + "."));
export type Generator = {
  kind: string;
  names: string[];
  limit: number;
  seed: string | null;
  reference: boolean;
};
export const generators = ref<Generator[]>([]);
export const labOpen = ref(false),
  generating = ref(false);
export const originName = (f: Source) =>
  generators.value.find((g) => g.kind === f.generated?.kind)?.names[
    lang.value
  ] || t("uploaded");
export type Source = {
  generated?: {
    kind: string;
    seed: string | null;
    bits: number;
    sha256: string;
  };
  path: string;
  name: string;
  format: string;
  group: string;
  memo: string;
  size: number;
  selected: boolean;
  info?: {
    bits: number;
    ones: number;
    sha: string;
    hex: string;
    binary: string;
  };
};
export const files = ref<Source[]>([]),
  chosen = computed(() => files.value.filter((f) => f.selected));
export const params = reactive({
  length: 1000000,
  alpha: 0.01,
  workers: 4,
  keep_tail: false,
  preview: false,
  t0: false,
  tests: [] as string[],
});
export const progress = reactive({
  start: 0,
  total: 0,
  done: 0,
  cached: 0,
  item: "",
  sample: 0,
  paused: false,
  stopping: false,
});
export const mode = ref("auto");
export async function add(paths: string[]) {
  if (!paths.length || busy.value) return;
  const incoming: Source[] = await ask("files", { paths, format: mode.value });
  for (const f of incoming) {
    const found = files.value.find(
      (x) => x.path.toLowerCase() === f.path.toLowerCase(),
    );
    if (found) found.selected = true;
    else files.value.push(f);
  }
}
export async function pick(folder = false) {
  const paths = await open({ directory: folder, multiple: true });
  if (paths) await add(Array.isArray(paths) ? paths : [paths]);
}
export async function launch() {
  if (!chosen.value.length || (!params.tests.length && !params.t0))
    throw Error(t("error_need_input"));
  if (busy.value || generating.value) return;
  busy.value = true;
  error.value = "";
  last.value = null;
  Object.assign(progress, {
    start: Date.now(),
    total: 0,
    done: 0,
    cached: 0,
    item: "",
    sample: 0,
    paused: false,
    stopping: false,
  });
  try {
    await ask("start", {
      ...params,
      files: chosen.value.map(({ path, format, generated }) => ({
        path,
        format,
        generated,
      })),
    });
  } catch (e) {
    busy.value = false;
    throw e;
  }
}
export async function control(op: string) {
  await ask(op);
  progress.paused = op === "pause";
  progress.stopping = op === "stop";
}
watch(
  lang,
  (l) => {
    localStorage.setItem("language", String(l));
    document.documentElement.lang = ["zh", "en", "fr"][l];
  },
  { immediate: true },
);
watch(page, () => document.querySelector("main")?.scrollTo(0, 0));
export async function init() {
  await connect((event, v) => {
    if (event === "prepared") progress.total = v;
    if (event === "progress") [progress.done, progress.cached] = v;
    if (event === "test") [progress.sample, progress.item] = v;
    if (event === "offline") {
      ready.value = false;
      busy.value = false;
      error.value = "Engine offline";
    }
    if (event === "finish") {
      busy.value = false;
      last.value = v;
      if (v[1] === "error") error.value = v[2].error;
      else if (hasResults(v[2])) page.value = "analysis";
      refresh().catch((e) => (error.value = String(e)));
    }
  });
  const info = await ask("hello");
  generators.value = await ask("generators");
  info.standards = Object.fromEntries(
    ["nist", "gm", "bsi"].map((f) => [f, info.standards[f]]),
  );
  info.tests = Object.fromEntries(
    info.order.map((k: string) => [k, info.tests[k]]),
  );
  catalog.value = info;
  ready.value = true;
  const prefix = "lab-" + catalog.value.version;
  files.value = JSON.parse(localStorage.getItem(prefix) || "[]");
  params.tests = keys("nist");
  await refresh();
  watch(
    files,
    () =>
      localStorage.setItem(
        prefix,
        JSON.stringify(files.value, (k, v) => (k === "info" ? undefined : v)),
      ),
    { deep: true },
  );
  await getCurrentWebview().onDragDropEvent(async (e) => {
    if (e.payload.type === "drop" && !busy.value) {
      page.value = "data";
      try {
        await add(e.payload.paths);
      } catch (e) {
        error.value = String(e);
      }
    }
  });
}
