// L-Edit 16.3 macro. Builds layout\rotary_mirror_MUMPs.tdb from the GDSII file: names and colours the MUMPs layers,
// adds the design rules of the MUMPs handbook Rev. 7.0 (Tables 2.3 to 2.6) and runs the L-Edit rule check.
// Run:  ledit64.exe -s -n -d "<project folder>" -U "<project folder>\scripts\make_tdb.cpp"
// Then close L-Edit, because the .tdb file is complete only after that. Results: layout\ledit_check.txt, layout\ledit_view.png
#include <cstdlib>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <ldata.h>
extern "C" { void MakeTdb(void); int UPI_Entry_Point(void); }

static const char *GDS = "layout\\rotary_mirror_MUMPs.gds", *TDB = "layout\\rotary_mirror_MUMPs.tdb", *TOP = "TOP_ROTARY_MIRROR";
static const long UM = 1000;                                           // internal units per micrometre

// name, GDS number, colour, film (1, painted solid) or opening (0, hatched on top of the films), drawing order, smallest width and space [um] (Table 2.3)
struct Lay { const char *name; short gds; short r, g, b; int film, pass; double w, s; };
static const Lay LAY[] = {
  {"POLY0",   13, 229, 138,  46, 1, 1, 2, 2}, {"DIMPLE",  50, 120,   0, 120, 0, 5, 2, 3}, {"ANCHOR1", 43, 216,  27,  96, 0, 6, 3, 2},
  {"POLY1",   45,  69, 168, 154, 1, 2, 2, 2}, {"VIA",     47, 200,   0,   0, 0, 7, 2, 2}, {"ANCHOR2", 52,   0, 230, 118, 0, 8, 3, 2},
  {"POLY2",   49,  59,  95, 166, 1, 3, 2, 2}, {"METAL",   51, 242, 196,  20, 1, 4, 3, 3}, {"HOLE1",    0,  20,  20,  20, 0, 9, 3, 3},
  {"HOLE2",    1, 200, 200, 200, 0, 9, 3, 3}, {"LABELS", 100,   0,   0,   0, 0, 10, 0, 0}};
static const int N = sizeof(LAY)/sizeof(LAY[0]);
// outer layer around inner layer by at least d [um], with the rule letter (Tables 2.4 to 2.6); most ANCHOR1 openings stand on nitride, outside POLY0
struct Enc { const char *letter, *outer, *inner; double d; int outsideOk; };
static const Enc ENC[] = {{"B", "POLY0", "ANCHOR1", 4, 1}, {"E", "POLY0", "ANCHOR2", 5, 0}, {"G", "POLY1", "ANCHOR1", 4, 0},
                          {"N", "POLY1", "DIMPLE", 4, 0}, {"J", "POLY2", "ANCHOR2", 5, 0}, {"M", "POLY2", "METAL", 3, 0}};

static FILE *lg = 0;
static void say(const char *f, ...) { if (!lg) return; va_list a; va_start(a, f); vfprintf(lg, f, a); va_end(a); fputc('\n', lg); fflush(lg); }
static char names[64][80]; static int nr = 0;                          // rule names must stay in memory

static LDrcRule rule(LFile f, LDrcRule prev, LDrcRuleType t, const char *l1, const char *l2, double um, int outsideOk, const char *fmt, ...) {
  va_list a; va_start(a, fmt); vsprintf(names[nr], fmt, a); va_end(a);
  LDesignRuleParam p; memset(&p, 0, sizeof p); p.enable = 1; p.name = names[nr]; p.rule_type = t; p.ignore_acute_angles = 1; p.ignore_enclosures = outsideOk;
  p.layer1 = (char*)l1; p.layer2 = (char*)l2; p.distance = (long)(um*UM+.5); p.use_internal_units = 1;
  LDrcRule r = LDrcRule_Add(f, prev, &p); say("  %2d  %s%s", nr+1, names[nr], r ? "" : "   NOT ADDED"); nr++; return r ? r : prev;
}
static unsigned int check(LFile f, LCell top, int acute, int anyAngle, int offGrid) {
  LDrcFlags g; g.bFlagAcuteAngles = acute ? LTRUE : LFALSE; g.bFlagAllAngleEdges = anyAngle ? LTRUE : LFALSE; g.bFlagOffGridObjects = offGrid ? LTRUE : LFALSE;
  LFile_SetDrcFlags(f, &g); unsigned int n = 0; LCell_RunDRC(top, NULL, &n); return n;
}

