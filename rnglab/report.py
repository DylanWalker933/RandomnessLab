"""The three report languages share one set of fields and rendering functions."""

from contextlib import closing
import csv
from html import escape
import json
from pathlib import Path

from .catalog import TESTS
from .engine import connect, rows, summarize, timestamp
from .model import decision


LANGUAGES = ("zh", "en", "fr")
LANGUAGE_NAMES = ("中文", "English", "Français")
LABELS = {
    "title": ("随机数随机性检测报告", "Randomness test report", "Rapport de tests d’aléa"),
    "run": ("运行信息", "Run information", "Informations d’exécution"),
    "sources": ("数据来源与哈希", "Data sources and hashes", "Sources et empreintes"),
    "settings": ("标准与检测配置", "Standards and settings", "Normes et paramètres"),
    "summary": ("批量结果", "Batch results", "Résultats par lot"),
    "details": ("逐样本结果", "Per-sample results", "Résultats par échantillon"),
    "id": ("样本编号", "Sample ID", "Échantillon"),
    "file": ("文件", "File", "Fichier"),
    "offset": ("位偏移", "Bit offset", "Décalage en bits"),
    "length": ("比特数", "Bits", "Bits"),
    "format": ("格式", "Format", "Format"),
    "sha": ("SHA-256", "SHA-256", "SHA-256"),
    "count": ("样本数", "Samples", "Échantillons"),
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
    "preview": ("预检（最多前 10 段）", "Preview (up to the first 10 samples)",
                "Prétest (jusqu’aux 10 premiers échantillons)"),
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
    "meaning": ("结论适用于该批样本和所选检验。BSI 项为 v2.35 草案的离线评估，设备认证还需结合随机源模型及采样环境。样本 SHA-256 按 MSB 优先打包，末字节补零，比特数单独记录。",
                "Decisions apply to these samples and selected tests. BSI items implement offline evaluation from the v2.35 draft; device certification also requires a source model and sampling conditions. Sample SHA-256 uses MSB-first packing with zero padding and the exact length recorded separately.",
                "Les décisions portent sur ces échantillons et les tests sélectionnés. Les tests BSI suivent le projet v2.35 hors ligne. La certification exige aussi un modèle de source et les conditions de prélèvement. SHA-256 utilise les bits de poids fort en premier, complète le dernier octet par des zéros et consigne la longueur exacte."),
    "all_parts": ("全部子项", "All subtests", "Tous les sous-tests"),
    "word_csv": ("逐样本统计量、P 值、参数与哈希见同名明细 CSV。",
                 "See the accompanying CSV for per-sample statistics, p-values, parameters and hashes.",
                 "Consulter le fichier CSV associé pour les statistiques, valeurs p, paramètres et empreintes par échantillon."),
}
DETAIL_KEYS = ("id", "file", "offset", "length", "sha", "standard", "test", "part",
               "stat", "p", "state", "parameters", "reason")
SUMMARY_KEYS = ("length", "standard", "test", "part", "passed", "valid", "missing",
                "rate", "minimum", "uniformity", "state")
SOURCE_KEYS = ("file", "format", "length", "count", "dropped", "sha")
FORMAT_NAMES = {
    "raw": ("原始二进制", "Packed binary", "Binaire compacté"),
    "bits": ("01 文本", "ASCII bits", "Bits ASCII"),
    "hex": ("十六进制文本", "Hexadecimal text", "Texte hexadécimal"),
}


def tr(key, lang=0):
    return LABELS[key][lang]


def note(key, lang=0):
    return tr("length_reason" if key == "length" else key, lang) if key else ""


def fmt(value):
    return "—" if value is None else f"{value:.9g}" if isinstance(value, float) else str(value)


def metadata_rows(meta, status, lang):
    return [(tr(key, lang), value) for key, value in (
        ("state", tr(status, lang)), ("mode", tr("preview" if meta["preview"] else "all", lang)),
        ("app", meta["version"]), ("environment", meta["environment"]), ("start", meta["start"]),
        ("finish", meta["finish"]), ("generated", timestamp()), ("length", meta["length"]),
        ("tail", tr("yes" if meta["keep_tail"] else "no", lang)), ("workers", meta["workers"]),
        ("complete", f'{meta["completed"]} / {meta["total"]}'),
        ("alpha", f'NIST / Coron = {meta["alpha"]}; GM/T = 0.01'),
    )]


