"""The three report languages share one set of fields and rendering functions."""

from contextlib import closing, contextmanager, nullcontext
import csv
from html import escape
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import mkdtemp
import time

from .catalog import TESTS
from .generate import SOURCES
from .engine import connect, rows, summarize, timestamp
from .model import decision


LANGUAGES = ("zh", "en", "fr")
LANGUAGE_NAMES = ("中文", "English", "Français")
LABELS = {
    "title": ("随机数随机性检测报告", "Randomness test report", "Rapport de tests d’aléa"),
    "info": ("检测概览", "Run overview", "Aperçu de l’exécution"),
    "languages": ("报告语言", "Report languages", "Langues du rapport"),
    "contents": ("内容导览", "Contents", "Sommaire"),
    "run": ("运行信息", "Run information", "Informations d’exécution"),
    "sources": ("数据来源与哈希", "Data sources and hashes", "Sources et empreintes"),
    "settings": ("标准与检测配置", "Standards and settings", "Normes et paramètres"),
    "summary": ("批量结果", "Batch results", "Résultats par lot"),
    "datasets": ("按数据集结果", "Results by dataset", "Résultats par jeu de données"),
    "dataset": ("数据集", "Dataset", "Jeu de données"),
    "field": ("项目", "Field", "Champ"),
    "value": ("内容", "Value", "Valeur"),
    "details": ("逐样本结果", "Per-sample results", "Résultats par échantillon"),
    "id": ("样本编号", "Sample ID", "Échantillon"),
    "file": ("文件", "File", "Fichier"),
    "offset": ("位偏移", "Bit offset", "Décalage en bits"),
    "length": ("比特数", "Bits", "Bits"),
    "format": ("格式", "Format", "Format"),
    "sha": ("SHA-256", "SHA-256", "SHA-256"),
    "count": ("样本数", "Samples", "Échantillons"),
    "files": ("文件数", "Files", "Fichiers"),
    "dropped": ("丢弃尾部比特", "Trailing bits discarded", "Bits de fin ignorés"),
    "standard": ("标准", "Standard", "Norme"),
    "test": ("检测项", "Test", "Test"),
    "part": ("子项", "Subtest", "Sous-test"),
    "stat": ("统计量", "Statistic", "Statistique"),
    "p": ("P 值", "P-value", "Valeur p"),
    "state": ("判定", "Decision", "Décision"),
    "parameters": ("参数", "Parameters", "Paramètres"),
    "reason": ("说明", "Note", "Note"),
    "passed": ("通过数", "Passed", "Réussis"),
    "valid": ("有效数", "Evaluable", "Évaluables"),
    "missing": ("不可判定数", "Unevaluable", "Non évaluables"),
    "rate": ("通过率", "Pass rate", "Taux de réussite"),
    "minimum": ("通过率下限", "Minimum pass rate", "Taux minimal"),
    "uniformity": ("均匀性 P 值", "Uniformity p-value", "Valeur p d’uniformité"),
    "pass": ("通过", "Pass", "Réussi"),
    "fail": ("未通过", "Fail", "Échec"),
    "na": ("不可判定", "Inconclusive", "Non concluant"),
    "length_reason": ("有效长度不足", "Insufficient bit length", "Longueur insuffisante"),
    "cycles": ("零返回周期不足", "Too few return cycles", "Cycles de retour insuffisants"),
    "groups": ("条件分组样本不足", "Insufficient conditional observations",
               "Observations conditionnelles insuffisantes"),
    "runs_balance": ("频数前置条件未满足", "Frequency prerequisite failed",
                     "Condition préalable de fréquence non satisfaite"),
    "finished": ("已完成", "Completed", "Terminé"),
    "cancelled": ("已结束（含部分结果）", "Stopped (partial results)", "Arrêté (résultats partiels)"),
    "error": ("执行失败（可能含部分结果）", "Run failed (possibly partial)", "Échec (résultats possiblement partiels)"),
    "preview": ("试跑（最多前 10 段）", "Preview (up to the first 10 samples)",
                "Essai (jusqu’aux 10 premiers échantillons)"),
    "all": ("全量", "Full run", "Exécution complète"),
    "mode": ("运行模式", "Run mode", "Mode d’exécution"),
    "tail": ("保留尾段", "Keep trailing sample", "Conserver le dernier échantillon incomplet"),
    "workers": ("并行进程数", "Worker processes", "Processus de calcul"),
    "yes": ("是", "Yes", "Oui"),
    "no": ("否", "No", "Non"),
    "app": ("软件版本", "Software version", "Version du logiciel"),
    "start": ("开始时间", "Started", "Début"),
    "finish": ("结束时间", "Finished", "Fin"),
    "generated": ("报告生成时间", "Report generated", "Rapport généré"),
    "environment": ("运行环境", "Environment", "Environnement"),
    "complete": ("完成样本 / 队列样本", "Completed / queued samples", "Échantillons terminés / en file"),
    "alpha": ("显著性水平 α", "Significance level α", "Seuil de significativité α"),
    "conclusion": ("汇总结论", "Conclusion", "Conclusion"),
    "batch": ("批量判定按等长样本、检测项和子项汇总。NIST 至少需 55 个有效 P 值，均匀性阈值为 0.0001。GM/T 按 100 万 bit、至少 1000 个有效样本判定。BSI 使用各子项的阈值，Coron 使用 α。",
              "Batch decisions group equal-length samples by test and subtest. NIST requires at least 55 valid p-values and uses a 0.0001 uniformity threshold. GM/T requires at least 1,000 valid 1,000,000-bit samples. BSI uses subtest thresholds; Coron uses α.",
              "Les décisions par lot regroupent les échantillons de même longueur par test et sous-test. NIST exige au moins 55 valeurs p valides (seuil d’uniformité 0,0001). GM/T exige au moins 1 000 échantillons valides de 1 000 000 bits. BSI applique les seuils de chaque sous-test et Coron le seuil α."),
    "meaning": ("结论适用于所选样本和检验。BSI 逐样本项采用 v2.35 草案，设备认证还需随机源模型及采样环境。样本 SHA-256 按 MSB 优先打包，末字节补零，比特数单独记录。",
                "Decisions apply to these samples and selected tests. Per-sample BSI tests follow draft v2.35. Certification also requires a source model and sampling conditions. Sample SHA-256 uses MSB-first packing with zero padding and the exact length recorded separately.",
                "Les décisions portent sur ces échantillons et les tests sélectionnés. Les tests BSI par échantillon suivent le projet v2.35. La certification exige aussi un modèle de source et les conditions de prélèvement. SHA-256 utilise les bits de poids fort en premier, complète le dernier octet par des zéros et consigne la longueur exacte."),
    "all_parts": ("全部子项", "All subtests", "Tous les sous-tests"),
    "word_csv": ("逐样本统计量、P 值、参数与哈希见同名明细 CSV。",
                 "See the accompanying CSV for per-sample statistics, p-values, parameters and hashes.",
                 "Consulter le fichier CSV associé pour les statistiques, valeurs p, paramètres et empreintes par échantillon."),
    "no_records": ("暂无已完成样本", "No completed samples", "Aucun échantillon terminé"),
}
DETAIL_KEYS = ("id", "file", "offset", "length", "sha", "standard", "test", "part",
               "stat", "p", "state", "parameters", "reason")
