"""Build the QGIS project for the R1 map figures from the output of gis_export.py.
Run with the QGIS Python:  "C:\\Program Files\\QGIS 3.34.10\\bin\\python-qgis-ltr.bat" gis_qgis_project.py <GIS_R1 folder>
Writes <folder>/maps_R1.qgz (relative paths) with
  * group "Fig. 7 - Jostedalsbreen 2026-08-25" (and "Fig. A1 - 2025-08-25"): snowline, outlines (labels >= 4 km2), shadow, snow polygons,
    SWIR1-NIR-green and NIR-red-green composites, full-precision reflectance (SWIR1-NIR-green stretch), snow mask, DEM
  * group "Fig. 8 - Nigardsbreen 2015-2026": outline, snow polygons, one subgroup per year (snowline + composite)
  * print layout "Fig. 7" (map, legend, scale bar, north arrow, grid) at 180 x 200 mm."""
import os, sys
from qgis.core import (QgsApplication, QgsProject, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem,
                       QgsLineSymbol, QgsFillSymbol, QgsSingleSymbolRenderer, QgsPalLayerSettings, QgsTextFormat,
                       QgsTextBufferSettings, QgsVectorLayerSimpleLabeling, QgsMultiBandColorRenderer,
                       QgsContrastEnhancement, QgsRasterBandStats, QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLegend,
                       QgsLayoutItemScaleBar, QgsLayoutItemPicture, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes,
                       QgsLinePatternFillSymbolLayer, QgsSimpleFillSymbolLayer, QgsRectangle, QgsLayoutItemLabel,
                       QgsLayoutItemMapGrid, QgsReadWriteContext)
from qgis.PyQt.QtGui import QColor, QFont

D = os.path.abspath(sys.argv[1])
G = os.path.join(D, "maps_R1.gpkg")
app = QgsApplication([], False); app.initQgis()
P = QgsProject.instance(); P.clear()
P.setCrs(QgsCoordinateReferenceSystem("EPSG:32632"))
P.writeEntry("Paths", "/Absolute", False)
root = P.layerTreeRoot()


def vec(layer, name, group, visible=True, subset=None):
    lyr = QgsVectorLayer(f"{G}|layername={layer}", name, "ogr")
    assert lyr.isValid(), layer
    if subset:
        lyr.setSubsetString(subset)
    P.addMapLayer(lyr, False); node = group.addLayer(lyr); node.setItemVisibilityChecked(visible)
    return lyr


def ras(uri, name, group, visible=True):
    lyr = QgsRasterLayer(uri, name, "gdal")
    assert lyr.isValid(), uri
    P.addMapLayer(lyr, False); node = group.addLayer(lyr); node.setItemVisibilityChecked(visible)
    return lyr


def line(lyr, color, width):
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple(
        {"color": color, "width": str(width), "width_unit": "MM", "capstyle": "round", "joinstyle": "round"})))


def outline(lyr, color, width):
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple(
        {"color": "0,0,0,0", "outline_color": color, "outline_width": str(width), "outline_width_unit": "MM"})))


def fill(lyr, rgba):
    lyr.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": rgba, "outline_style": "no"})))


def hatch(lyr):
    s = QgsFillSymbol(); s.deleteSymbolLayer(0)
    s.appendSymbolLayer(QgsSimpleFillSymbolLayer(QColor(107, 84, 158, 150), strokeStyle=0))
    lp = QgsLinePatternFillSymbolLayer(); lp.setLineAngle(45); lp.setDistance(0.8)
    lp.setSubSymbol(QgsLineSymbol.createSimple({"color": "75,59,111,255", "width": "0.15"}))
    s.appendSymbolLayer(lp); lyr.setRenderer(QgsSingleSymbolRenderer(s))


def labels(lyr):
    st = QgsPalLayerSettings(); st.fieldName = "name"; st.enabled = True
    st.placement = QgsPalLayerSettings.OverPoint if hasattr(QgsPalLayerSettings, "OverPoint") else st.placement
    tf = QgsTextFormat(); tf.setFont(QFont("Arial")); tf.setSize(6.5); tf.setColor(QColor("#1f1f1e"))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(0.8); b.setColor(QColor(255, 255, 255, 200)); tf.setBuffer(b)
    st.setFormat(tf)
    lyr.setLabeling(QgsVectorLayerSimpleLabeling(st)); lyr.setLabelsEnabled(True)