def details(records, meta, lang):
    sources = {source["id"]: source["path"] for source in meta["sources"]}
    for sample, tests in records:
        for test, outcome in tests.items():
            family = test.split(".", 1)[0]
            alpha = 0.01 if family == "gm" else meta["alpha"]
            parameters = json.dumps(outcome["parameters"], ensure_ascii=False, separators=(", ", ": "))
            for metric in outcome["metrics"]:
                yield (sample["id"], sources[sample["file_id"]], sample["offset"], sample["length"],
                       sample["sha256"], meta["standards"][family], TESTS[test].names[lang],
                       metric["key"], fmt(metric["statistic"]), fmt(metric["p"]),
                       tr(decision(metric, alpha), lang), parameters, note(metric["reason"], lang))


def batch_rows(summary, meta, lang):
    for row in summary:
        test = row["test"]
        rate = row["passed"] / row["n"] if row["n"] else None
        yield (row["length"], meta["standards"][test.split(".", 1)[0]], TESTS[test].names[lang],
               tr("all_parts", lang) if row["part"] == "ALL" else row["part"], row["passed"], row["n"], row["missing"],
               "—" if rate is None else f"{rate:.2%}",
               "—" if row["minimum"] is None else f'{row["minimum"]:.2%}',
               fmt(row["uniformity"]), tr(row["state"], lang))