SUMMARY_KEYS = ("length", "standard", "test", "part", "passed", "valid", "missing",
                "rate", "minimum", "uniformity", "state")
SOURCE_KEYS = ("dataset", "file", "origin", "length", "sha")
FORMAT_NAMES = {
    "raw": ("原始二进制", "Packed binary", "Binaire compacté"),
    "bits": ("01 文本", "ASCII bits", "Bits ASCII"),
    "hex": ("十六进制文本", "Hexadecimal text", "Texte hexadécimal"),
}
REPORT_FORMATS = ("html", "pdf", "html_pdf", "docx", "csv")
LABELS.update({
    "origin": ("数据来源", "Source", "Source"),
    "uploaded": ("用户导入文件", "Imported file", "Fichier importé"),
    "seed": ("实验种子", "Experiment seed", "Graine expérimentale"),
    "fixed": ("固定参考样本", "Fixed reference", "Référence fixe"),
    "t0": ("BSI AIS 31 T0 不相交性预检（2011）", "BSI AIS 31 T0 disjointness screening (2011)",
           "Prétest de disjonction T0 BSI AIS 31 (2011)"),
    "t0_note": ("每个文件取前 3,145,728 比特，分为 65,536 个连续的 48 位块。任意重复即未通过，长度不足则不可判定。仅供离线筛查，独立于批量判定，不构成设备认证。",
                "Per file, the first 3,145,728 bits form 65,536 consecutive 48-bit blocks. Any repeat fails. Short inputs are inconclusive. This offline screen is separate from batch decisions and cannot certify a device.",
                "Par fichier, les 3 145 728 premiers bits forment 65 536 blocs consécutifs de 48 bits. Toute répétition entraîne un échec. Entrée trop courte : résultat non concluant. Ce prétest hors ligne est indépendant du bilan par lot et ne certifie aucun appareil."),
    "repeats": ("重复块数", "Repeated blocks", "Blocs répétés"),
    "t0_only": ("仅文件预检", "File screening only", "Prétest par fichier seul"),
    "file_sha": ("文件 SHA-256", "File SHA-256", "SHA-256 du fichier"),
    'experiment': ('实验名称', 'Experiment', 'Expérience'),
    'institution': ('机构', 'Institution', 'Organisme'),
    'operator': ('检测人员', 'Operator', 'Responsable'),
    'chart': ('子项判定分布', 'Subtest decisions', 'Décisions des sous-tests'),
    'cover': ('报告封面', 'Cover page', 'Page de garde'),
})


def tr(key, lang=0):
    return LABELS[key][lang]


def origin(source, lang):
    info = source.get("generated")
    if not info:
        return tr("uploaded", lang)
    kind = info["kind"]
    name = SOURCES.get(kind, (kind,) * 3)[lang]
    if kind.startswith("reference:"):
        return f'NIST STS 2.1.2 · {tr("fixed", lang)} · {name}'
    if info.get("seed") is not None:
        return f'{name} · {tr("seed", lang)} = {json.dumps(info["seed"], ensure_ascii=False)}'
    return name


def screening_rows(meta, lang):
    for source in meta["sources"]:
        check = source["t0"]
        yield check["state"], (dataset_label(source), source["bits"], fmt(check["duplicates"]),
                               tr(check["state"], lang),
                               tr("length_reason", lang) if check["state"] == "na" else "")


def note(key, lang=0):
    return tr("length_reason" if key == "length" else key, lang) if key else ""


def fmt(value):
    return "—" if value is None else f"{value:.9g}" if isinstance(value, float) else str(value)


def metadata_rows(meta, status, lang):
    return [(tr(key, lang), value) for key, value in (
        ("state", tr(status, lang)), ("mode", tr("t0_only" if not meta["tests"] else
                                              "preview" if meta["preview"] else "all", lang)),
        ("app", meta["version"]), ("environment", meta["environment"]), ("start", meta["start"]),
        ("finish", meta["finish"]), ("generated", timestamp()), ("length", meta["length"]),
        ("tail", tr("yes" if meta["keep_tail"] else "no", lang)), ("workers", meta["workers"]),
        ("complete", f'{meta["completed"]} / {meta["total"]}'),
        ("alpha", f'NIST / Coron = {meta["alpha"]}; GM/T = 0.01'),
    ) if meta["tests"] or key not in {"length", "tail", "workers", "complete", "alpha"}]


def detail_records(records, meta, lang):
    sources = {source["id"]: source["path"] for source in meta["sources"]}
    for sample, tests in records:
        for test, outcome in tests.items():
            family = test.split(".", 1)[0]
            alpha = 0.01 if family == "gm" else meta["alpha"]
            parameters = json.dumps(outcome["parameters"], ensure_ascii=False, separators=(", ", ": "))
            for metric in outcome["metrics"]:
                state = decision(metric, alpha)
                yield state, (sample["id"], sources[sample["file_id"]], sample["offset"],
                              sample["length"], sample["sha256"], meta["standards"][family],
                              TESTS[test].names[lang], metric["key"], fmt(metric["statistic"]),
                              fmt(metric["p"]), tr(state, lang), parameters,
                              note(metric["reason"], lang))