def rgb_stretch(lyr, bands, pct=(1, 99)):
    prov = lyr.dataProvider(); r = QgsMultiBandColorRenderer(prov, *bands)
    for setter, b in zip((r.setRedContrastEnhancement, r.setGreenContrastEnhancement, r.setBlueContrastEnhancement), bands):
        ce = QgsContrastEnhancement(prov.dataType(b)); ce.setContrastEnhancementAlgorithm(QgsContrastEnhancement.StretchToMinimumMaximum)
        lo, hi = prov.cumulativeCut(b, pct[0] / 100, pct[1] / 100)
        ce.setMinimumValue(lo); ce.setMaximumValue(hi); setter(ce)
    lyr.setRenderer(r)


# ---------------------------------------------------------------- Fig. 7
g7 = root.addGroup("Fig. 7 - Jostedalsbreen 2026-08-25")
sl7 = vec("fig7_snowline", "Predicted snowline (U-Net)", g7); line(sl7, "255,204,0,255", 0.25)
gl7 = vec("fig7_glaciers", "Glacier outline and ice divide (RGI 7.0)", g7); outline(gl7, "219,20,20,255", 0.25)
gl7l = vec("fig7_glaciers", "Glacier names (>= 4 km2)", g7, subset='"area_km2" >= 4 AND "name" IS NOT NULL')
fill(gl7l, "0,0,0,0"); gl7l.renderer().symbol().symbolLayer(0).setStrokeStyle(0); labels(gl7l)
sh7 = vec("fig7_shadow", "Terrain shadow (not interpreted)", g7); hatch(sh7)
sn7 = vec("fig7_snow", "Predicted snow area", g7, visible=False); fill(sn7, "0,190,255,90")
ras(f"GPKG:{G}:fig7_swir_nir_green", "Sentinel-2 SWIR1-NIR-green (glaciers)", g7)
nrg = ras(f"GPKG:{G}:fig7_nir_red_green", "Sentinel-2 NIR-red-green (whole window)", g7, visible=False)
bg = ras(f"GPKG:{G}:fig7_nir_red_green", "Surroundings (grey, as in the figure)", g7)
from qgis.core import QgsHueSaturationFilter
bg.hueSaturationFilter().setGrayscaleMode(QgsHueSaturationFilter.GrayscaleLightness); bg.setOpacity(0.35)
rf = ras(os.path.join(D, "rasters", "fig7_toa_reflectance_20260825.tif"), "TOA reflectance 6 bands (full precision)", g7, visible=False)
rgb_stretch(rf, (5, 4, 2))
ras(os.path.join(D, "rasters", "fig7_snow_mask.tif"), "Snow mask (1 snow, 0 non-snow)", g7, visible=False)
ras(os.path.join(D, "rasters", "fig7_shadow.tif"), "Shadow mask", g7, visible=False)
ras(os.path.join(D, "rasters", "fig7_dem_arcticdem.tif"), "ArcticDEM (m)", g7, visible=False)
ext7 = vec("fig7_extent", "Map window", g7, visible=False); outline(ext7, "0,0,0,255", 0.3)

# ---------------------------------------------------------------- Fig. A1: the same window on 2025-08-25
gA = root.addGroup("Fig. A1 - Jostedalsbreen 2025-08-25"); gA.setItemVisibilityChecked(False)
slA = vec("figA1_snowline", "Predicted snowline (U-Net)", gA); line(slA, "255,204,0,255", 0.25)
glA = vec("figA1_glaciers", "Glacier outline and ice divide (RGI 7.0)", gA); outline(glA, "219,20,20,255", 0.25)
shA = vec("figA1_shadow", "Terrain shadow (not interpreted)", gA); hatch(shA)
snA = vec("figA1_snow", "Predicted snow area", gA, visible=False); fill(snA, "0,190,255,90")
ras(f"GPKG:{G}:figA1_swir_nir_green", "Sentinel-2 SWIR1-NIR-green (glaciers)", gA)
ras(os.path.join(D, "rasters", "figA1_toa_reflectance_20250825.tif"), "TOA reflectance 6 bands (full precision)", gA, visible=False)