void MakeTdb(void) {
  lg = fopen("layout\\ledit_check.txt", "w"); LUpi_SetQuietMode(1);
  char nm[256]; LApp_GetFullVersion(nm, 255); say("%s", nm);
  LFile f = LFile_New(NULL, "rotary_mirror_MUMPs"); if (!f) { say("FAILED: no new file"); return; }

  LTechnologyEx840 t; memset(&t, 0, sizeof t); strcpy(t.szName, "MUMPs"); t.eUnitType = MICRONS; strcpy(t.szUnitName, "Microns");
  t.nNum = 1; t.nDenom = UM; t.nOtherNum = 1; t.nOtherDenom = 1; LFile_SetTechnologyEx840(f, &t);

  // remove the default layers, keep the special ones
  LLayer keep[6], last = 0, next = 0; int sp[] = {GridLayer, OriginLayer, CellOutlineLayer, ErrorLayer, IconLayer, DragBoxLayer};
  for (int i = 0; i < 6; i++) keep[i] = LLayer_GetSpecial(f, (LSpecialLayer)sp[i]);
  for (LLayer l = LLayer_GetList(f); l; l = next) {
    next = LLayer_GetNext(l); bool k = false; for (int i = 0; i < 6; i++) k = k || keep[i] == l;
    if (k) last = l; else LLayer_Delete(f, l);
  }

  // mask layers with GDS number and colour
  LColor c; int nc = LFile_GetColorPaletteNumColors(f); LFile_GetColorPalette(f, &c, 1);
  if (nc < 32) { LFile_SetColorPaletteNumColors(f, 32); nc = 32; }
  int c0 = nc-N;
  for (int i = 0; i < N; i++) {
    const Lay &L = LAY[i]; LLayer_New(f, last, L.name); LLayer l = LLayer_Find(f, L.name); if (!l) { say("FAILED: layer %s", L.name); continue; } last = l;
    LLayerParamEx1512 p; memset(&p, 0, sizeof p); LLayer_GetParametersEx1512(l, &p); p.GDSNumber = L.gds; p.GDSDataType = -1; LLayer_SetParametersEx1512(l, &p);
    c.LRed = L.r; c.LGreen = L.g; c.LBlue = L.b; LFile_SetColorPalette(f, &c, c0+i);
    LRenderingAttribute a; memset(&a, 0, sizeof a); LLayer_GetRenderingAttribute(l, raiObject, &a);
    a.mMode = rmPaint; a.mPass = L.pass; memset(a.mFillPattern, L.film ? 0xFF : 0, 8); memset(a.mOutlinePattern, 0xFF, 8);
    if (!L.film) for (int k = 0; k < 8; k++) a.mFillPattern[k] = (unsigned char)(1 << (k%8));
    a.mFillColorIndex = c0+i; a.mOutlineColorIndex = c0+i; a.mOutlineStyle = osSolid; a.mOutlineWidthUnits = utPixels; a.mOutlineWidth = 1;
    LLayer_SetRenderingAttribute(l, raiObject, &a);
    LLayer_GetRenderingAttribute(l, raiPortText, &a); a.mMode = rmPaint; a.mPass = 10; a.mFillColorIndex = c0+i; LLayer_SetRenderingAttribute(l, raiPortText, &a);
  }
  LLayer_SetSpecial(f, FirstMaskLayer, LLayer_Find(f, "POLY0"));
  LGrid_v16_30 g; LFile_GetGrid_v16_30(f, &g); g.displayed_grid_size = 10*UM; g.displayed_majorgrid_size = 100*UM; g.mouse_snap_grid_size_x = g.mouse_snap_grid_size_y = UM/4;
  g.locator_scaling = UM; g.manufacturing_grid_size = UM/4; LFile_SetGrid_v16_30(f, &g);

  // drawing
  LStatus s = LFile_ImportGDSII(f, GDS, LFALSE, cOverwriteAllCells, LTRUE, 0.001, NULL);
  LCell top = LCell_Find(f, TOP); if (s != LStatusOK || !top) { say("FAILED: import %d", (int)s); return; }
  LFile_SetFabricationCell(f, top); int nt = 0;
  for (LLabel q = LLabel_GetList(top); q; q = LLabel_GetNext(q)) { LLabel_SetTextSize(top, q, 11*UM); nt++; }          // pad names, 11 um high
  say("\n1. IMPORTED CELLS (sizes in um), %d pad names", nt);
  int total = 0;
  for (LCell k = LCell_GetList(f); k; k = LCell_GetNext(k)) {
    LCell_GetName(k, nm, 255); LCell_CalcMBB(k); LRect b = LCell_GetMbb(k); int no = 0, ni = 0;
    for (LLayer l = LLayer_GetList(f); l; l = LLayer_GetNext(l)) for (LObject o = LObject_GetList(k, l); o; o = LObject_GetNext(o)) no++;
    for (LInstance o = LInstance_GetList(k); o; o = LInstance_GetNext(o)) ni++;
    total += no; say("  %-18s %4d shapes %2d cells inside   %.2f x %.2f", nm, no, ni, (b.x1-b.x0)/(double)UM, (b.y1-b.y0)/(double)UM);
  }
  say("  all shapes: %d\n\n2. SHAPES IN EACH LAYER", total);
  for (int i = 0; i < N; i++) {
    LLayer l = LLayer_Find(f, LAY[i].name); int no = 0; for (LCell k = LCell_GetList(f); k; k = LCell_GetNext(k)) for (LObject o = LObject_GetList(k, l); o; o = LObject_GetNext(o)) no++;
    say("  %-8s GDS %3d  %4d", LAY[i].name, LAY[i].gds, no);
  }

  // design rules
  say("\n3. DESIGN RULES IN THE FILE (MUMPs handbook Rev. 7.0, Tables 2.3 to 2.6)");
  for (LDrcRule q = LDrcRule_GetList(f); q; ) { LDrcRule n2 = LDrcRule_GetNext(q); LDrcRule_Delete(f, q); q = n2; }
  LDrcRule_SetRuleSet(f, "MUMPs handbook Rev. 7.0"); LDrcRule r = 0;
  for (int i = 0; i < N; i++) if (LAY[i].w > 0) {
    r = rule(f, r, LMIN_WIDTH, LAY[i].name, NULL, LAY[i].w, 0, "%s width %g um", LAY[i].name, LAY[i].w);
    r = rule(f, r, LSPACING, LAY[i].name, LAY[i].name, LAY[i].s, 0, "%s space %g um", LAY[i].name, LAY[i].s);
  }
  for (int i = 0; i < (int)(sizeof(ENC)/sizeof(ENC[0])); i++) {
    const Enc &e = ENC[i]; r = rule(f, r, LSURROUND, e.inner, e.outer, e.d, e.outsideOk, "%s: %s around %s %g um", e.letter, e.outer, e.inner, e.d);
  }
  r = rule(f, r, LSPACING, "POLY1", "ANCHOR2", 3, 0, "K: POLY1 to ANCHOR2 %g um", 3.);

  // rule check: rules alone, then each drawing flag alone, then the state that stays in the file
  LCell_MakeVisible(top); LCell_HomeView(top); say("\n4. RULE CHECK OF THE WHOLE CHIP");
  unsigned int n0 = check(f, top, 0, 0, 0); say("  errors, %d rules: %u", nr, n0);
  unsigned int n1 = check(f, top, 1, 0, 0), n2 = check(f, top, 0, 1, 0), n3 = check(f, top, 0, 0, 1);
  say("  corners below 90 degrees: %u\n  edges at any angle (allowed, handbook p. 13; at most 1000 are counted): %u\n  points off the 0.25 um grid: %u", n1-n0, n2-n0, n3-n0);
  unsigned int n4 = check(f, top, 0, 0, 1); say("  errors with the grid check on, as saved in the file: %u", n4);

  LRect all = LCell_GetMbb(top); int px = 3000; long w = all.x1-all.x0, h = all.y1-all.y0; all.x0 -= w/40; all.x1 += w/40; all.y0 -= h/40; all.y1 += h/40;
  LStatus sp1 = LCell_SaveImageToFile(top, &all, "layout\\ledit_view.png", px, (int)(px*(double)(all.y1-all.y0)/(all.x1-all.x0)), 300);
  s = LFile_SaveAs(f, TDB, LTdbFile); say("\npicture %s, file %s\nDONE", sp1 == LStatusOK ? "saved" : "NOT SAVED", s == LStatusOK ? "saved" : "NOT SAVED"); fclose(lg); lg = 0;
}
int UPI_Entry_Point(void) { LMacro_BindToMenuAndHotKey_v9_30("Tools", NULL, "Make rotary mirror TDB", "MakeTdb", NULL); return 1; }