def details(records, meta, lang):
    # CSV keeps one independent T0 row per file, even when no samples fit.
    sources = {s["path"]: s for s in meta["sources"]}
    if meta.get("t0"):
        for source in meta["sources"]:
            result = source["t0"]
            yield ("—", source["path"], 0, min(source["bits"], result["required"]), "—",
                   "BSI AIS 31 (2011)", tr("t0", lang), tr("repeats", lang), fmt(result["duplicates"]),
                   "—", tr(result["state"], lang), "65536 × 48", tr("t0_note", lang),
                   origin(source, lang), source["sha256"])
    for _, row in detail_records(records, meta, lang):
        source = sources[row[1]]
        yield (*row, origin(source, lang), source["sha256"])


def details_with_state(records, meta, lang):
    return detail_records(records, meta, lang)


def batch_row(row, meta, lang):
    test = row["test"]
    rate = row["passed"] / row["n"] if row["n"] else None
    return (row["length"], meta["standards"][test.split(".", 1)[0]], TESTS[test].names[lang],
            tr("all_parts", lang) if row["part"] == "ALL" else row["part"], row["passed"], row["n"],
            row["missing"], "—" if rate is None else f"{rate:.2%}",
            "—" if row["minimum"] is None else f'{row["minimum"]:.2%}',
            fmt(row["uniformity"]), tr(row["state"], lang))


def batch_rows(summary, meta, lang):
    for row in summary:
        yield batch_row(row, meta, lang)


def batch_rows_with_state(summary, meta, lang):
    for row in summary:
        yield row["state"], batch_row(row, meta, lang)


PDF_ROWS = 1200


class ReportStream:
    """One continuous HTML document, plus bounded print jobs at complete row boundaries."""

    def __init__(self, html, print_dir, head):
        self.html = html
        self.print_dir = print_dir
        self.head = head
        self.blocks = []
        self.pages = []
        self.buffer = []
        self.rows = 0

    def write(self, text):
        if self.html:
            self.html.write(text)
        if self.print_dir:
            self.buffer.append(text)

    def begin(self, opening, closing):
        self.blocks.append((opening, closing))
        self.write(opening)

    def end(self):
        self.write(self.blocks.pop()[1])

    def split(self, final=False):
        if not self.print_dir or (not final and self.rows < PDF_ROWS):
            return
        path = self.print_dir / f'part-{len(self.pages)}.html'
        with path.open('w', encoding='utf8') as part:
            part.write(self.head)
            part.writelines(self.buffer)
            part.writelines(end for _, end in reversed(self.blocks))
            part.write('</main></div></body></html>')
        self.pages.append(path)
        self.buffer = [opening for opening, _ in self.blocks]
        self.rows = 0


def html_table(stream, headers, records, class_name="", with_state=False):
    headings = "".join(f"<th>{escape(str(heading))}</th>" for heading in headers)
    stream.begin(f'<div class="table-scroll"><table class="{class_name}"><thead><tr>'
                 f'{headings}</tr></thead><tbody>\n', "</tbody></table></div>\n")
    for record in records:
        stream.split()
        stream.rows += 1
        state = None
        if with_state:
            state, record = record
        row_class = f' class="state-{escape(str(state))}"' if state in {"pass", "fail", "na"} else ""
        stream.write(f"<tr{row_class}>" + "".join(
            f'<td data-label="{escape(str(headers[index]))}">{escape(str(cell))}</td>'
            for index, cell in enumerate(record)) + "</tr>\n")
    stream.end()


def word_table(doc, headers, records):
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Mm, Pt, RGBColor

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = {2: (50, 136), 5: (67, 22, 29, 26, 42)}.get(len(headers))
    table.autofit = not widths
    if widths:
        for col, cell, width in zip(table.columns, table.rows[0].cells, widths):
            col.width = cell.width = Mm(width)
    borders = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        border = OxmlElement(f"w:{side}")
        for attr, val in (("val", "single"), ("sz", "4"), ("color", "D9D9D9")):
            border.set(qn(f"w:{attr}"), val)
        borders.append(border)
    table._tbl.tblPr.append(borders)

    def format_cell(cell, value, header=False, stripe=False):
        cell.text = str(value)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        tc_pr = cell._tc.get_or_add_tcPr()
        margins = tc_pr.find(qn("w:tcMar"))
        if margins is None:
            margins = OxmlElement("w:tcMar")
            tc_pr.append(margins)
        for side, width in (("top", 30), ("bottom", 30), ("left", 60), ("right", 60)):
            node = margins.find(qn(f"w:{side}"))
            if node is None:
                node = OxmlElement(f"w:{side}")
                margins.append(node)
            node.set(qn("w:w"), str(width))
            node.set(qn("w:type"), "dxa")
        if header or stripe:
            shading = OxmlElement("w:shd")
            shading.set(qn("w:fill"), "214B62" if header else "F3F7FA")
            tc_pr.append(shading)
        if header and len(str(value)) <= 12:
            tc_pr.append(OxmlElement("w:noWrap"))
        for paragraph in cell.paragraphs:
            paragraph.alignment = 1 if header else 0
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            if header:
                paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.line_spacing = 1.0
            for run in paragraph.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(7) if header else Pt(7.5)
                run.font.bold = header
                run.font.color.rgb = RGBColor(255, 255, 255) if header else RGBColor(23, 54, 71)
                run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")

    for cell, value in zip(table.rows[0].cells, headers):
        format_cell(cell, value, header=True)
    tr_pr = table.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    tr_pr.append(OxmlElement("w:cantSplit"))
    for index, row in enumerate(records):
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            format_cell(cell, value, stripe=index % 2 == 1)


def selected_languages(lang=0, languages=None):
    values = [lang] if languages is None else list(languages)
    if not values:
        raise ValueError("At least one report language is required")
    selected = []
    for value in values:
        if value not in range(len(LANGUAGES)):
            raise ValueError(f"Unknown report language index: {value}")
        if value not in selected:
            selected.append(value)
    return selected