# ---------------------------------------------------------------- Fig. 3 / Table I: reference glaciers
from qgis.core import QgsCategorizedSymbolRenderer, QgsRendererCategory
g3 = root.addGroup("Fig. 3 / Tables I and III - reference glaciers"); g3.setItemVisibilityChecked(False)
gl3 = vec("fig3_glaciers", "Reference glaciers by spatial-split subset", g3)
cats = []
for val, lab, col in (("train", "Training", "42,120,214"), ("val", "Validation", "235,104,52"), ("test", "Test", "27,175,122")):
    sym = QgsFillSymbol.createSimple({"color": col + ",200", "outline_color": "20,20,25,255", "outline_width": "0.25"})
    cats.append(QgsRendererCategory(val, sym, lab))
gl3.setRenderer(QgsCategorizedSymbolRenderer("spatial_subset", cats))
st3 = QgsPalLayerSettings(); st3.isExpression = True; st3.fieldName = "concat(\"no\", ' ', \"name\")"; st3.enabled = True
tf3 = QgsTextFormat(); tf3.setFont(QFont("Arial")); tf3.setSize(7); tf3.setColor(QColor("#1f1f1e"))
b3 = QgsTextBufferSettings(); b3.setEnabled(True); b3.setSize(0.8); b3.setColor(QColor(255, 255, 255, 220)); tf3.setBuffer(b3)
st3.setFormat(tf3); gl3.setLabeling(QgsVectorLayerSimpleLabeling(st3)); gl3.setLabelsEnabled(True)

# ---------------------------------------------------------------- Fig. 8
g8 = root.addGroup("Fig. 8 - Nigardsbreen 2015-2026"); g8.setItemVisibilityChecked(False)
o8 = vec("fig8_outline", "Nigardsbreen outline (RGI 7.0)", g8); outline(o8, "219,20,20,255", 0.3)
s8 = vec("fig8_snow", "Predicted snow area (all years; filter by year)", g8, visible=False); fill(s8, "0,190,255,90")
Y8 = {}
for y in range(2015, 2027):
    gy = g8.addGroup(str(y)); gy.setItemVisibilityChecked(y == 2015); gy.setExpanded(False)
    l = vec("fig8_snowline", f"Snowline {y} (patches < 1 ha removed, as in Fig. 8)", gy, subset=f'"year" = {y}'); line(l, "255,204,0,255", 0.3)
    k = vec("fig8_sla_contour", f"SLA contour {y}", gy, subset=f'"year" = {y}'); line(k, "219,41,219,255", 0.35)
    lf = vec("fig8_snowline_full", f"Snowline {y} (full prediction)", gy, visible=False, subset=f'"year" = {y}'); line(lf, "255,140,0,255", 0.2)
    r = ras(f"GPKG:{G}:fig8_swir_nir_green_{y}", f"Sentinel-2 SWIR1-NIR-green {y}", gy)
    ras(f"GPKG:{G}:fig8_nir_red_green_{y}", f"Sentinel-2 NIR-red-green {y}", gy, visible=False)
    Y8[y] = (l, r, k)
ras(os.path.join(D, "rasters", "fig8_snow_masks_2015_2026.tif"), "Snow masks, one band per year", g8, visible=False)
ras(os.path.join(D, "rasters", "fig8_dem_arcticdem.tif"), "ArcticDEM (m)", g8, visible=False)

# ---------------------------------------------------------------- print layout for Fig. 7
lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName("Fig. 7")
pg = lay.pageCollection().page(0); pg.setPageSize(QgsLayoutSize(180, 205, QgsUnitTypes.LayoutMillimeters))
mp = QgsLayoutItemMap(lay); mp.attemptMove(QgsLayoutPoint(13, 6, QgsUnitTypes.LayoutMillimeters))
mp.attemptResize(QgsLayoutSize(160, 179.9, QgsUnitTypes.LayoutMillimeters))
mp.setLayers([sl7, gl7, gl7l, sh7, P.mapLayersByName("Sentinel-2 SWIR1-NIR-green (glaciers)")[0],
              bg])
