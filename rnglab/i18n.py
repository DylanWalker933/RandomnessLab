"""User-interface translations for Chinese, English and French."""

LANGUAGE_NAMES = ("中文", "English", "Français")

UI_TEXT = {
    "app_title": ("随机数随机性检测平台", "Randomness Test Platform", "Plateforme de tests d’aléa"),
    "stage": ("阶段一", "Stage 1", "Phase 1"),
    "source_title": ("样本与切分", "Samples and segmentation", "Échantillons et découpage"),
    "add_files": ("导入文件", "Add files", "Ajouter des fichiers"),
    "remove_selected": ("移除选中", "Remove selected", "Retirer la sélection"),
    "input_format": ("输入格式", "Input format", "Format d’entrée"),
    "bits_per_sample": ("每段比特数", "Bits per sample", "Bits par échantillon"),
    "alpha": ("NIST / Coron α", "NIST / Coron α", "NIST / Coron α"),
    "workers": ("并行进程", "Worker processes", "Processus de calcul"),
    "keep_tail": ("保留不足一段的尾部", "Keep incomplete final sample",
                  "Conserver le dernier échantillon incomplet"),
    "preview": ("仅预检前 10 个样本", "Preview first 10 samples only",
                "Prétester seulement les 10 premiers échantillons"),
    "standards_title": ("检测标准与项目", "Standards and tests", "Normes et tests"),
    "selected": ("已选 {count} / {total} 项", "Selected {count} / {total} tests",
                 "{count} tests sélectionnés sur {total}"),
    "select_all": ("全选", "Select all", "Tout sélectionner"),
    "clear": ("清空", "Clear", "Tout désélectionner"),
    "start_tests": ("开始检测", "Start tests", "Lancer les tests"),
    "pause": ("暂停", "Pause", "Pause"),
    "continue": ("继续", "Continue", "Reprendre"),
    "stop": ("结束任务", "Stop", "Arrêter"),
    "results_title": ("检测结果", "Test results", "Résultats des tests"),
    "waiting": ("等待运行", "Waiting to start", "En attente"),
    "export_report": ("导出报告", "Export report", "Exporter le rapport"),
    "batch_tab": ("批量汇总", "Batch summary", "Synthèse par lot"),
    "detail_tab": ("逐样本明细", "Per-sample details", "Détails par échantillon"),
    "sample": ("样本", "Sample", "Échantillon"),
    "standard": ("标准", "Standard", "Norme"),
    "test": ("检测项", "Test", "Test"),
    "subtest": ("子项", "Subtest", "Sous-test"),
    "bits": ("比特数", "Bits", "Bits"),
    "pass_valid": ("通过 / 有效", "Passed / valid", "Réussis / évaluables"),
    "unevaluable": ("不可判定", "Inconclusive", "Non concluant"),
    "pass_rate": ("通过率", "Pass rate", "Taux de réussite"),
    "minimum": ("下限", "Minimum", "Minimum"),
    "uniformity": ("均匀性 P 值", "Uniformity p-value", "Valeur p d’uniformité"),
    "batch_decision": ("批量判定", "Batch decision", "Décision par lot"),
    "statistic": ("统计量", "Statistic", "Statistique"),
    "p_value": ("P 值", "P-value", "Valeur p"),
    "decision": ("判定", "Decision", "Décision"),
    "params_note": ("参数及说明", "Parameters and notes", "Paramètres et notes"),
    "status_ready": ("选择文件和检测项以开始。", "Select files and tests to begin.",
                     "Sélectionnez des fichiers et des tests pour commencer."),
    "status_preparing": ("正在准备样本", "Preparing samples", "Préparation des échantillons"),
    "reading_file": ("正在读取 {filename}", "Reading {filename}", "Lecture de {filename}"),
    "status_testing": ("检测中", "Running", "En cours"),
    "status_resume": ("继续检测", "Resuming tests", "Reprise des tests"),
    "status_paused": ("已暂停派发，正在运行的样本会执行完毕。",
                      "Dispatch paused; running samples will finish.",
                      "Répartition en pause ; les échantillons en cours vont se terminer."),
    "status_stopping": ("正在结束任务并保存已完成的结果。",
                        "Stopping and saving completed results.",
                        "Arrêt et enregistrement des résultats terminés."),
    "status_generating": ("正在生成报告", "Generating report", "Génération du rapport"),
    "status_saved": ("报告已保存", "Report saved", "Rapport enregistré"),
    "error_input_title": ("请检查输入", "Check input", "Vérifier la saisie"),
    "error_need_input": ("请至少导入一个文件并勾选一项检测。",
                         "Import at least one file and select at least one test.",
                         "Importez au moins un fichier et sélectionnez au moins un test."),
    "error_valid_params": ("请输入有效的检测参数。", "Enter valid test parameters.",
                           "Saisissez des paramètres de test valides."),
    "error_params": ("每段比特数应为 1–20,000,000，α 应在 0 与 1 之间，并行进程数应为 1–16。",
                     "Bits per sample must be 1–20,000,000, α must be between 0 and 1, and workers must be 1–16.",
                     "Le nombre de bits par échantillon doit être compris entre 1 et 20 000 000, α entre 0 et 1, "
                     "et le nombre de processus entre 1 et 16."),
    "error_test_title": ("检测失败", "Test failed", "Échec des tests"),
    "error_export_title": ("导出失败", "Export failed", "Échec de l’export"),
    "export_done": ("导出完成", "Export complete", "Export terminé"),
    "unknown_error": ("未知错误", "Unknown error", "Erreur inconnue"),
    "import_dialog_title": ("导入一个或多个样本文件", "Import one or more sample files",
                            "Importer un ou plusieurs fichiers d’échantillons"),
    "sample_files": ("样本文件", "Sample files", "Fichiers d’échantillons"),
    "all_files": ("所有文件", "All files", "Tous les fichiers"),
    "export_dialog_title": ("导出报告", "Export report", "Exporter le rapport"),
    "html_report": ("可打印报告（HTML）", "Printable report (HTML)", "Rapport imprimable (HTML)"),
    "word_report": ("Word 摘要 + CSV 明细", "Word summary + CSV details",
                    "Résumé Word + détails CSV"),
    "status_summary": ("{state} · 样本 {completed:,} / {total:,} · 缓存命中 {cached:,} 项",
                       "{state} · Samples {completed:,} / {total:,} · Cache hits {cached:,}",
                       "{state} · Échantillons {completed:,} / {total:,} · Résultats en cache {cached:,}"),
    "totals": ("子项通过 {passed:,} · 未通过 {failed:,} · 不可判定 {missing:,}{rate}",
               "Subtests passed {passed:,} · failed {failed:,} · inconclusive {missing:,}{rate}",
               "Sous-tests réussis {passed:,} · échoués {failed:,} · non concluants {missing:,}{rate}"),
    "rate_suffix": (" · 通过率 {rate}", " · Pass rate {rate}", " · Taux de réussite {rate}"),
    "batch_verdict": (" · 批量判定 {verdict}", " · Batch decision {verdict}",
                      " · Décision par lot {verdict}"),
    "running_test": ("样本 {sample} · {test}", "Sample {sample} · {test}",
                     "Échantillon {sample} · {test}"),
    "clock": ("{done:,} / {total:,} 项 · {minutes:02}:{seconds:02}",
              "{done:,} / {total:,} tests · {minutes:02}:{seconds:02}",
              "{done:,} / {total:,} tests · {minutes:02}:{seconds:02}"),
    "sample_meta": ("{filename} · 偏移 {offset:,} bit · {length:,} bit",
                    "{filename} · Offset {offset:,} bits · {length:,} bits",
                    "{filename} · Décalage {offset:,} bits · {length:,} bits"),
    "format_auto": ("自动识别", "Auto-detect", "Détection automatique"),
    "format_raw": ("原始二进制", "Packed binary", "Binaire compacté"),
    "format_bits": ("01 文本", "ASCII bits", "Bits ASCII"),
    "format_hex": ("十六进制文本", "Hexadecimal text", "Texte hexadécimal"),
    "tab_nist": ("NIST", "NIST", "NIST"),
    "tab_gm": ("国密", "GM/T", "GM/T"),
    "tab_bsi": ("德国 BSI", "German BSI", "BSI allemand"),
}