def report_records(connection, run_id, meta):
    if 'ranges' not in meta:
        yield from rows(connection, run_id)
    else:
        for _, start, end in dataset_ranges(meta):
            yield from dataset_records(connection, run_id, start, end)


def report_sections(connection, run_id, status, meta, lang):
    totals, summary = summarize(report_records(connection, run_id, meta), meta)
    statuses = [f"{tr(key, lang)} {totals.get(key, 0)}" for key in ("pass", "fail", "na")]
    batch_status = "fail" if any(r["state"] == "fail" for r in summary) else "na"
    if status == "finished" and summary and all(r["state"] == "pass" for r in summary):
        batch_status = "pass"
    verdict = f'{tr("summary", lang)} · {tr(batch_status, lang)}'
    if meta.get("t0"):
        states = {s["t0"]["state"] for s in meta["sources"]}
        state = "fail" if "fail" in states else "na" if "na" in states else "pass"
        verdict = (verdict + " · " if meta["tests"] else "") + "T0 · " + tr(state, lang)
        if not meta["tests"]:
            statuses = []
    source_rows = [(f'D{s["id"]}', s["path"], origin(s, lang), s["bits"], s["sha256"])
                   for s in meta["sources"]]
    settings = [(meta["standards"][key.split(".", 1)[0]], TESTS[key].names[lang])
                for key in meta["tests"]]
    labels = lambda keys: [tr(key, lang) for key in keys]
    detail_headers = labels(DETAIL_KEYS)
    sections = [
        ("run", labels(("parameters", "stat")), metadata_rows(meta, status, lang)),
        ("sources", labels(SOURCE_KEYS), source_rows),
    ]
    if meta.get("t0"):
        sections.append(("t0", labels(("dataset", "length", "repeats", "state", "reason")),
                         [r for _, r in screening_rows(meta, lang)]))
    if meta["tests"]:
        sections.extend([
            ("settings", labels(("standard", "test")), settings),
            ("summary", labels(SUMMARY_KEYS), list(batch_rows(summary, meta, lang))),
        ])
    return statuses, verdict, sections, detail_headers, summary


def dataset_ranges(meta):
    if 'ranges' in meta:
        yield from meta['ranges']
        return
    cursor = 0
    completed = meta["total"]
    for source in meta["sources"]:
        available = min(source["samples"], max(0, completed - cursor))
        start = cursor + 1
        end = cursor + available
        yield source, start, end
        cursor += source["samples"]


def dataset_records(connection, run_id, start, end):
    if start > end:
        return
    for record, tests in connection.execute(
            "SELECT meta,tests FROM samples WHERE run=? AND sample BETWEEN ? AND ? "
            "ORDER BY sample", (run_id, start, end)):
        yield json.loads(record), json.loads(tests)


def dataset_label(source):
    return f'D{source["id"]} · {Path(source["path"]).name}'


def dataset_meta_rows(source, lang):
    fields = [
        (tr("dataset", lang), f'D{source["id"]}'),
        (tr("file", lang), source["path"]),
        (tr("origin", lang), origin(source, lang)),
        (tr("format", lang), FORMAT_NAMES[source["format"]][lang]),
        (tr("length", lang), source["bits"]),
        (tr("count", lang), source["samples"]),
        (tr("dropped", lang), source["dropped"]),
        (tr("sha", lang), source["sha256"]),
    ]
    if "t0" in source:
        check = source["t0"]
        fields.append(("T0", tr(check["state"], lang) + " · " + (
            tr("length_reason", lang) if check["state"] == "na"
            else f'{tr("repeats", lang)} {check["duplicates"]}')))
    return fields