mp.setKeepLayerSet(True)
WIN = QgsRectangle(376000, 6820000, 409800, 6858000)          # Fig. 7 window (fig7_region.BOX), UTM 32N
mp.setExtent(WIN)
mp.setFrameEnabled(True)
grid = QgsLayoutItemMapGrid("UTM km", mp); grid.setIntervalX(5000); grid.setIntervalY(5000)
grid.setStyle(QgsLayoutItemMapGrid.FrameAnnotationsOnly); grid.setAnnotationEnabled(True)
grid.setAnnotationFormat(QgsLayoutItemMapGrid.CustomFormat)
grid.setAnnotationExpression('to_string(round(@grid_number / 1000))'); grid.setAnnotationFontColor(QColor("#1f1f1e"))
from qgis.core import QgsTextFormat as _TF
_tf = _TF(); _tf.setFont(QFont('Arial')); _tf.setSize(7); grid.setAnnotationTextFormat(_tf)
for _b in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right):
    grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, _b)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Top); grid.setAnnotationDisplay(QgsLayoutItemMapGrid.HideAll, QgsLayoutItemMapGrid.Right)
mp.grids().addGrid(grid)
lay.addLayoutItem(mp)
lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(mp); lg.setAutoUpdateModel(False)
model = lg.model().rootGroup(); model.clear()
for l in (sl7, gl7, sh7):
    model.addLayer(l)