def html_table(stream, headers, records):
    stream.write("<table><thead><tr>")
    for heading in headers:
        stream.write(f"<th>{escape(str(heading))}</th>")
    stream.write("</tr></thead><tbody>\n")
    for record in records:
        stream.write("<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in record) + "</tr>\n")
    stream.write("</tbody></table>\n")


def word_table(doc, headers, records):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Light Shading Accent 1"
    for cell, value in zip(table.rows[0].cells, headers):
        cell.text = str(value)
    for row in records:
        for cell, value in zip(table.add_row().cells, row):
            cell.text = str(value)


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


def report_sections(connection, run_id, status, meta, lang):
    totals, summary = summarize(rows(connection, run_id), meta)
    statuses = [f"{tr(key, lang)} {totals.get(key, 0)}" for key in ("pass", "fail", "na")]
    batch_status = "fail" if any(r["state"] == "fail" for r in summary) else "na"
    if status == "finished" and summary and all(r["state"] == "pass" for r in summary):
        batch_status = "pass"
    verdict = f'{tr("summary", lang)} · {tr(batch_status, lang)}'
    source_rows = [(s["path"], FORMAT_NAMES[s["format"]][lang], s["bits"], s["samples"],
                    s["dropped"], s["sha256"]) for s in meta["sources"]]
    settings = [(meta["standards"][key.split(".", 1)[0]], TESTS[key].names[lang])
                for key in meta["tests"]]
    labels = lambda keys: [tr(key, lang) for key in keys]
    detail_headers = labels(DETAIL_KEYS)
    sections = [
        ("run", labels(("parameters", "stat")), metadata_rows(meta, status, lang)),
        ("sources", labels(SOURCE_KEYS), source_rows),
        ("settings", labels(("standard", "test")), settings),
        ("summary", labels(SUMMARY_KEYS), list(batch_rows(summary, meta, lang))),
    ]
    return statuses, verdict, sections, detail_headers


def html_style(multilingual):
    language_css = """
.language-nav{position:sticky;top:0;z-index:2;display:flex;gap:8px;align-items:center;
background:#eef3f5;padding:10px 0;margin-bottom:18px;border-bottom:1px solid #d7e4e9}
.language-nav a{padding:5px 10px;border-radius:4px;background:#dcebec;color:#12354b;text-decoration:none}
.language-section{padding-top:12px;margin-top:32px;border-top:1px solid #d7e4e9}
""" if multilingual else ""
    print_css = """
.language-nav{display:none}.language-section:not(:first-of-type){page-break-before:always}
""" if multilingual else ""
    return f"""<style>
body{{font:14px system-ui,sans-serif;color:#172f3c;max-width:1480px;margin:28px auto;padding:0 18px}}
h1{{color:#12354b}}h2{{margin-top:28px;color:#086558}}p{{max-width:90ch}}
table{{border-collapse:collapse;width:100%;font-size:12px}}
th,td{{text-align:left;padding:5px 7px;border-bottom:1px solid #d7e4e9;overflow-wrap:anywhere}}
th{{color:#fff;background:#24536a}}tr:nth-child(even){{background:#f1f6f6}}
{language_css}
@media print{{@page{{size:A4 landscape;margin:9mm}}body{{margin:0;padding:0}}
tr{{break-inside:avoid}}thead{{display:table-header-group}}table{{font-size:8px}}th{{color:#172f3c}}
{print_css}}}
</style>"""


def html_language_section(stream, connection, run_id, status, meta, lang):
    statuses, verdict, sections, detail_headers = report_sections(
        connection, run_id, status, meta, lang)
    stream.write(f'<section class="language-section" id="{LANGUAGES[lang]}" lang="{LANGUAGES[lang]}">')
    stream.write(f"<h1>{tr('title', lang)}</h1><h2>{tr('conclusion', lang)}</h2>")
    stream.write(f"<p><strong>{escape(verdict)}</strong> · {escape(' · '.join(statuses))}</p>")
    stream.write(f"<p>{tr('batch', lang)}</p><p>{tr('meaning', lang)}</p>")
    for key, headings, records in sections:
        stream.write(f"<h2>{tr(key, lang)}</h2>")
        html_table(stream, headings, records)
    stream.write(f"<h2>{tr('details', lang)}</h2>")
    html_table(stream, detail_headers, details(rows(connection, run_id), meta, lang))
    stream.write("</section>")


def word_language_section(document, connection, run_id, status, meta, lang):
    statuses, verdict, sections, detail_headers = report_sections(
        connection, run_id, status, meta, lang)
    document.add_heading(tr("title", lang), 0)
    document.add_heading(tr("conclusion", lang), 1)
    document.add_paragraph(verdict + " | " + " · ".join(statuses))
    document.add_paragraph(tr("batch", lang))
    for key, headings, records in sections:
        document.add_heading(tr(key, lang), 1)
        word_table(document, headings, records)
    document.add_paragraph(tr("meaning", lang))
    document.add_paragraph(tr("word_csv", lang))
    return detail_headers


def export(path, db, run_id, status, meta, lang=0, languages=None):
    path = Path(path)
    selected = selected_languages(lang, languages)
    with closing(connect(db)) as connection:
        if path.suffix.lower() == ".docx":
            from docx import Document
            from docx.enum.section import WD_ORIENT
            from docx.shared import Cm, Pt

            document = Document()
            section = document.sections[0]
            section.orientation = WD_ORIENT.LANDSCAPE
            section.page_width, section.page_height = Cm(29.7), Cm(21)
            section.left_margin = section.right_margin = Cm(1.65)
            document.styles["Normal"].font.size = Pt(9)
            csv_paths = []
            for index, report_lang in enumerate(selected):
                if index:
                    document.add_page_break()
                detail_headers = word_language_section(
                    document, connection, run_id, status, meta, report_lang)
                if len(selected) == 1:
                    csv_path = path.with_suffix(".csv")
                else:
                    csv_path = path.with_name(f"{path.stem}.{LANGUAGES[report_lang]}.csv")
                with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(detail_headers)
                    writer.writerows(details(rows(connection, run_id), meta, report_lang))
                csv_paths.append(csv_path)
            document.save(path)
            return (path, *csv_paths)

        with path.open("w", encoding="utf-8") as stream:
            multilingual = len(selected) > 1
            stream.write(f'<!doctype html><html lang="{LANGUAGES[selected[0]]}"><meta charset="utf-8">')
            stream.write(f"<title>{tr('title', selected[0])}</title>")
            stream.write(html_style(multilingual) + "<body>")
            if multilingual:
                stream.write('<nav class="language-nav">')
                for report_lang in selected:
                    stream.write(
                        f'<a href="#{LANGUAGES[report_lang]}">{LANGUAGE_NAMES[report_lang]}</a>')
                stream.write("</nav>")
            for report_lang in selected:
                html_language_section(
                    stream, connection, run_id, status, meta, report_lang)
            stream.write("</body></html>")
        return (path,)