def html_style():
    return """<style>
:root{--ink:#173647;--muted:#607785;--navy:#102d41;--navy-2:#173f56;--teal:#087d6d;
--teal-soft:#dff2ed;--line:#d9e5e9;--paper:#fff;--wash:#eef3f5;--shadow:0 14px 36px rgba(16,45,65,.10)}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:linear-gradient(135deg,#edf3f5 0%,#f7faf9 48%,#e9f2f3 100%);
color:var(--ink);font:14px/1.55 "Microsoft YaHei UI",system-ui,sans-serif}
.report-shell{display:grid;grid-template-columns:270px minmax(0,1fr);gap:28px;max-width:1720px;
margin:0 auto;padding:24px}
.sidebar{position:sticky;top:18px;align-self:start;max-height:calc(100vh - 36px);overflow:auto;
background:linear-gradient(165deg,var(--navy),#0b2638);color:#edf7f5;border-radius:20px;
padding:22px 18px;box-shadow:0 18px 40px rgba(10,35,52,.24)}
.brand{display:flex;gap:12px;align-items:center;padding:0 4px 18px;border-bottom:1px solid #345466}
.brand-mark{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;
background:var(--teal);font-size:20px;font-weight:800;color:#fff;box-shadow:0 7px 18px rgba(8,125,109,.35)}
.brand-title{font-size:15px;font-weight:800;letter-spacing:.02em}.brand-sub{margin-top:2px;color:#9fc4c6;font-size:11px}
.sidebar-card{padding:16px 3px;border-bottom:1px solid #2c4c5d}.sidebar-card:last-child{border-bottom:0}
.sidebar-card h2{margin:0 0 10px;color:#9fded5;font-size:11px;letter-spacing:.12em;text-transform:uppercase}
.info-list{display:grid;grid-template-columns:1fr auto;gap:7px 10px;margin:0;font-size:11px}
.info-list dt{color:#9bb9c1}.info-list dd{margin:0;text-align:right;color:#fff;font-weight:700;overflow-wrap:anywhere}
.language-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.language-button,.language-disabled{display:block;text-align:center;padding:6px 4px;border-radius:8px;font-size:11px}
.language-button{background:var(--teal);color:#fff;text-decoration:none;font-weight:700}
.language-button:hover{background:#0b927f}.language-disabled{background:#24485b;color:#6e8d99}
.toc-group{margin-top:12px}.toc-language{display:block;color:#fff;font-size:12px;font-weight:800;
text-decoration:none;padding:5px 8px;border-left:2px solid var(--teal)}
.toc-link{display:block;padding:4px 8px 4px 18px;color:#a9c6cb;font-size:11px;text-decoration:none;
border-left:2px solid #345466;transition:color .15s,background .15s,border-color .15s}
.toc-link:hover,.toc-link.active{color:#fff;background:#21495d;border-left-color:#4bd0bb}
.report-main{min-width:0}.report-language{scroll-margin-top:18px}
.report-language:not(:first-child){margin-top:58px;padding-top:52px;border-top:1px dashed #b9ccd2}
.report-hero{position:relative;overflow:hidden;padding:30px 32px;border-radius:22px;color:#fff;
background:radial-gradient(circle at 88% 0%,rgba(66,201,181,.28),transparent 34%),
linear-gradient(135deg,#102d41,#15506a);box-shadow:var(--shadow)}
.report-hero::after{content:"";position:absolute;right:-70px;bottom:-110px;width:280px;height:280px;
border-radius:50%;border:34px solid rgba(255,255,255,.05)}
.eyebrow{color:#9fded5;font-size:11px;font-weight:800;letter-spacing:.14em;text-transform:uppercase}
.report-hero h1{position:relative;margin:8px 0 16px;font-size:32px;line-height:1.2}
.verdict-line{position:relative;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.verdict-main{padding:8px 12px;border-radius:9px;background:rgba(255,255,255,.13);font-weight:800}
.status-chip{padding:5px 9px;border-radius:999px;background:rgba(255,255,255,.09);color:#dcecea;font-size:12px}
.scope-note{margin:16px 0 0;max-width:92ch;color:#d2e4e3;font-size:12px}
.content-card{margin-top:18px;padding:20px 22px;border:1px solid rgba(217,229,233,.9);
border-radius:17px;background:var(--paper);box-shadow:var(--shadow);scroll-margin-top:18px}
.content-card h2{margin:0 0 13px;padding-left:12px;border-left:4px solid var(--teal);
color:#15384a;font-size:18px}
.table-scroll{overflow:auto;max-width:100%;border:1px solid var(--line);border-radius:12px;
background:#fff;overscroll-behavior-x:contain}
table{width:max-content;min-width:100%;border-collapse:separate;border-spacing:0;font-size:12px}
th,td{padding:9px 11px;text-align:left;vertical-align:top;border-bottom:1px solid #e6eef0;
overflow-wrap:anywhere}
th{position:sticky;top:0;z-index:2;background:#214b62;color:#fff;font-size:11px;letter-spacing:.02em;
white-space:nowrap}
tbody tr:nth-child(even){background:#f4f8f9}tbody tr:hover{background:#e9f5f2}
tbody tr:last-child td{border-bottom:0}.meta-table td:first-child{width:190px;font-weight:700;color:#365768}
.detail-table td,.summary-table td{min-width:88px}.detail-table td{max-width:360px}
.detail-table thead th:first-child,.detail-table tbody td:first-child{position:sticky;left:0;z-index:1;
background:#fff;box-shadow:1px 0 0 #e1eaed}.detail-table thead th:first-child{z-index:3;background:#214b62}
.detail-table tbody tr:nth-child(even) td:first-child{background:#f4f8f9}
.detail-table tbody tr:hover td:first-child{background:#e9f5f2}
tbody tr.state-fail{background:#fbf4f3}
tbody tr.state-fail:hover{background:#f6eae8}
.detail-table tbody tr.state-fail td:first-child{background:#fbf4f3;box-shadow:inset 3px 0 #ad7f7b}
.detail-table tbody tr.state-fail:hover td:first-child{background:#f6eae8}
.dataset-block{margin-top:22px;padding-top:22px;border-top:1px solid #dce7ea;scroll-margin-top:18px}
.dataset-block:first-of-type{margin-top:8px;padding-top:8px;border-top:0}
.dataset-header{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin-bottom:12px}
.dataset-badge{display:inline-grid;place-items:center;min-width:42px;padding:5px 8px;border-radius:8px;
background:var(--teal-soft);color:#086558;font-size:11px;font-weight:800}
.dataset-title{font-size:17px;font-weight:800;color:#15384a}.dataset-path{color:var(--muted);font-size:11px;
overflow-wrap:anywhere}.dataset-subtitle{margin:18px 0 9px;color:#28546a;font-size:14px}
.dataset-empty{padding:18px;border:1px dashed #c9dade;border-radius:10px;color:var(--muted);background:#f7fafb}
@media (max-width:980px){.report-shell{grid-template-columns:1fr;padding:14px}.sidebar{position:static;
max-height:none}.report-main{margin-top:4px}.report-hero{padding:24px}.report-hero h1{font-size:26px}}
@media print{@page{size:210mm 297mm;margin:9mm}
body{background:#fff}.report-shell{display:block;max-width:none;padding:0}.sidebar{display:none}
.report-main{margin:0}.report-language:not(:first-child){page-break-before:always}
.report-hero{padding:16px;border-radius:0;box-shadow:none}.report-hero h1{font-size:22px}
.content-card{margin-top:10px;padding:8px 0;border:0;box-shadow:none;break-inside:auto}
.table-scroll{overflow:visible;border:0}table{width:100%;font-size:8px}th,td{padding:4px 5px}
.source-table,.summary-table,.meta-table{table-layout:fixed}
.source-table th:first-child{width:10%}.source-table th:nth-child(4){width:11%}
.summary-table td{min-width:0}.summary-table th,.source-table th{white-space:normal}
.summary-table th:nth-child(2),.summary-table th:nth-child(3){width:14%}
.content-card h2,.dataset-subtitle,.dataset-header{break-after:avoid}
.content-card[id$="-t0"]{break-inside:avoid}
.summary-table th {font-size:9px;padding-inline:3px}
.meta-table th:first-child{width:27%}
th{position:static;color:var(--ink);background:#dce8eb}.detail-table td:first-child{position:static}
tr{break-inside:avoid}thead{display:table-header-group}
.detail-table thead{display:none}.detail-table,.detail-table tbody{display:block;width:100%}
.detail-table tr{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:3px 8px;
padding:6px;border-bottom:1px solid #d7e4e9}
.detail-table td{display:block;min-width:0;max-width:none;padding:1px 2px;border:0;
font-size:6.5px;overflow-wrap:anywhere}
.detail-table td::before{content:attr(data-label) "：";font-weight:700;color:#365768}
.detail-table td:nth-child(2),.detail-table td:nth-child(5),
.detail-table td:nth-child(12),.detail-table td:nth-child(13){grid-column:span 2}
.detail-table tbody tr.state-fail{background:#fbf4f3}
.dataset-block{break-inside:auto}
body{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
</style>"""


