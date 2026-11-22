"""Write the re-run values into the manuscript's IoU / Precision / Recall / F1 tables (data rows only).
U-Net = UNet_orig (original code configuration) except All-Year spatial/temporal = UNet_snownn (snow_nn.ipynb,
the configuration behind the original All-Year results).
python rerun/make_tex_tables.py <RERUN_REPORT.csv> <manuscript.tex>
"""
import csv, sys

csv_path, tex_path = sys.argv[1], sys.argv[2]
R = {(r["method"], r["group"], r["scenario"]): r for r in csv.DictReader(open(csv_path))}
SC = [("End-of-Summer", "spatial"), ("End-of-Summer", "temporal"), ("End-of-Summer", "mixed"),
      ("All-Year", "spatial"), ("All-Year", "temporal"), ("All-Year", "mixed")]
UNET = {("All-Year", "spatial"): "UNet_snownn", ("All-Year", "temporal"): "UNet_snownn"}
LONG = [("NIR threshold (optimised)  ", "NIR"), ("SNOMAP (optimised)         ", "SNOMAP"),
        ("K-means                    ", "KMeans"), ("Support Vector Machine     ", "SVM"),
        ("Random Forest              ", "RandomForest"), ("Gradient Boosting          ", "GradientBoosting"),
        ("U-Net                      ", "U")]
SHORT = [("NIR threshold          ", "NIR"), ("SNOMAP                 ", "SNOMAP"), ("K-means                ", "KMeans"),
         ("Support Vector Machine ", "SVM"), ("Random Forest          ", "RandomForest"),
         ("Gradient Boosting      ", "GradientBoosting"), ("U-Net                  ", "U")]


def method(m, g, s):
    return UNET.get((g, s), "UNet_orig") if m == "U" else m


raw = open(tex_path, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
tex = raw.replace("\r\n", "\n")
for key, label in [("iou", "tab:iou"), ("precision", "tab:prec"), ("recall", "tab:rec"), ("f1", "tab:f1")]:
    names = LONG if key == "iou" else SHORT
    val = lambda m, g, s: float(R[(method(m, g, s), g, s)][key + "_rerun"])
    best = [{n[1] for n in names if round(val(n[1], g, s), 4) == round(max(val(k[1], g, s) for k in names), 4)} for g, s in SC]
    lines = []
    for disp, m in names:
        cells = [f"{val(m, g, s):.4f}" for g, s in SC]
        cells = ["\\textbf{" + c + "}" if m in best[j] else c for j, c in enumerate(cells)]
        lines.append(disp + "& " + " & ".join(cells) + " \\\\")
    if key == "iou":
        sds = [float(R[(method("U", g, s), g, s)]["iou_sd"]) for g, s in SC]
        lines.append(" " * 27 + "& " + " & ".join("{\\footnotesize $\\pm$%.4f}" % x for x in sds) + " \\\\")
    i = tex.index("\\label{" + label + "}")
    a = tex.index("\\midrule\n", i) + len("\\midrule\n")
    b = tex.index("\\bottomrule", a)
    tex = tex[:a] + "\n".join(lines) + "\n" + tex[b:]
    print("===", label)
    print("\n".join(lines))
open(tex_path, "w", encoding="utf-8", newline="").write(tex.replace("\n", nl))