INPUT_ERROR_TEXT = {
    "bits": ("01 文本只能包含 0、1 和空白字符",
             "01 text may contain only 0, 1 and whitespace",
             "Le texte 01 ne peut contenir que 0, 1 et des espaces"),
    "hex": ("十六进制文本只能包含 0–9、A–F 和空白字符",
            "Hexadecimal text may contain only 0–9, A–F and whitespace",
            "Le texte hexadécimal ne peut contenir que 0–9, A–F et des espaces"),
    "empty": ("文件没有可检测的比特", "The file contains no testable bits",
              "Le fichier ne contient aucun bit testable"),
    "sample_limit": ("单次任务最多 100,000 个样本，请增大切分长度或分批运行",
                     "At most 100,000 samples are allowed per run; increase the segmentation length or split the run",
                     "Une exécution est limitée à 100 000 échantillons ; augmentez la longueur de découpage "
                     "ou répartissez le traitement"),
    "short_input": ("输入长度不足。可缩短切分长度或启用保留尾段。",
                    "Input is shorter than one sample. Reduce the sample length or keep the final incomplete sample.",
                    "L’entrée est plus courte qu’un échantillon. Réduisez la longueur ou conservez le dernier "
                    "échantillon incomplet."),
    "snapshot": ("样本快照不完整", "The sample snapshot is incomplete",
                 "L’instantané de l’échantillon est incomplet"),
}


def text(key, lang=0):
    return UI_TEXT[key][lang]


def localize_error(message, lang=0):
    value = str(message)
    for translations in INPUT_ERROR_TEXT.values():
        if value == translations[0]:
            return translations[lang]
    if "：" in value:
        filename, detail = value.split("：", 1)
        localized = localize_error(detail, lang)
        if localized != detail:
            separator = "：" if lang == 0 else ": "
            return filename + separator + localized
    return value