def html_sidebar(stream, selected, status, meta):
    lang = selected[0]
    stream.write('<aside class="sidebar"><div class="brand">')
    stream.write('<div class="brand-mark">R</div><div>')
    stream.write('<div class="brand-title">RandomnessLab</div>')
    stream.write(f'<div class="brand-sub">v{escape(meta["version"])}</div></div></div>')
    stream.write(f'<section class="sidebar-card"><h2>{tr("info", lang)}</h2><dl class="info-list">')
    info = (
        ("app", f'v{meta["version"]}'),
        ("generated", timestamp()),
        ("files", len(meta["sources"])),
        ("count", f'{meta["completed"]} / {meta["total"]}'),
        ("test", str(len(meta["tests"])) + (" + T0" if meta.get("t0") else "")),
        ("mode", tr("t0_only" if not meta["tests"] else "preview" if meta["preview"] else "all", lang)),
        ("state", tr(status, lang)),
    )
    for key, value in info:
        stream.write(f"<dt>{tr(key, lang)}</dt><dd>{escape(str(value))}</dd>")
    stream.write("</dl></section>")
    stream.write(f'<section class="sidebar-card"><h2>{tr("languages", lang)}</h2><div class="language-grid">')
    for report_lang, name in enumerate(LANGUAGE_NAMES):
        if report_lang in selected:
            stream.write(
                f'<a class="language-button" href="#{LANGUAGES[report_lang]}">{name}</a>')
        else:
            stream.write(f'<span class="language-disabled">{name}</span>')
    stream.write("</div></section>")
    stream.write(f'<section class="sidebar-card"><h2>{tr("contents", lang)}</h2>')
    for report_lang in selected:
        code = LANGUAGES[report_lang]
        stream.write(f'<div class="toc-group"><a class="toc-language" href="#{code}">{LANGUAGE_NAMES[report_lang]}</a>')
        keys = ["run", "sources"]
        if meta.get("t0"):
            keys.append("t0")
        if meta["tests"]:
            keys.extend(["settings", "summary"])
        for index, key in enumerate([*keys, "datasets"]):
            active = " active" if report_lang == selected[0] and index == 0 else ""
            stream.write(
                f'<a class="toc-link{active}" data-toc-target="{code}-{key}" href="#{code}-{key}">'
                f'{tr(key, report_lang)}</a>')
        for source, start, end in dataset_ranges(meta):
            stream.write(
                f'<a class="toc-link" data-toc-target="{code}-dataset-{source["id"]}" '
                f'href="#{code}-dataset-{source["id"]}">{escape(dataset_label(source))}</a>')
        stream.write("</div>")
    stream.write("</section></aside>")


def html_language_section(stream, connection, run_id, status, meta, lang, dataset_done):
    statuses, verdict, sections, detail_headers, summary = report_sections(
        connection, run_id, status, meta, lang)
    code = LANGUAGES[lang]
    stream.split()
    stream.begin(f'<section class="report-language" id="{code}" lang="{code}">', '</section>')
    if meta.get('cover'):
        stream.write('<section class="content-card" style="break-after:page;padding:10% 6%;overflow-wrap:anywhere">')
        stream.write(f'<b>RandomnessLab · {escape(meta["version"])}</b><h1>{tr("title", lang)}</h1>')
        for field in ('experiment', 'institution', 'operator', 'start'):
            stream.write(f'<p>{tr(field, lang)} · {escape(meta.get(field, ""))}</p>')
        stream.write('</section>')
    stream.write('<header class="report-hero">')
    stream.write(
        f'<div class="eyebrow">{LANGUAGE_NAMES[lang]} · v{escape(meta["version"])}'
        f' · {tr("conclusion", lang)}</div>')
    stream.write(f"<h1>{tr('title', lang)}</h1>")
    stream.write('<div class="verdict-line">')
    stream.write(f'<span class="verdict-main">{escape(verdict)}</span>')
    for status_text in statuses:
        stream.write(f'<span class="status-chip">{escape(status_text)}</span>')
    stream.write("</div>")
    if meta["tests"]:
        stream.write(f'<p class="scope-note">{tr("batch", lang)}<br>{tr("meaning", lang)}</p>')
    stream.write("</header>")
    if meta.get('chart') and statuses:
        counts = [int(s.split()[-1]) for s in statuses]
        stream.write(f'<section class="content-card"><h2>{tr("chart",lang)}</h2>')
        for label, count, color in zip(statuses, counts, ('#168879','#b66b61','#899aba')):
            width = count / max(1, sum(counts)) * 100
            stream.write(f'<div>{escape(label)} · {width:.2f}%</div><div style="width:{width}%;border-top:9px solid {color};margin-bottom:10px"></div>')
        stream.write('</section>')
    for key, headings, records in sections:
        table_class = {
            "run": "meta-table", "sources": "source-table",
            "settings": "settings-table", "summary": "summary-table", "t0": "screen-table",
        }[key]
        stream.split()
        stream.begin(f'<section class="content-card" id="{code}-{key}"><h2>{tr(key, lang)}</h2>',
                     '</section>')
        if key == "t0":
            stream.write(f'<p>{tr("t0_note", lang)}</p>')
            html_table(stream, headings, screening_rows(meta, lang), table_class, with_state=True)
        elif key == "summary":
            html_table(stream, headings, batch_rows_with_state(
                summary, meta, lang),
                table_class, with_state=True)
        else:
            html_table(stream, headings, records, table_class)
        stream.end()
    stream.split()
    stream.begin(f'<section class="content-card" id="{code}-datasets"><h2>{tr("datasets", lang)}</h2>',
                 '</section>')
    for index, (source, start, end) in enumerate(dataset_ranges(meta), 1):
        stream.split()
        stream.begin(
            f'<article class="dataset-block" id="{code}-dataset-{source["id"]}">'
            f'<div class="dataset-header"><span class="dataset-badge">D{source["id"]}</span>'
            f'<div><div class="dataset-title">{escape(Path(source["path"]).name)}</div>'
            f'<div class="dataset-path">{escape(source["path"])}</div></div></div>', '</article>')
        html_table(
            stream, [tr("field", lang), tr("value", lang)],
            dataset_meta_rows(source, lang), "meta-table")
        if meta["tests"] and start > end:
            stream.write(f'<div class="dataset-empty">{tr("no_records", lang)}</div>')
        elif meta["tests"]:
            _, dataset_summary = summarize(
                dataset_records(connection, run_id, start, end), meta)
            stream.split()
            stream.begin(f'<h3 class="dataset-subtitle">{tr("summary", lang)}</h3>', '')
            html_table(
                stream, [tr(k, lang) for k in SUMMARY_KEYS],
                batch_rows_with_state(dataset_summary, meta, lang),
                "summary-table", with_state=True)
            stream.end()
            if meta.get('include_details', True):
                stream.split()
                stream.begin(f'<h3 class="dataset-subtitle">{tr("details", lang)}</h3>', '')
                html_table(
                    stream, detail_headers,
                    details_with_state(dataset_records(connection, run_id, start, end), meta, lang),
                    "detail-table", with_state=True)
                stream.end()
        stream.end()
        dataset_done(index)
    if meta["tests"] and not any(start <= end for _, start, end in dataset_ranges(meta)):
        stream.write(f'<div class="dataset-empty">{tr("no_records", lang)}</div>')
    stream.end()
    stream.end()