lg.setTitle(""); lg.attemptMove(QgsLayoutPoint(12, 7, QgsUnitTypes.LayoutMillimeters)); lg.setBackgroundEnabled(True)
lay.addLayoutItem(lg)
sb = QgsLayoutItemScaleBar(lay); sb.setStyle("Single Box"); sb.setLinkedMap(mp); sb.setUnits(QgsUnitTypes.DistanceKilometers)
sb.setUnitLabel("km"); sb.setNumberOfSegments(1); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(5)
sb.setHeight(1.5); sb.attemptMove(QgsLayoutPoint(132, 166, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(sb)
na = QgsLayoutItemPicture(lay)
na.setPicturePath(os.path.join(QgsApplication.svgPaths()[0], "arrows", "NorthArrow_02.svg"))
na.attemptMove(QgsLayoutPoint(162, 150, QgsUnitTypes.LayoutMillimeters)); na.attemptResize(QgsLayoutSize(8, 12, QgsUnitTypes.LayoutMillimeters))
lay.addLayoutItem(na)
tx = QgsLayoutItemLabel(lay); tx.setText("Sentinel-2, 25 Aug 2026 (SWIR1, NIR, green)"); tx.setFont(QFont("Arial", 7))
tx.adjustSizeToText(); tx.setBackgroundEnabled(True); tx.attemptMove(QgsLayoutPoint(118, 180, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(tx)
cap = QgsLayoutItemLabel(lay); cap.setText("Easting / Northing: km, UTM zone 32N (EPSG:32632)"); cap.setFont(QFont("Arial", 7))
cap.adjustSizeToText(); cap.attemptMove(QgsLayoutPoint(13, 194, QgsUnitTypes.LayoutMillimeters)); lay.addLayoutItem(cap)
P.layoutManager().addLayout(lay)

# ---------------------------------------------------------------- print layout for Fig. 8 (12 panels)
import csv
SLA = {int(r["year"]): r for r in csv.DictReader(open(os.path.join(D, "tables", "ts_sla.csv")))}
l8 = QgsPrintLayout(P); l8.initializeDefaults(); l8.setName("Fig. 8")
MM = QgsUnitTypes.LayoutMillimeters
import json as _json
W8 = _json.load(open(os.path.join(D, "tables", "fig8_window.json")))
ext8 = QgsRectangle(W8["xmin"], W8["ymin"], W8["xmax"], W8["ymax"])          # zoom window around all snowlines
pw, gap, top, left = 43.75, 0.9, 1.5, 1.5
ph = pw * ext8.height() / ext8.width()
l8.pageCollection().page(0).setPageSize(QgsLayoutSize(180, top + 3 * ph + 2 * gap + 9, MM))
for i, y in enumerate(range(2015, 2027)):
    col, row = i % 4, i // 4
    x, yy = left + col * (pw + gap), top + row * (ph + gap)
    m8 = QgsLayoutItemMap(l8); m8.attemptMove(QgsLayoutPoint(x, yy, MM)); m8.attemptResize(QgsLayoutSize(pw, ph, MM))
    m8.setLayers([Y8[y][0], Y8[y][2], o8, Y8[y][1]]); m8.setKeepLayerSet(True); m8.setExtent(ext8)
    m8.setFrameEnabled(True)
    l8.addLayoutItem(m8)
    ty = QgsLayoutItemLabel(l8); ty.setText(str(y)); ty.setFont(QFont("Arial", 9, QFont.Bold)); ty.adjustSizeToText()
    ty.setBackgroundEnabled(True); ty.setBackgroundColor(QColor(255, 255, 255, 200)); ty.attemptMove(QgsLayoutPoint(x + 1, yy + 1, MM))
    l8.addLayoutItem(ty)
    td = QgsLayoutItemLabel(l8); td.setText(SLA[y]['date'][5:] + chr(10) + f"SLA {float(SLA[y]['sla_m']):.0f} m"); td.setFont(QFont("Arial", 6))
    td.adjustSizeToText(); td.attemptResize(QgsLayoutSize(15, 6.2, MM)); td.setHAlign(2); td.setBackgroundEnabled(True); td.setBackgroundColor(QColor(255, 255, 255, 200))
    td.attemptMove(QgsLayoutPoint(x + pw - td.sizeWithUnits().width() - 1, yy + 1, MM)); l8.addLayoutItem(td)
    if i == 11:
        sb8 = QgsLayoutItemScaleBar(l8); sb8.setStyle("Single Box"); sb8.setLinkedMap(m8)
        sb8.setUnits(QgsUnitTypes.DistanceKilometers); sb8.setUnitLabel("km"); sb8.setNumberOfSegments(1)
        sb8.setNumberOfSegmentsLeft(0); sb8.setUnitsPerSegment(1); sb8.setHeight(1.0)
        _f = sb8.textFormat(); _f.setSize(6); sb8.setTextFormat(_f)
        sb8.attemptMove(QgsLayoutPoint(x + pw - 14, yy + ph - 6.5, MM)); l8.addLayoutItem(sb8)
lg8 = QgsLayoutItemLegend(l8); lg8.setAutoUpdateModel(False); rg = lg8.model().rootGroup(); rg.clear()
rg.addLayer(Y8[2015][0]).setName("Predicted snowline (U-Net)"); rg.addLayer(Y8[2015][2]).setName("Snowline altitude (SLA contour)")
rg.addLayer(o8).setName("Glacier outline (RGI 7.0)")
from qgis.core import QgsLegendStyle
_tf8 = lg8.style(QgsLegendStyle.SymbolLabel).textFormat(); _tf8.setFont(QFont('Arial')); _tf8.setSize(7)
lg8.rstyle(QgsLegendStyle.SymbolLabel).setTextFormat(_tf8)
lg8.setSymbolWidth(6); lg8.setSymbolHeight(3); lg8.setColumnCount(3); lg8.setTitle("")
lg8.attemptMove(QgsLayoutPoint(25, top + 3 * ph + 2 * gap + 0.5, MM)); l8.addLayoutItem(lg8)
P.layoutManager().addLayout(l8)

c = WIN
P.viewSettings().setDefaultViewExtent(__import__("qgis.core", fromlist=["QgsReferencedRectangle"]).QgsReferencedRectangle(c, P.crs()))
out = os.path.join(D, "maps_R1.qgz")
assert P.write(out), "write failed"
print("written", out, "layers", len(P.mapLayers()))
# re-open check
P.clear(); assert P.read(out)
bad = [l.name() for l in P.mapLayers().values() if not l.isValid()]
print("reopened, layers", len(P.mapLayers()), "invalid", bad, "layouts", [x.name() for x in P.layoutManager().layouts()])
app.exitQgis()