def word_language_section(document, connection, run_id, status, meta, lang):
    statuses, verdict, sections, detail_headers, _ = report_sections(
        connection, run_id, status, meta, lang)
    document.add_heading(tr("title", lang), 0)
    if meta.get('cover'):
        for field in ('experiment', 'institution', 'operator', 'start'):
            document.add_paragraph(f'{tr(field, lang)} · {meta.get(field, "")}')
        document.add_page_break()
    document.add_heading(tr("conclusion", lang), 1)
    document.add_paragraph(" · ".join([verdict, *statuses]))
    if meta["tests"]:
        document.add_paragraph(tr("batch", lang))
    for key, headings, records in sections:
        document.add_heading(tr(key, lang), 1)
        if key == "t0":
            document.add_paragraph(tr("t0_note", lang)).paragraph_format.keep_with_next = True
        if key == "sources":
            for source in meta["sources"]:
                word_table(document, [tr("field", lang), dataset_label(source)], dataset_meta_rows(source, lang))
            continue
        word_table(document, headings, records)
    if meta["tests"]:
        document.add_paragraph(tr("meaning", lang))
    if meta["tests"] and meta.get('include_details', True):
        document.add_paragraph(tr("word_csv", lang))
    return detail_headers


def export(path, db, run_id, status, meta, lang=0, languages=None, *,
           progress=lambda *_: None, print_dir=None, keep_html=True):
    path = Path(path)
    selected = selected_languages(lang, languages)
    with closing(connect(db)) as connection:
        if path.suffix.lower() in ('.docx', '.csv'):
            from docx import Document
            from docx.enum.section import WD_ORIENT
            from docx.oxml.ns import qn
            from docx.shared import Cm, Mm, Pt, RGBColor

            document = Document()
            section = document.sections[0]
            section.orientation = WD_ORIENT.PORTRAIT
            section.page_width, section.page_height = Mm(210), Mm(297)
            section.left_margin = section.right_margin = Cm(1.2)
            section.top_margin = section.bottom_margin = Cm(1.3)
            for name, size in (("Normal", 8), ("Title", 20), ("Heading 1", 12)):
                style = document.styles[name]
                style.font.name = "Times New Roman"
                style.font.color.rgb = RGBColor(0, 0, 0)
                for border in style._element.xpath("./w:pPr/w:pBdr"):
                    border.getparent().remove(border)
                style.font.size = Pt(size)
                style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
            document.styles["Heading 1"].paragraph_format.space_before = Pt(10)
            document.styles["Heading 1"].paragraph_format.space_after = Pt(4)
            document.styles["Heading 1"].paragraph_format.keep_with_next = True
            csv_paths = []
            for index, report_lang in enumerate(selected):
                progress("exportWrite", index, len(selected))
                if index:
                    document.add_page_break()
                if path.suffix.lower() == '.csv':
                    detail_headers = [tr(k, report_lang) for k in DETAIL_KEYS]
                else:
                    detail_headers = word_language_section(document, connection, run_id, status, meta, report_lang)
                    if not meta.get('include_details', True):
                        continue
                if len(selected) == 1:
                    csv_path = path.with_suffix(".csv")
                else:
                    csv_path = path.with_name(f"{path.stem}.{LANGUAGES[report_lang]}.csv")
                with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow([*detail_headers, tr("origin", report_lang), tr("file_sha", report_lang)])
                    writer.writerows(details(report_records(connection, run_id, meta), meta, report_lang))
                csv_paths.append(csv_path)
            progress("exportWrite", len(selected), len(selected))
            if path.suffix.lower() == '.csv':
                return tuple(csv_paths)
            document.save(path)
            return (path, *csv_paths)

        with (path.open("w", encoding="utf-8") if keep_html else nullcontext()) as html:
            head = (f'<!doctype html><html lang="{LANGUAGES[selected[0]]}"><head>'
                    '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                    f"<title>{tr('title', selected[0])}</title>{html_style()}</head><body>"
                    '<div class="report-shell">')
            main = '<main class="report-main">'
            if html:
                html.write(head)
                html_sidebar(html, selected, status, meta)
                html.write(main)
            stream = ReportStream(html, print_dir, head + main)
            count = len(meta['sources'])
            for index, report_lang in enumerate(selected):
                def dataset_done(n):
                    progress('exportWrite', index * count + n, len(selected) * count)
                dataset_done(0)
                html_language_section(stream, connection, run_id, status, meta, report_lang, dataset_done)
            stream.split(final=True)
            if not html:
                return stream.pages
            html.write("</main></div>")
            html.write("""<script>
const links=[...document.querySelectorAll('[data-toc-target]')];
const byId=new Map(links.map(link=>[link.dataset.tocTarget,link]));
if('IntersectionObserver'in window){
const observer=new IntersectionObserver(entries=>{
for(const entry of entries){if(!entry.isIntersecting)continue;
links.forEach(link=>link.classList.remove('active'));
const active=byId.get(entry.target.id);if(active)active.classList.add('active');}
},{rootMargin:'-15% 0px -70% 0px',threshold:0});
document.querySelectorAll('.content-card[id]').forEach(section=>observer.observe(section));}
</script></body></html>""")
        return stream.pages if print_dir else (path,)


def find_pdf_browser():
    candidates = []
    for name in ("msedge.exe", "chrome.exe"):
        found = shutil.which(name)
        if found:
            candidates.append(Path(found))
    locations = (
        ("PROGRAMFILES(X86)", "Microsoft/Edge/Application/msedge.exe"),
        ("PROGRAMFILES", "Microsoft/Edge/Application/msedge.exe"),
        ("LOCALAPPDATA", "Microsoft/Edge/Application/msedge.exe"),
        ("PROGRAMFILES", "Google/Chrome/Application/chrome.exe"),
        ("PROGRAMFILES(X86)", "Google/Chrome/Application/chrome.exe"),
        ("LOCALAPPDATA", "Google/Chrome/Application/chrome.exe"),
    )
    for variable, suffix in locations:
        root = os.environ.get(variable)
        if root:
            candidates.append(Path(root) / suffix)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise RuntimeError("Microsoft Edge or Google Chrome is required to generate a PDF report")


@contextmanager
def report_workspace(prefix, parent=None):
    directory = Path(mkdtemp(prefix=prefix, dir=parent))
    try:
        yield directory
    finally:
        # Chromium can keep cache handles open after the print process exits.
        # Cleanup must not mask a print error or invalidate a completed report.
        for delay in (0, .1, .3, .6):
            if delay:
                time.sleep(delay)
            try:
                shutil.rmtree(directory)
                break
            except FileNotFoundError:
                break
            except OSError:
                continue


def _pdf_complete(path):
    try:
        with path.open('rb') as stream:
            if stream.read(5) != b'%PDF-':
                return False
            stream.seek(max(0, stream.seek(0, os.SEEK_END) - 1024))
            return stream.read().rstrip().endswith(b'%%EOF')
    except (FileNotFoundError, PermissionError):
        return False


PDF_TIMEOUT = 180  # per bounded print job, not per report


def _wait_for_pdf(printed, deadline):
    # On Windows the launcher can exit successfully before the browser has
    # even loaded the HTML. Keep both the input and profile alive until EOF.
    while not _pdf_complete(printed):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RuntimeError('PDF generation timed out')
        time.sleep(min(.2, remaining))


def export_pdf(html_path, pdf_path):
    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    browser = find_pdf_browser()
    with report_workspace('rnglab-pdf-') as directory:
        profile = directory / 'profile'
        printed = directory / 'report.pdf'
        command = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-pdf-header-footer",
            f"--user-data-dir={profile}",
            f"--print-to-pdf={printed}",
            html_path.as_uri(),
        ]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        deadline = time.monotonic() + PDF_TIMEOUT
        try:
            result = subprocess.run(
                command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=PDF_TIMEOUT, creationflags=creationflags)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("PDF generation timed out") from error
        if result.returncode:
            detail = (result.stderr or b'').decode('utf-8', errors='replace').strip()
            raise RuntimeError(f'PDF generation failed ({result.returncode}): {detail}')
        _wait_for_pdf(printed, deadline)
        # The destination may be on another volume. Replace only after
        # the entire file has been copied successfully on that volume.
        with report_workspace('rnglab-save-', pdf_path.parent) as staging:
            staged = staging / 'report.pdf'
            shutil.copyfile(printed, staged)
            if not _pdf_complete(staged):
                raise RuntimeError('Incomplete PDF copy')
            staged.replace(pdf_path)
        return pdf_path


def _print_parts(parts, destination, progress):
    count = len(parts)
    progress("exportPrint", 0, count)
    if count == 1:
        export_pdf(parts[0], destination)
        progress("exportPrint", 1, 1)
        return

    import pikepdf
    with pikepdf.Pdf.new() as combined:
        for index, part in enumerate(parts, 1):
            printed = export_pdf(part, part.with_suffix('.pdf'))
            with pikepdf.Pdf.open(printed, attempt_recovery=False) as chunk:
                if not len(chunk.pages):
                    raise RuntimeError("Empty PDF part")
                combined.pages.extend(chunk.pages)
            progress("exportPrint", index, count)
        progress("exportMerge", 0, 1)
        with report_workspace('rnglab-merge-', destination.parent) as folder:
            staged = folder / 'merged.pdf'
            combined.save(staged)
            with pikepdf.Pdf.open(staged, attempt_recovery=False) as check:
                if len(check.pages) != len(combined.pages) or not _pdf_complete(staged):
                    raise RuntimeError('Incomplete merged PDF')
            staged.replace(destination)


def export_report(path, db, run_id, status, meta, languages=None, output_format="html",
                  progress=lambda *_: None):
    if output_format not in REPORT_FORMATS:
        raise ValueError(f"Unknown report format: {output_format}")
    path = Path(path)
    if output_format in ('html', 'docx', 'csv'):
        return export(path.with_suffix('.' + output_format), db, run_id, status, meta,
                      languages=languages, progress=progress)
    pdf_path = path.with_suffix(".pdf")
    html_path = path.with_suffix(".html")
    keep = output_format == "html_pdf"
    with report_workspace('rnglab-html-') as directory:
        parts = export(html_path, db, run_id, status, meta, languages=languages,
                       progress=progress, print_dir=directory, keep_html=keep)
        _print_parts(parts, pdf_path, progress)
    return (html_path, pdf_path) if keep else (pdf_path,)
