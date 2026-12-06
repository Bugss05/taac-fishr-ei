// TAAC final deck v2: story-driven, progressive builds. Build: node deck2.js
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/root/.claude/skills/synced/33407153-2008-480d-a954-540ba26d47fd_c3971419-217e-4ec6-8760-554e063f8a53/pptx/scripts/apply_theme.js");
const F = "/home/claude/deck/fig/", CP2 = "/home/claude/deck/cp2/";
const GAP = "/home/claude/diag/results/figures/cmnist_acc_vs_shape_gap.png";
const THEME = { name: "Graphite Ledger", headFontFace: "Arial", bodyFontFace: "Arial",
  colors: { dk1: "3F3F3F", lt1: "FFFFFF", dk2: "222222", lt2: "F7F7F7", accent1: "BE5634", accent2: "6B6B6B", accent3: "A9A9A9",
    accent4: "222222", accent5: "E3E3E3", accent6: "688C62", hlink: "BE5634", folHlink: "6B6B6B" } };
const INK = "3F3F3F", DARK = "222222", MID = "6B6B6B", LIGHT = "A9A9A9", GRID = "E3E3E3", RUST = "BE5634", RUSTBG = "FBF1EC", PALE = "F4F4F4";
const MONO = "Courier New";
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; pres.theme = { headFontFace: "Arial", bodyFontFace: "Arial" };
pres.title = "Fishr without environment labels"; pres.author = "Afonso Coelho, Miguel Carvalho, Diogo Amaral";
const X0 = 1.18, XR = 12.25, W = XR - X0;
pres.defineSlideMaster({ title: "LEDGER", background: { color: "FFFFFF" }, objects: [
  { rect: { x: 0.70, y: 0, w: 0.05, h: 7.5, fill: { color: "8C8C8C" } } },
  { text: { text: "///", options: { x: X0, y: 0.55, w: 0.45, h: 0.35, fontFace: "Arial", fontSize: 13, bold: true, color: RUST, margin: 0 } } },
  { text: { text: "M.IA009 · TAAC", options: { x: X0 + 0.36, y: 0.55, w: 3, h: 0.35, fontFace: "Arial", fontSize: 13, bold: true, color: INK, margin: 0 } } } ] });

// ---------- helpers
const ACTS = ["Problem", "Idea", "Verdict", "Why", "Lessons"];
function tracker(s, act) {
  if (act == null) return;
  const runs = [];
  ACTS.forEach((a, i) => {
    runs.push({ text: `${i + 1} ${a}`, options: { color: i === act ? RUST : (i < act ? MID : LIGHT), bold: i === act } });
    if (i < ACTS.length - 1) runs.push({ text: "   ", options: {} });
  });
  s.addText(runs, { x: 5.6, y: 0.55, w: XR - 5.6, h: 0.35, fontFace: MONO, fontSize: 10.5, align: "right", margin: 0, isTextBox: true });
}
function frame(s, num, act, src, rightLabel) {
  tracker(s, act);
  if (rightLabel) s.addText(rightLabel, { x: 6, y: 0.55, w: XR - 6, h: 0.35, fontSize: 13, color: INK, align: "right", margin: 0, isTextBox: true });
  if (src) s.addText(src, { x: X0, y: 7.0, w: 9.9, h: 0.28, fontSize: 8.5, color: LIGHT, margin: 0, isTextBox: true });
  s.addText(num, { x: 11.55, y: 7.0, w: 0.7, h: 0.28, fontFace: MONO, fontSize: 10, color: LIGHT, align: "right", margin: 0, isTextBox: true });
}
function title(s, t, o = {}) {
  s.addText(t, { x: X0, y: o.y || 1.08, w: o.w || W, h: o.h || 0.75, fontSize: o.size || 32, bold: true, color: INK, valign: "top", margin: 0, isTextBox: true, charSpacing: -0.5 });
}
function lead(s, t, o = {}) { s.addText(t, { x: X0, y: o.y || 1.85, w: o.w || W, h: o.h || 0.5, fontSize: o.size || 16, color: MID, valign: "top", margin: 0, isTextBox: true }); }
function label(s, t, x, y, w, color) { s.addText(t.toUpperCase(), { x, y, w, h: 0.26, fontFace: MONO, fontSize: 9.5, color: color || MID, charSpacing: 1.2, margin: 0, isTextBox: true }); }
function body(s, t, x, y, w, h, o = {}) { s.addText(t, Object.assign({ x, y, w, h, fontSize: 14, color: INK, valign: "top", margin: 0, isTextBox: true, paraSpaceAfter: 5 }, o)); }
function box(s, x, y, w, h, kind) {
  const k = { ours: [RUSTBG, RUST, 1.5], plain: ["FFFFFF", INK, 1.25], soft: [PALE, PALE, 0], faint: ["FFFFFF", GRID, 1] }[kind || "plain"];
  s.addShape(pres.shapes.RECTANGLE, { x, y, w, h, fill: { color: k[0] }, line: { color: k[1], width: k[2] || 0.1 } });
}
function img(s, f, x, y, w, px) { s.addImage({ path: f, x, y, w, h: w * px[1] / px[0] }); }
function decision(s, t, y = 6.28) {
  s.addShape(pres.shapes.LINE, { x: X0, y, w: W, h: 0, line: { color: RUST, width: 1 } });
  s.addText([{ text: "DECISION  ", options: { fontFace: MONO, color: RUST, bold: true, fontSize: 10 } }, { text: t, options: { color: INK, fontSize: 12.5 } }],
    { x: X0, y: y + 0.08, w: W, h: 0.55, valign: "top", margin: 0, isTextBox: true });
}
function arrow(s, x, y, w) { s.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: MID, width: 1.5, endArrowType: "triangle" } }); }
const B = (pt, c) => ({ type: pt ? "solid" : "none", pt: pt || 0, color: c || GRID });
const hdr = (cells) => cells.map((t) => ({ text: t, options: { bold: true, color: MID, fontSize: 10.5, fontFace: MONO, border: [B(), B(), B(1, INK), B()] } }));
function row(cells, o = {}) { return cells.map((t, i) => ({ text: String(t), options: Object.assign({ fontSize: 13, color: INK, border: [B(), B(), B(0.75), B()] }, typeof o === "function" ? o(i) : o) })); }
const OURS = { color: RUST, bold: true, fontSize: 13, border: [B(), B(), B(1, INK), B()] };
let current = null;
function page(section) { current = pres.addSlide({ masterName: "LEDGER", sectionTitle: section }); return current; }
// builds: fn(slide, step) for step 0..n-1; notes on the first page, a pointer on the rest
function build(n, section, fn, notes) {
  for (let k = 0; k < n; k++) { const s = page(section); fn(s, k); s.addNotes(k === 0 ? notes : `(revelação ${k + 1} de ${n}; ver notas da página anterior)`); }
}
const SP = (who, t) => `${who}, ${t}. `;

// ====================================================================== ACT 0: cover
pres.addSection({ title: "Opening" });
{
  const s = page("Opening");
  s.addText("December 2026", { x: 8, y: 0.55, w: XR - 8, h: 0.35, fontSize: 13, color: INK, align: "right", margin: 0, isTextBox: true });
  s.addText("Fishr without\nenvironment labels", { x: X0, y: 1.45, w: 7.2, h: 2.4, fontSize: 54, bold: true, color: INK, margin: 0, valign: "top", isTextBox: true, charSpacing: -1.5 });
  s.addShape(pres.shapes.LINE, { x: X0, y: 4.0, w: 6.6, h: 0, line: { color: INK, width: 1 } });
  body(s, "Can Fishr infer its own training environments?\nFinal presentation: problem, proposal, results", X0, 4.2, 6.6, 0.8, { fontSize: 16, color: MID });
  label(s, "Presented by", X0, 5.55, 3); body(s, "Afonso Coelho · Miguel Carvalho · Diogo Amaral", X0, 5.85, 6, 0.35, { fontSize: 13, bold: true });
  label(s, "Paper", 8.95, 5.55, 3); body(s, "Ramé, Dancette & Cord, ICML 2022", 8.95, 5.85, 3.3, 0.35, { fontSize: 13, bold: true });
  img(s, F + "cover_digits.png", 8.95, 1.45, 2.85, [561, 791]);
  s.addNotes(SP("Afonso", "0:05") + "Somos o grupo do Fishr. A pergunta de todo o trabalho: o Fishr consegue descobrir sozinho os ambientes de treino de que precisa?");
}

// ====================================================================== ACT 1: problem
pres.addSection({ title: "1 Problem" });
build(2, "1 Problem", (s, k) => {
  frame(s, "02", 0, "Colored MNIST: Arjovsky et al., 2019. ERM numbers: our run of the official Fishr script, 10 restarts.");
  title(s, "A model can be right for the wrong reason");
  lead(s, "Task: is the digit < 5? Shape is causal but noisy (25% of labels flipped). Colour is a shortcut planted in the data.");
  label(s, "Training · colour agrees with the label 90% / 80%", X0, 2.75, 7);
  img(s, F + "digits_train.png", X0, 3.05, 6.6, [1218, 140]);
  s.addText([{ text: "86%", options: { fontSize: 44, bold: true, color: INK } }, { text: "\nERM train accuracy", options: { fontSize: 13, color: MID } }],
    { x: 8.6, y: 2.75, w: 3.6, h: 1.3, margin: 0, isTextBox: true, valign: "top" });
  if (k >= 1) {
    label(s, "Test · colour agrees with the label 10%", X0, 4.4, 7, RUST);
    img(s, F + "digits_test.png", X0, 4.7, 6.6, [1218, 140]);
    s.addText([{ text: "14%", options: { fontSize: 44, bold: true, color: RUST } }, { text: "\nERM test accuracy: below chance", options: { fontSize: 13, color: RUST } }],
      { x: 8.6, y: 4.4, w: 3.6, h: 1.3, margin: 0, isTextBox: true, valign: "top" });
    body(s, "ERM uses whatever lowers the training loss. Colour predicts better than shape in training, so ERM learns colour and fails when the correlation flips.", X0, 5.85, W, 0.7, { fontSize: 15, bold: true });
  }
}, SP("Miguel", "0:20") + "Primeira página: o dígito é menor que 5? A forma decide, mas 25% das etiquetas estão trocadas, por isso a forma só acerta 75%. A cor concorda com a etiqueta 90% e 80% no treino. O ERM tem 86% no treino. [clique] No teste a cor inverte-se e o ERM cai para 14%, abaixo do acaso. Aprendeu a cor, não a forma.");

build(2, "1 Problem", (s, k) => {
  frame(s, "03", 0, "IRM: Arjovsky et al., 2019. Fishr: Ramé et al., ICML 2022. Accuracies: our run of the official code, noise 0.25, ceiling 75%.");
  title(s, "Fishr fixes it, if you tell it the environments");
  const cards = [["IRMv1", "1st order", "Same mean gradient in every environment.", "65.7%", false], ["Fishr", "2nd order", "Same per-example gradient variance in every environment. Near the optimum this matches the loss curvature.", "69.4%", true]];
  cards.forEach(([n, o, d, acc, ours], i) => {
    const x = X0 + i * 3.75;
    box(s, x, 2.0, 3.55, 2.45, ours ? "ours" : "plain");
    label(s, o, x + 0.2, 2.12, 3, ours ? RUST : MID);
    body(s, n, x + 0.2, 2.42, 3.1, 0.4, { fontSize: 18, bold: true, color: ours ? RUST : INK });
    body(s, d, x + 0.2, 2.85, 3.15, 0.95, { fontSize: 12.5 });
    body(s, acc + "  OOD test", x + 0.2, 3.85, 3.1, 0.45, { fontSize: 16, bold: true, color: ours ? RUST : INK });
  });
  body(s, [{ text: "Fishr's penalty", options: { bold: true, breakLine: true } }, { text: "v_e = variance of the last-layer gradients in environment e", options: { breakLine: true } }, { text: "penalty = Σ_e ‖v_e − v̄‖²" }],
    X0 + 7.6, 2.05, W - 7.6, 1.4, { fontSize: 13, fontFace: "Arial" });
  if (k >= 1) {
    box(s, X0, 4.75, W, 1.3, "ours");
    body(s, "But the penalty is a sum over environments: every training example must come labelled with its environment. Real datasets rarely have these labels.", X0 + 0.25, 4.88, 6.3, 1.1, { fontSize: 14 });
    body(s, "Can Fishr infer its own environments?", X0 + 6.8, 4.95, W - 7.0, 1.0, { fontSize: 22, bold: true, color: RUST, valign: "middle" });
  }
}, SP("Afonso", "0:15") + "O IRM pede que o gradiente médio seja igual em todos os ambientes, primeira ordem. O Fishr pede que a variância dos gradientes por exemplo seja igual, segunda ordem, e perto do ótimo isso aproxima a curvatura. Resultado: 69.4%, perto do teto de 75. [clique] Mas a penalização é uma soma sobre ambientes: cada exemplo tem de vir com a etiqueta do seu ambiente. Daí a nossa pergunta: o Fishr consegue inferir os próprios ambientes?");

{
  const s = page("1 Problem");
  frame(s, "04", 0, "results/cmnist/fishr_reproduction.md. Paper: Table 2. Ours: official script, noise 0.25, 10 restarts, mean ± std.");
  title(s, "First, we reproduced the paper");
  img(s, F + "repro.png", X0, 1.95, 6.5, [1672, 924]);
  body(s, [{ text: "Official code: ", options: { bold: true } }, { text: "all four methods within one standard deviation of the paper.", options: { breakLine: true } },
    { text: "Our own Fishr: ", options: { bold: true } }, { text: "closed-form per-example gradients, equal to BackPACK's to 3·10⁻⁸. With the true environments it reaches 69.8%: our ceiling for everything that follows.", options: {} }],
    8.0, 2.1, XR - 8.0, 3.2, { fontSize: 14, paraSpaceAfter: 12 });
  decision(s, "Reproduce before changing anything, so the ceiling and the training pipeline are ours and every later comparison runs on the same code.");
  s.addNotes(SP("Miguel", "0:15") + "Antes de mudar alguma coisa reproduzimos o artigo com o código oficial: os quatro métodos ficam dentro de um desvio-padrão. Depois reimplementámos o Fishr com gradientes por exemplo em forma fechada, iguais aos do BackPACK. Com os ambientes verdadeiros dá 69.8%: é o nosso teto.");
}
{
  const s = page("1 Problem");
  frame(s, "05", 0, "Waterbirds, frozen ResNet-50 features, last layer, 10 seeds. results/raw/waterbirds.csv, results/controls/waterbirds_lambda0_effect.csv");
  title(s, "Without labels, Fishr keeps only part of its gain");
  lead(s, "The only label-free option for Fishr is a random split. We measured what that costs, on a second dataset.");
  img(s, F + "wb_limitation.png", X0, 2.45, 5.6, [1584, 1100]);
  body(s, [{ text: "Random split: 66.7% ", options: { bold: true } }, { text: "worst group, against 69.6% with true environments and 60.8% for ERM.", options: { breakLine: true } },
    { text: "It is the penalty, not the schedule: ", options: { bold: true } }, { text: "ERM stopped at Fishr's step 300 gets 49.5%; with λ = 0 the random split loses 5.0 points (10/10 seeds).", options: { breakLine: true } },
    { text: "So there is room to gain: ", options: { bold: true } }, { text: "a better split than random should close the gap to the true environments.", options: {} }],
    7.25, 2.55, XR - 7.25, 3.4, { fontSize: 13.5, paraSpaceAfter: 10 });
  decision(s, "Second dataset: Waterbirds (real images, worst-group accuracy). Unlike Colored MNIST it has no label noise, so we test the same question in two regimes.");
  s.addNotes(SP("Diogo", "0:20") + "Sem etiquetas, a única opção do Fishr é dividir ao acaso. No Waterbirds isso dá 66.7% no pior grupo, contra 69.6% com os ambientes verdadeiros. O controlo com λ=0 mostra que é a penalização que ajuda, não o calendário de treino. Escolhemos o Waterbirds porque são imagens reais e não tem ruído de etiqueta: o mesmo problema em dois regimes diferentes.");
}

// ====================================================================== ACT 2: idea
pres.addSection({ title: "2 Idea" });
{
  const s = page("2 Idea");
  frame(s, "06", 1, "Creager et al., ICML 2021 (Fig. 4 for the regimes). Bars: our grid, noise 0.05, 10 seeds, Fishr trained on each split. Other label-free methods: annex A2.");
  title(s, "EIIL already infers environments, with IRM's criterion");
  const steps = ["Train a reference ERM and freeze it.", "Find the split of the training set that most violates the IRMv1 penalty.", "Train an invariant model on that split."];
  steps.forEach((t, i) => { s.addText(`${i + 1}`, { x: X0, y: 1.95 + i * 0.55, w: 0.35, h: 0.4, fontFace: MONO, fontSize: 15, bold: true, color: MID, margin: 0, isTextBox: true }); body(s, t, X0 + 0.45, 1.97 + i * 0.55, 5.6, 0.5, { fontSize: 14 }); });
  const t = [hdr(["Label noise", "Reference ERM learns", "EIIL"]), row(["> 0.2", "mostly colour", "≥ IRM with true envs"]), row(["0.1 to 0.2", "a mix", "between ERM and IRM"]),
    row(["< 0.1", "mostly shape", "fails"], { color: RUST, bold: true, fontSize: 13, border: [B(), B(), B(0.75), B()] })];
  s.addTable(t, { x: X0, y: 3.75, w: 6.1, colW: [1.5, 2.3, 2.3], rowH: 0.36, fontFace: "Arial" });
  label(s, "Colored MNIST · label noise 0.05", 7.9, 1.95, 4.3);
  img(s, F + "eiil_low_noise.png", 7.9, 2.25, 3.9, [1232, 968]);
  decision(s, "Keep EIIL's pipeline and its baselines, and change only the step that chooses the split. Any difference is then due to the criterion. No other method infers splits with Fishr's own statistic (annex A2).");
  s.addNotes(SP("Afonso", "0:20") + "O EIIL já infere ambientes: congela um ERM, procura a divisão que mais viola o IRMv1 e treina nela. Mas depende do que o ERM aprendeu: com pouco ruído o ERM aprende a forma e o EIIL falha. Nós confirmámos: a 0.05 o Fishr sobre a divisão do EIIL dá 40.4%, abaixo do ERM. Decisão: ficar com o pipeline do EIIL e mudar só o passo 2. Revimos também JTT, LfF e ZIN; nenhum usa o critério do Fishr (anexo A2).");
}
build(2, "2 Idea", (s, k) => {
  frame(s, "07", 1, null);
  title(s, "Our idea: infer the split with Fishr's own statistic");
  lead(s, "Fishr-EI: same three steps as EIIL. Only step 2 changes.");
  const rows = [["EIIL", ["Train a reference ERM", "Split where the IRMv1 penalty is largest", "Train IRM on the split"], ["it learns the shortcut", "1st order: mean gradient", ""], false],
    ["Fishr-EI", ["Train a reference ERM", "Split where the Fishr penalty is largest", "Train Fishr on the split"], ["same as EIIL", "2nd order: gradient variance", "standard Fishr, from scratch"], true]];
  rows.forEach(([n, st, sub, ours], r) => {
    if (r === 1 && k === 0) return;
    const y = 2.65 + r * 1.65;
    body(s, n, X0, y + 0.45, 1.4, 0.5, { fontSize: 18, bold: true, color: ours ? RUST : INK });
    st.forEach((t, i) => {
      const x = X0 + 1.6 + i * 3.25, hl = ours && i === 1;
      box(s, x, y, 2.9, 1.35, hl ? "ours" : "plain");
      label(s, `Step ${i + 1}` + (hl ? " · new" : ""), x + 0.15, y + 0.12, 2.6, hl ? RUST : MID);
      body(s, t, x + 0.15, y + 0.42, 2.65, 0.55, { fontSize: 13.5, bold: true, color: hl ? RUST : INK });
      if (sub[i]) body(s, sub[i], x + 0.15, y + 0.98, 2.65, 0.3, { fontSize: 10.5, color: MID });
      if (i < 2) arrow(s, x + 2.95, y + 0.68, 0.27);
    });
  });
  if (k >= 1) decision(s, "Infer with the same statistic that the model is later trained to equalise: the split should then be exactly the one where Fishr's penalty has something to fix.");
}, SP("Afonso", "0:15") + "O pipeline do EIIL em três passos. [clique] O nosso é igual, exceto no passo 2: em vez de procurar onde o IRMv1 é maior, procuramos onde a penalização do próprio Fishr é maior. A ideia é inferir com a mesma estatística que depois se treina para igualar.");

build(2, "2 Idea", (s, k) => {
  frame(s, "08", 1, "Toy example from Checkpoint 2: two groups of two examples, d = 2, reference weights w = (1, 1).");
  title(s, "Why second order: same mean, different spread");
  img(s, F + "toy_geom.png", X0, 1.9, 4.3, [690, 660]);
  body(s, [{ text: "Group 1: ", options: { bold: true } }, { text: "gradients (2, 0) and (0, 2)", options: { breakLine: true } }, { text: "Group 2: ", options: { bold: true, color: RUST } }, { text: "gradients (1, 1) and (1, 1)" }],
    6.0, 2.0, 6.2, 0.75, { fontSize: 15 });
  box(s, 6.0, 3.0, 2.95, 2.3, "plain");
  label(s, "EIIL sees w·g", 6.15, 3.12, 2.7);
  body(s, "2 and 2 in both groups.", 6.15, 3.45, 2.65, 0.4, { fontSize: 15, bold: true });
  body(s, "Every gradient lies on the same line: nothing to split.", 6.15, 3.95, 2.65, 1.1, { fontSize: 12.5, color: MID });
  if (k >= 1) {
    box(s, 9.25, 3.0, 3.0, 2.3, "ours");
    label(s, "Fishr-EI sees the variance", 9.4, 3.12, 2.75, RUST);
    body(s, "(1, 1) against (0, 0).", 9.4, 3.45, 2.7, 0.4, { fontSize: 15, bold: true, color: RUST });
    body(s, "Group 1 spreads, group 2 does not: the groups separate.", 9.4, 3.95, 2.7, 1.1, { fontSize: 12.5 });
    body(s, "A first-order criterion compresses each gradient into one number; the second moment keeps every coordinate.", 6.0, 5.5, 6.25, 0.6, { fontSize: 13, italic: true });
  }
}, SP("Afonso", "0:20") + "Porquê segunda ordem? Dois grupos com o mesmo gradiente médio. O EIIL olha para uma projeção da média e vê 2 e 2: não há nada para dividir. [clique] A variância vê (1,1) contra (0,0): os grupos separam-se. É isto que o critério de primeira ordem perde.");

{
  const s = page("2 Idea");
  frame(s, "09", 1, "Derivations and proofs: annex A3. Implementation: shared/fishr_ei.py, checked by brute force (global optimum in 239/240 small cases).");
  title(s, "Fishr-EI: the inference criterion");
  img(s, F + "eq_a3_0.png", X0, 1.95, 4.4, [1222, 161]);
  img(s, F + "eq_a3_1.png", X0, 2.65, 4.7, [1304, 161]);
  body(s, "q* = argmax over q ∈ {0,1}ᴺ of ‖D(q)‖²", X0, 3.4, 5.4, 0.4, { fontSize: 15, bold: true });
  body(s, "h_i: squared, centred last-layer gradient of example i under the frozen reference ERM. D(q): gap in mean h between the two groups.", X0, 3.85, 5.4, 0.9, { fontSize: 12.5, color: MID });
  const props = [["No balance term", "Everything in one group gives D = 0, the worst value."], ["A hard 0/1 split", "‖D(q)‖² is convex in q, so the optimum is at a vertex."], ["No inference hyperparameters", "Alternating ascent, 20 restarts, < 10 steps, monotone."]];
  props.forEach(([h, d], i) => { const y = 1.95 + i * 0.95; box(s, 7.1, y, XR - 7.1, 0.86, "faint"); body(s, h, 7.28, y + 0.08, 4.8, 0.3, { fontSize: 13.5, bold: true }); body(s, d, 7.28, y + 0.4, 4.8, 0.4, { fontSize: 12, color: MID }); });
  box(s, X0, 4.85, W, 1.25, "soft");
  label(s, "What the criterion also sees", X0 + 0.2, 4.95, 6);
  img(s, F + "eq_decomp.png", X0 + 0.2, 5.3, 5.6, [1897, 192]);
  body(s, "A group's mean h is its gradient variance plus the squared shift of its mean gradient. The shift enters only when the groups differ in size.", 7.1, 5.2, XR - 7.3, 0.8, { fontSize: 12, italic: true });
  s.addNotes(SP("Afonso", "0:20") + "O critério: h_i é o gradiente centrado ao quadrado de cada exemplo; D(q) é a diferença de h médio entre os grupos; maximizamos a norma. Três propriedades: pôr tudo num grupo dá zero, por isso não há termo de equilíbrio; é convexo, por isso a divisão sai 0/1; e não tem hiperparâmetros. Limitação que dizemos nós: além da variância, o critério vê o desvio da média quando os grupos têm tamanhos diferentes.");
}
{
  const s = page("2 Idea");
  frame(s, "10", 1, "theory/toy/lin.py: linear toy from Checkpoint 2, 5 seeds, 20 000 examples; purity against the colour groups. Reproduced with the final code.");
  title(s, "What we expected at Checkpoint 2");
  lead(s, "On a linear toy, Fishr-EI recovered the colour groups at every noise level.");
  const t = [hdr(["Label noise", "0.05", "0.10", "0.15", "0.20", "0.25"]), row(["Fishr-EI purity", "0.927", "0.940", "0.939", "0.940", "0.943"], (i) => i ? { color: RUST, bold: true, fontSize: 13, border: [B(), B(), B(0.75), B()] } : { fontSize: 13, color: INK, border: [B(), B(), B(0.75), B()] }),
    row(["Error-split purity", "0.912", "0.935", "0.958", "0.981", "0.995"]), row(["All in one group", "0.849", "0.849", "0.849", "0.849", "0.849"], { fontSize: 13, color: MID, border: [B(), B(), B(0.75), B()] })];
  s.addTable(t, { x: X0, y: 2.55, w: 7.4, colW: [2.4, 1, 1, 1, 1, 1], rowH: 0.4, fontFace: "Arial" });
  box(s, 9.0, 2.55, XR - 9.0, 2.2, "plain");
  label(s, "Hypothesis", 9.18, 2.67, 3);
  body(s, "If the split recovers the colour groups, Fishr trained on it should approach the true-environment ceiling.", 9.18, 3.0, XR - 9.4, 1.6, { fontSize: 14, bold: true });
  box(s, X0, 4.95, W, 0.95, "ours");
  body(s, "Purity was the metric we trusted. The real data will show it was the wrong one.", X0 + 0.25, 5.1, W - 0.5, 0.7, { fontSize: 16, bold: true, color: RUST, valign: "middle" });
  s.addNotes(SP("Afonso", "0:10") + "No Checkpoint 2 testámos o critério num exemplo linear: o Fishr-EI recuperava os grupos de cor com pureza 0.93 a 0.94. A hipótese era: se recupera os grupos, o Fishr treinado neles aproxima-se do teto. Guardem a palavra pureza: vamos ver que era a métrica errada.");
}
build(2, "2 Idea", (s, k) => {
  frame(s, "11", 1, "Nothing is tuned on test data. EIIL's inference: held-out training data on Colored MNIST, the validation set on Waterbirds. Fishr-EI has nothing to tune. Annex A6.");
  title(s, "Design: each split answers one question");
  const sp = [["true", "ceiling", "How good can it get?", false], ["random", "floor", "What do we get with no information?", false], ["ERM errors", "JTT-style heuristic", "Is a simple heuristic enough?", false],
    ["EIIL", "direct competitor", "Is first order enough?", false], ["Fishr-EI", "ours", "Does second order help?", true]];
  const bw = 2.0, g = (W - 5 * bw) / 4;
  sp.forEach(([n, r, q, ours], i) => {
    const x = X0 + i * (bw + g); box(s, x, 1.95, bw, 1.75, ours ? "ours" : "plain");
    body(s, n, x + 0.13, 2.05, bw - 0.26, 0.35, { fontSize: 15, bold: true, color: ours ? RUST : INK });
    label(s, r, x + 0.13, 2.42, bw - 0.2, ours ? RUST : MID);
    body(s, q, x + 0.13, 2.8, bw - 0.26, 0.85, { fontSize: 12.5, italic: true });
  });
  body(s, [{ text: "Same Fishr code and data on every split: only the split changes. ", options: { bold: true } }, { text: "Hyperparameters: the paper's on Colored MNIST; on Waterbirds λ and ℓ2 chosen per split on validation worst group.", options: { breakLine: true } },
    { text: "Colored MNIST ", options: { bold: true } }, { text: "at label noise 0.05, 0.10, 0.25 · ", options: {} }, { text: "Waterbirds ", options: { bold: true } }, { text: "worst-group accuracy · 10 seeds each, paired." }],
    X0, 3.95, W, 0.8, { fontSize: 13.5 });
  if (k >= 1) {
    box(s, X0, 4.9, W, 1.2, "ours");
    label(s, "Pre-registered at Checkpoint 2", X0 + 0.2, 5.0, 5, RUST);
    body(s, "Fishr-EI works only if it beats EIIL and the error split: paired Wilcoxon over 10 seeds, Holm-corrected p < 0.05.", X0 + 0.2, 5.3, 7.2, 0.75, { fontSize: 14, bold: true });
    body(s, "Holm family fixed before any result: those 2 tests per setting, 6 on Colored MNIST and 2 on Waterbirds. Everything else is exploratory (annex A5).", 8.75, 5.05, XR - 8.95, 1.0, { fontSize: 11.5, color: MID });
  }
}, SP("Diogo", "0:25") + "Cada divisão responde a uma pergunta: a verdadeira dá o teto, a aleatória o chão, os erros do ERM testam se uma heurística simples chega, o EIIL se a primeira ordem chega, e o Fishr-EI se a segunda ordem ajuda. O Fishr é sempre o mesmo código: só muda a divisão. No Colored MNIST usamos os hiperparâmetros do artigo; no Waterbirds o λ e o ℓ2 foram escolhidos por divisão na validação, pelo pior grupo. Nada foi afinado no teste. [clique] E a regra estava escrita antes dos resultados: o Fishr-EI tem de bater o EIIL e os erros, com Wilcoxon emparelhado e Holm. Fixámos a família antes de ver números.");

// ====================================================================== ACT 3: verdict
pres.addSection({ title: "3 Verdict" });
build(2, "3 Verdict", (s, k) => {
  frame(s, "12", 2, "Paired Wilcoxon, 10 seeds; Holm-adjusted p. Smallest possible p with 10 pairs: 0.002. results/stats_primary.csv");
  title(s, "Does Fishr-EI meet the rule?");
  const reg = { fontSize: 13, color: INK, border: [B(), B(), B(0.75), B()] };
  const yes = { color: RUST, bold: true, fontSize: 13, border: [B(), B(), B(0.75), B()] };
  const hide = { fontSize: 13, color: "D0D0D0", border: [B(), B(), B(0.75), B()] };
  const t = [hdr(["Setting", "Fishr-EI", "EIIL", "ERM errors", "random", "true", "p vs EIIL", "p vs errors", "rule met?"]),
    row(["Colored MNIST, noise 0.05", "57.5", "40.4", "38.8", "73.8", "90.6", "0.035", "0.098", "no"]),
    row(["Colored MNIST, noise 0.10", "53.5", "53.3", "49.2", "56.2", "85.7", "0.39", "0.56", "no"]),
    row(["Colored MNIST, noise 0.25", "52.0", "61.6", "57.3", "12.7", "69.8", "0.098", "0.39", "no"]),
    k >= 1 ? row(["Waterbirds, worst group", "73.1", "67.9", "66.6", "66.7", "69.6", "0.008", "0.008", "yes"], (i) => (i === 1 || i >= 6 ? yes : reg))
      : row(["Waterbirds, worst group", "?", "?", "?", "?", "?", "?", "?", "?"], hide)];
  s.addTable(t, { x: X0, y: 2.0, w: W, colW: [2.75, 0.95, 0.85, 1.1, 0.9, 0.8, 1.05, 1.1, 1.47], rowH: 0.5, fontFace: "Arial" });
  body(s, "Colored MNIST: OOD test accuracy (%). Waterbirds: worst-group test accuracy (%).", X0, 4.65, W, 0.3, { fontSize: 11, color: MID });
  if (k >= 1) {
    box(s, X0, 5.15, W, 0.95, "ours");
    body(s, "Yes on Waterbirds, no on Colored MNIST. The rest of the talk is about why.", X0 + 0.25, 5.25, W - 0.5, 0.75, { fontSize: 18, bold: true, color: RUST, valign: "middle" });
  }
}, SP("Diogo", "0:20") + "A resposta logo à cabeça. No Colored MNIST não cumpre em nenhum nível: a 0.05 bate o EIIL mas não os erros, a 0.10 empata, a 0.25 perde. [clique] No Waterbirds cumpre: bate os dois com p de Holm 0.008. O resto da apresentação é sobre porquê.");

{
  const s = page("3 Verdict");
  frame(s, "13", 2, "Worst-group test accuracy, 10 seeds; Fishr's λ and ℓ2 chosen on validation worst group. results/raw/waterbirds.csv, results/final_table_waterbirds.csv");
  title(s, "Waterbirds: Fishr-EI has the best worst group");
  img(s, F + "wb_wga.png", X0, 1.95, 6.9, [1892, 1144]);
  label(s, "Inferred splits", 8.4, 2.05, 3.8);
  const t = [hdr(["", "purity", "worst group"]), row(["ERM errors", "0.951", "66.6"]), row(["EIIL", "0.926", "67.9"]), row(["Fishr-EI", "0.899", "73.1"], OURS)];
  s.addTable(t, { x: 8.4, y: 2.35, w: 3.85, colW: [1.55, 1.0, 1.3], rowH: 0.38, fontFace: "Arial" });
  body(s, "+5.2 over EIIL and +6.5 over the error split, 9/10 seeds each, Holm p = 0.008. It is even above the true environments on average (not significant, annex A5).", 8.4, 4.05, 3.85, 1.2, { fontSize: 13 });
  box(s, 8.4, 5.3, 3.85, 0.85, "ours");
  body(s, "Lowest purity, best worst group: purity does not predict the result.", 8.55, 5.38, 3.6, 0.7, { fontSize: 12.5, bold: true, color: RUST, valign: "middle" });
  s.addNotes(SP("Diogo", "0:25") + "No Waterbirds o Fishr-EI tem 73.1% no pior grupo, mais 5.2 que o EIIL e mais 6.5 que os erros. Em média passa até os ambientes verdadeiros, mas não lemos isso como bater o teto: a diferença verdadeira menos aleatória é só 2.9 pontos e os 'verdadeiros' são uma regra nossa (anexo A5). Primeiro sinal de que a pureza engana: o Fishr-EI tem a pureza mais baixa das três divisões e o melhor resultado.");
}
{
  const s = page("3 Verdict");
  frame(s, "14", 2, "Mean of 10 seeds, 95% CI. results/raw/cmnist.csv, results/stats_primary.csv. Ceiling = 1 − label noise.");
  title(s, "Colored MNIST: a win at low noise, but not enough");
  img(s, F + "cmnist_noise.png", X0, 1.95, 6.7, [1892, 1144]);
  const t = [hdr(["", "0.05", "0.10", "0.25"]), row(["true", "90.6", "85.7", "69.8"]), row(["random", "73.8", "56.2", "12.7"]), row(["ERM errors", "38.8", "49.2", "57.3"]),
    row(["EIIL", "40.4", "53.3", "61.6"]), row(["Fishr-EI", "57.5", "53.5", "52.0"], OURS)];
  label(s, "OOD test accuracy (%)", 8.2, 2.05, 4);
  s.addTable(t, { x: 8.2, y: 2.35, w: 4.05, colW: [1.65, 0.8, 0.8, 0.8], rowH: 0.34, fontFace: "Arial" });
  body(s, [{ text: "At 0.05: ", options: { bold: true } }, { text: "+17.1 over EIIL (9/10 seeds, p = 0.035), but not significant against the error split.", options: { breakLine: true } },
    { text: "At 0.05 every inferred split, ours included, ends below the random one (10/10 seeds, Holm p = 0.047). At 0.10 also on average, but not significantly.", options: { bold: true, color: RUST } }],
    8.2, 4.55, 4.05, 1.6, { fontSize: 12.5, paraSpaceAfter: 8 });
  s.addNotes(SP("Miguel", "0:25") + "No Colored MNIST, a 0.05 o Fishr-EI ganha 17 pontos ao EIIL, o único teste significativo aqui, mas não aos erros do ERM. A 0.25 fica abaixo de ambos. E um aviso que fazemos nós: a 0.05 todas as divisões inferidas ficam abaixo da aleatória, em 10 de 10 seeds. A 0.10 também em média, mas sem significância. Ou seja, inferir ambientes pode ser pior do que não inferir.");
}

// ====================================================================== ACT 4: why
pres.addSection({ title: "4 Why" });
build(2, "4 Why", (s, k) => {
  frame(s, "15", 3, "Post-hoc only: the trained models are not changed. Colour counterfactual on the whole test set; surrogate tree of depth 2. results/figures/cmnist_xai_table.md; train accuracy: results/figures/cmnist_table.md");
  title(s, "Did Fishr-EI at least remove the shortcut?");
  label(s, "Test 1 · colour counterfactual", X0, 1.95, 5);
  img(s, F + "digit_red.png", X0, 2.3, 1.15, [224, 224]); arrow(s, X0 + 1.3, 2.88, 0.8); img(s, F + "digit_green.png", X0 + 2.25, 2.3, 1.15, [224, 224]);
  body(s, "Swap only the colour of every test image. Count how many predictions change.", X0 + 3.65, 2.35, 2.5, 1.1, { fontSize: 12.5 });
  label(s, "Test 2 · surrogate tree", 7.6, 1.95, 4.5);
  body(s, "Fit a depth-2 tree to the model's predictions, from colour and digit. Which feature does it split on first?", 7.6, 2.3, XR - 7.6, 1.1, { fontSize: 12.5 });
  if (k >= 1) {
    label(s, "Colored MNIST · label noise 0.05", X0, 3.75, 6);
    const t = [hdr(["Split", "predictions that flip", "tree root", "train accuracy"]), row(["true", "4.1%", "digit < 5 (10/10)", "91.7%"]), row(["ERM errors", "57.7%", "colour (8/10)", "81.4%"]),
      row(["EIIL", "52.2%", "colour (9/10)", "79.6%"]), row(["Fishr-EI", "9.2%", "digit < 5 (10/10)", "54.2%"], OURS)];
    s.addTable(t, { x: X0, y: 4.05, w: 7.6, colW: [1.7, 2.1, 2.1, 1.7], rowH: 0.36, fontFace: "Arial" });
    box(s, 9.1, 4.05, XR - 9.1, 2.0, "ours");
    body(s, [{ text: "Yes: it barely reacts to colour.", options: { bold: true, breakLine: true } }, { text: "But look at the last column: 54% in training is close to chance." }],
      9.27, 4.17, XR - 9.45, 1.8, { fontSize: 14, color: RUST });
  }
}, SP("Miguel", "0:20") + "Antes de explicar a falha, perguntámos: o Fishr-EI tirou pelo menos o atalho? Dois testes: trocar só a cor das imagens de teste e contar quantas predições mudam; e ajustar uma árvore de profundidade 2 às predições. [clique] Com o EIIL e os erros mais de metade das predições muda e a árvore começa pela cor. Com o Fishr-EI muda 9% e a árvore começa pelo dígito. Mas olhem para a última coluna.");

{
  const s = page("4 Why");
  frame(s, "16", 3, "Train accuracy from results/raw/cmnist.csv; tree with no split at noise 0.10 in 6/10 seeds (results/figures/cmnist_xai_table.md).");
  title(s, "It stopped using colour, but did not learn shape");
  const stats = [["54%", "Fishr-EI train accuracy at noise 0.05 (true envs: 92%)"], ["50%", "at noise 0.25 (true envs: 71%): chance level"], ["6/10", "seeds at noise 0.10 where the surrogate tree finds no split at all"]];
  stats.forEach(([n, d], i) => { const x = X0 + i * 3.75; s.addText(n, { x, y: 2.05, w: 3.4, h: 0.95, fontSize: 48, bold: true, color: RUST, margin: 0, isTextBox: true }); body(s, d, x, 3.05, 3.3, 0.9, { fontSize: 13.5 }); });
  body(s, "A model that predicts almost the same thing for every image also ignores colour. Fishr collapses on the Fishr-EI split: train accuracy below 60% in 28 of 30 runs (9, 9 and 10 seeds at noise 0.05, 0.10, 0.25).", X0, 4.15, W, 0.9, { fontSize: 15 });
  box(s, X0, 5.2, W, 0.9, "ours");
  body(s, "Why does Fishr collapse on a split with about 90% colour purity?", X0 + 0.25, 5.3, W - 0.5, 0.7, { fontSize: 19, bold: true, color: RUST, valign: "middle" });
  s.addNotes(SP("Miguel", "0:15") + "O Fishr-EI deixou de usar a cor, mas também não aprendeu a forma: 54% de treino a 0.05, 50% a 0.25, o nível do acaso. A 0.10, em 6 de 10 seeds a árvore nem encontra divisão: o modelo é quase constante. Um modelo constante também ignora a cor. (O colapso não é exclusivo nosso: o EIIL a 0.10 também colapsa em 10/10.) Então porque é que o Fishr colapsa numa divisão com 89% de pureza de cor?");
}
{
  const s = page("4 Why");
  frame(s, "17", 3, "Diagnostic: noise 0.05 and 0.25 × 10 seeds × 4 splits, re-run on a second machine (RX 9070 XT); matches the main grid except at noise 0.25 (annex A8). results/cmnist/diag_sweep.csv");
  title(s, "Inside Fishr-EI's groups: the flipped labels");
  lead(s, "We opened the inferred groups and counted the examples whose label was flipped by the noise.");
  img(s, F + "diag_flips.png", X0, 2.45, 7.1, [2024, 968]);
  body(s, [{ text: "Ideal colour split: ", options: { bold: true } }, { text: "the same noise in both groups, as it should be.", options: { breakLine: true } },
    { text: "Fishr-EI: ", options: { bold: true, color: RUST } }, { text: "the small group holds the flipped labels: 32% against 0.4% at noise 0.05, 50% against 18% at 0.25.", options: { breakLine: true } },
    { text: "Our explanation: ", options: { bold: true } }, { text: "a flipped label gives the reference ERM a large, unusual gradient, so the variance criterion pulls those examples together." }],
    8.65, 2.55, XR - 8.65, 3.6, { fontSize: 13, paraSpaceAfter: 10 });
  s.addNotes(SP("Afonso", "0:20") + "Para perceber, abrimos os grupos inferidos e contámos as etiquetas trocadas pelo ruído. Na divisão ideal por cor o ruído é igual nos dois grupos. No Fishr-EI o grupo pequeno concentra as etiquetas trocadas: 32% contra 0.4% a 0.05, metade contra 18% a 0.25. A razão: uma etiqueta trocada dá ao ERM de referência um gradiente grande e diferente, e o critério de variância junta-os. Corremos este diagnóstico noutra máquina; bate com a grelha principal exceto a 0.25 (anexo A8).");
}
{
  const s = page("4 Why");
  frame(s, "18", 3, "Shape gap = difference between the two groups in how often shape gives the label. results/cmnist/diag_sweep.csv, annex A8.");
  title(s, "Why that breaks Fishr");
  const chain = [["Flipped labels concentrate in one group", false], ["At noise 0.25, shape is right 50% of the time there and 82% in the other", false], ["No predictor behaves the same in both groups", false], ["Fishr's penalty cannot be met: it collapses", true]];
  const cw = 2.45, cg = (W - 4 * cw) / 3;
  chain.forEach(([t, ours], i) => { const x = X0 + i * (cw + cg); box(s, x, 1.95, cw, 1.05, ours ? "ours" : "plain"); body(s, t, x + 0.13, 2.03, cw - 0.26, 0.9, { fontSize: 12.5, bold: true, color: ours ? RUST : INK, valign: "middle" }); if (i < 3) arrow(s, x + cw + 0.04, 2.48, cg - 0.08); });
  img(s, GAP, X0, 3.2, 7.4, [2400, 920]);
  body(s, [{ text: "Test accuracy tracks the shape gap more than purity.", options: { bold: true, breakLine: true } }, { text: "Over the 80 diagnostic runs, r = −0.72 with the gap against −0.31 with purity; at noise 0.05, r = −0.95. Fishr-EI: gap 0.32 at both noise levels; ideal colour split: 0.00. At 0.25 the gap explains less, and λ also matters (next slide)." }],
    8.85, 3.35, XR - 8.85, 2.6, { fontSize: 13, paraSpaceAfter: 8 });
  s.addNotes(SP("Afonso", "0:20") + "A cadeia: as etiquetas trocadas concentram-se num grupo; aí a forma só acerta 50%, no outro 82%; então nenhum preditor se comporta igual nos dois grupos e o Fishr não consegue cumprir a penalização: colapsa. O gráfico mostra que a exatidão acompanha este gap da forma mais do que a pureza: correlação −0.72 contra −0.31 nas 80 runs, −0.95 a 0.05. A 0.25 a relação é mais fraca, e é aí que entra o segundo fator.");
}
{
  const s = page("4 Why");
  frame(s, "19", 3, "Ideal colour split: groups = colour agrees / disagrees with the label (15% / 85%). Fishr's λ from the paper. results/cmnist/diag_sweep.csv");
  title(s, "Second factor: λ assumes balanced environments");
  img(s, F + "diag_collapse.png", X0, 1.95, 6.9, [1628, 968]);
  body(s, [{ text: "Even the ideal colour split collapses ", options: { bold: true } }, { text: "in 2/10 seeds at noise 0.25, and reaches 59.1% against 69.8% for the true environments.", options: { breakLine: true } },
    { text: "Its groups are 15% / 85%, and so are Fishr-EI's (15% to 23% small group). ", options: {} }, { text: "The paper's λ was tuned for two balanced environments.", options: { bold: true, breakLine: true } },
    { text: "Label noise is the main cause; λ makes it worse. We did not test a smaller λ.", options: { color: MID } }],
    8.45, 2.05, XR - 8.45, 4.0, { fontSize: 13, paraSpaceAfter: 10 });
  s.addNotes(SP("Miguel", "0:15") + "Há um segundo fator. Até a divisão ideal por cor colapsa em 2 de 10 seeds a 0.25 e fica 10 pontos abaixo dos ambientes verdadeiros. Os grupos dela são 15/85, como os do Fishr-EI, e o λ do artigo foi afinado para dois ambientes equilibrados. O fator principal é o ruído de etiqueta; o λ agrava. Não testámos λ menores: fica para trabalho futuro.");
}
{
  const s = page("4 Why");
  frame(s, "20", 3, "results/controls/waterbirds_lambda0_effect.csv (worst group, 10 seeds, Holm within the control family); results/xai/waterbirds_surrogate.csv");
  title(s, "Why it works on Waterbirds");
  const pts = [["No label noise", "The criterion cannot group flipped labels, so the only thing left to separate is the spurious background.", true],
    ["The penalty does the work", "On the Fishr-EI split, λ = 0 gives 69.1%; with the penalty 73.1% (+4.0, 10/10 seeds, p = 0.0098).", false],
    ["XAI does not separate the methods here", "The surrogate tree splits on bird type first for every split and seed: the gain shows in the worst group, not in the root feature.", false]];
  pts.forEach(([h, d, ours], i) => { const x = X0 + i * 3.75; box(s, x, 2.0, 3.5, 3.0, ours ? "ours" : "plain"); s.addText(`0${i + 1}`, { x: x + 0.2, y: 2.12, w: 1, h: 0.4, fontFace: MONO, fontSize: 18, bold: true, color: ours ? RUST : LIGHT, margin: 0, isTextBox: true });
    body(s, h, x + 0.2, 2.6, 3.1, 0.65, { fontSize: 16, bold: true, color: ours ? RUST : INK }); body(s, d, x + 0.2, 3.3, 3.1, 1.6, { fontSize: 13 }); });
  body(s, "Same criterion, same code: the difference between the two datasets is whether the labels are noisy.", X0, 5.35, W, 0.6, { fontSize: 16, bold: true });
  s.addNotes(SP("Diogo", "0:20") + "E porque funciona no Waterbirds? Primeiro, não há ruído de etiqueta: o critério não tem etiquetas trocadas para juntar, sobra o fundo espúrio. Segundo, a penalização faz o trabalho: na divisão do Fishr-EI, com λ=0 dá 69.1 e com a penalização 73.1, mais 4 pontos em todas as seeds. Terceiro, aqui o XAI não distingue métodos: a árvore começa sempre pelo tipo de pássaro. Mesmo critério, mesmo código: a diferença é o ruído nas etiquetas.");
}

// ====================================================================== ACT 5: lessons
pres.addSection({ title: "5 Lessons" });
{
  const s = page("5 Lessons");
  frame(s, "21", 4, null);
  title(s, "What we learned");
  const L = [["It works when the groups differ only in the spurious feature.", "Waterbirds: worst group 73.1 against 67.9 for EIIL; the pre-registered rule is met.", true],
    ["The variance criterion also groups label noise, and purity hides it.", "Check the shape gap, not purity: how predictive the causal feature is in each inferred group.", false],
    ["Inferring environments can be worse than not inferring them.", "At noise 0.05 every inferred split, EIIL and ours included, lost to a random split in 10/10 seeds. A random baseline belongs in every such study.", false]];
  L.forEach(([h, d, ours], i) => { const y = 1.95 + i * 1.45;
    s.addText(`0${i + 1}`, { x: X0, y, w: 0.8, h: 0.6, fontFace: MONO, fontSize: 24, bold: true, color: ours ? RUST : LIGHT, margin: 0, isTextBox: true });
    body(s, h, X0 + 0.95, y, W - 0.95, 0.5, { fontSize: 19, bold: true, color: ours ? RUST : INK }); body(s, d, X0 + 0.95, y + 0.55, W - 0.95, 0.7, { fontSize: 14, color: MID }); });
  s.addNotes(SP("Afonso", "0:25") + "Três lições. Um: inferir com segunda ordem funciona quando a única diferença entre grupos é o atributo espúrio, como no Waterbirds. Dois: o critério de variância também agrupa o ruído de etiqueta e a pureza esconde isso; a métrica certa é o gap da forma. Três: inferir ambientes pode ser pior do que não inferir: a 0.05 todas as divisões inferidas perderam para a aleatória em 10 de 10 seeds, por isso a baseline aleatória tem de estar em qualquer estudo destes.");
}
{
  const s = page("5 Lessons");
  frame(s, "22", 4, null);
  title(s, "Limits of this study, and what we would do next");
  label(s, "Limits", X0, 1.95, 4);
  body(s, [{ text: "Two datasets, two inferred environments.", options: { bullet: true, breakLine: true } }, { text: "Last-layer gradients of a frozen reference model only.", options: { bullet: true, breakLine: true } },
    { text: "Colored MNIST: Fishr's λ kept at the paper's value on every split.", options: { bullet: true, breakLine: true } }, { text: "Failure diagnostic run on Colored MNIST only.", options: { bullet: true } }], X0, 2.3, 5.2, 2.6, { fontSize: 14, paraSpaceAfter: 8 });
  label(s, "Next", 7.05, 1.95, 4, RUST);
  body(s, [{ text: "Remove label noise from the criterion: infer the split within each class.", options: { bullet: true, breakLine: true } }, { text: "Rescale λ to the size of the inferred groups.", options: { bullet: true, breakLine: true } },
    { text: "More than two environments; full DomainBed.", options: { bullet: true } }], 7.05, 2.3, XR - 7.05, 2.6, { fontSize: 14, paraSpaceAfter: 8 });
  s.addNotes(SP("Diogo", "0:15") + "Limites: dois datasets, dois ambientes, só a última camada, λ do artigo no Colored MNIST e o diagnóstico só no Colored MNIST. A seguir: tirar o ruído de etiqueta do critério, inferindo dentro de cada classe; reescalar o λ ao tamanho dos grupos; mais ambientes e DomainBed.");
}
{
  const s = page("5 Lessons");
  frame(s, "23", 4, null);
  s.addText("Fishr-EI meets the pre-registered rule on Waterbirds and fails on Colored MNIST: its variance criterion also groups flipped labels, so it works where there is no label noise.",
    { x: X0, y: 1.6, w: W - 0.5, h: 2.6, fontSize: 28, bold: true, color: INK, margin: 0, valign: "top", isTextBox: true, charSpacing: -0.5 });
  s.addShape(pres.shapes.LINE, { x: X0, y: 4.55, w: 2.2, h: 0, line: { color: RUST, width: 2 } });
  body(s, "Thank you. Questions?", X0, 4.8, 6, 0.6, { fontSize: 24, bold: true, color: RUST });
  body(s, "Code, notebook and raw results: github.com/diogoamaral31/taac-fishr-ei", X0, 5.6, 9, 0.4, { fontSize: 13, color: MID });
  s.addNotes(SP("Afonso", "0:05") + "Mensagem final e passar às perguntas.");
}

// ====================================================================== annexes (8)
pres.addSection({ title: "Annexes" });
function annex(num, sec, t, src) { const s = page("Annexes"); frame(s, num, null, src, "Appendix · " + num + " · " + sec); title(s, t, { size: 28 }); return s; }
const small = (cells, o) => row(cells, Object.assign({ fontSize: 11 }, o || {}));
{ const s = page("Annexes"); s.addImage({ path: CP2 + "p-13.png", x: 0, y: 0, w: 13.333, h: 7.5 }); s.addShape(pres.shapes.RECTANGLE, { x: 11.3, y: 6.9, w: 1.0, h: 0.35, fill: { color: "FFFFFF" }, line: { color: "FFFFFF" } }); s.addText("A1", { x: 11.55, y: 7.0, w: 0.7, h: 0.28, fontFace: MONO, fontSize: 10, color: LIGHT, align: "right", margin: 0, isTextBox: true }); s.addNotes("Anexo A1 (Miguel): reprodução completa, treino, teste e teste a cinzento."); }
{
  const s = annex("A2", "Literature", "Inferring environments: the wider literature", "Each claim checked in the paper and the official repository.");
  const t = [hdr(["Method", "Env. labels", "Needs", "Signal", "Known weak spot", "Code vs paper"]),
    small(["EIIL (ICML'21)", "no", "reference ERM", "IRMv1, 1st order", "fails at θ_y < 0.1 (Fig. 4)", "λ 191 257 vs 91 257 in IRM; threshold 0.5, not Bernoulli"]),
    small(["JTT (ICML'21)", "no", "group labels on validation", "ERM errors", "tuned on average val. acc.: WGA 86.7 → 62.5", "upsampling is λ_up + 1"]),
    small(["LfF (NeurIPS'20)", "no", "biased model (GCE)", "per-example loss", "noisy labels also have high loss", "validation split is the test set"]),
    small(["ZIN (NeurIPS'22)", "no", "auxiliary variable Z", "learned partition", "Thm. 1: no guarantee without extra information", "16 hidden units instead of 32"]),
    small(["Deep CORAL (ECCV-W'16)", "yes", "domain labels", "feature covariance, 2nd order", "marginal, ignores the label", "DomainBed: d² instead of 4d²"]),
    small(["Fishr (ICML'22)", "yes", "environment labels", "gradient variance, 2nd order", "'may be inferred', never tested", "missing comma in argparse"]),
    small(["Fishr-EI (ours)", "no", "reference ERM", "gradient 2nd moment", "groups label noise (slides 17-18)", "shared/fishr_ei.py"], { color: RUST, bold: true })];
  s.addTable(t, { x: X0, y: 1.95, w: W, colW: [1.85, 0.9, 1.6, 1.75, 2.6, 2.37], rowH: 0.5, fontFace: "Arial", valign: "middle" });
  s.addNotes("Anexo A2 (Afonso). O ZIN não diz que o Fishr-EI falha, só que sem informação extra não há garantia.");
}
{
  const s = annex("A3", "Derivations", "Fishr-EI: the inference objective", "shared/fishr_ei.py (docstring); independent verifier: brute force matches the global optimum in 239/240 cases.");
  const px = [[1222, 161], [1304, 161], [2286, 103], [2598, 104], [1966, 165], [2937, 104]]; const sc = W / 2937; let yy = 1.95;
  px.forEach(([pw, ph], k) => { s.addImage({ path: F + `eq_a3_${k}.png`, x: X0, y: yy, w: pw * sc, h: ph * sc }); yy += ph * sc + 0.3; });
  s.addNotes("Anexo A3 (Afonso): definição, igualdade D(q), tudo num grupo dá zero, convexidade, subida monótona, decomposição.");
}
{
  const s = annex("A4", "Waterbirds controls", "Waterbirds controls: schedule and penalty", "results/controls/waterbirds_lambda0_effect.csv; ERM stopped at step 300 from results/raw/waterbirds.csv.");
  const t = [hdr(["Split", "λ = 0", "with penalty", "effect", "seeds", "p adjusted"]), row(["random", "61.7", "66.7", "+5.0", "10/10", "0.0098"]), row(["ERM errors", "66.6", "66.6", "+0.0", "5/10", "1.0"]),
    row(["EIIL", "64.9", "67.9", "+3.0", "9/10", "0.098"]), row(["Fishr-EI", "69.1", "73.1", "+4.0", "10/10", "0.0098"], OURS)];
  s.addTable(t, { x: X0, y: 1.95, w: 8.5, colW: [1.8, 1.2, 1.5, 1.2, 1.2, 1.6], rowH: 0.42, fontFace: "Arial" });
  body(s, "ERM stopped at step 300 (same schedule as Fishr, no penalty): 49.5% worst group. The schedule does not explain the gain.", X0, 4.3, 8.5, 0.8, { fontSize: 13 });
  s.addNotes("Anexo A4 (Diogo). Worst-group de teste (%), 10 seeds.");
}
{
  const s = annex("A5", "Secondary comparisons", "Gap closed and secondary comparisons", "results/stats_secondary_A6.csv (Holm within each dataset's secondary family), results/final_table_*.csv");
  body(s, [{ text: "Gap closed: ", options: { bold: true } }, { text: "G = (acc_split − acc_random) / (acc_true − acc_random). On Waterbirds G = 2.23 for Fishr-EI, but true − random is only 2.9 points and the 'true' environments are our own rule, so G is not read as 'better than the ceiling'.", options: { breakLine: true } },
    { text: "Secondary family: ", options: { bold: true } }, { text: "all other pairwise comparisons, with their own Holm correction; exploratory." }], X0, 1.95, W, 1.4, { fontSize: 13 });
  const t6 = [hdr(["Secondary comparison", "difference", "p Holm"]), row(["Waterbirds: Fishr-EI vs true envs", "+3.5", "0.082"], { fontSize: 12 }), row(["Waterbirds: Fishr-EI vs random", "+6.4", "0.037"], { fontSize: 12 }),
    row(["Waterbirds: true vs random", "+2.9", "0.041"], { fontSize: 12 }), row(["Colored MNIST 0.05: random vs Fishr-EI", "+16.3", "0.047"], { fontSize: 12 }), row(["Colored MNIST 0.25: Fishr-EI vs random", "+39.3", "0.047"], { fontSize: 12 })];
  s.addTable(t6, { x: X0, y: 3.55, w: 8.5, colW: [5, 1.5, 2], rowH: 0.38, fontFace: "Arial" });
  s.addNotes("Anexo A5 (Miguel e Diogo).");
}
{
  const s = annex("A6", "Hyperparameters", "How the inference was tuned", "results/cmnist/inference_hparams.json, waterbirds/selected_hparams.json, waterbirds/README.md");
  body(s, [{ text: "Colored MNIST: ", options: { bold: true } }, { text: "validation = 10% of training data, seeds 100 to 102, worst-group validation accuracy. Test data and true environments never enter.", options: { breakLine: true } },
    { text: "Waterbirds: ", options: { bold: true } }, { text: "official validation set, mean over 10 seeds; per split λ ∈ {10², …, 10⁶}, ℓ2 ∈ {10⁻³, 10⁻², 10⁻¹} (Fishr-EI: λ = 10⁴, ℓ2 = 10⁻²).", options: { breakLine: true } },
    { text: "EIIL: ", options: { bold: true } }, { text: "Colored MNIST 10 000 steps at noise 0.05, 1 000 at 0.10 and 0.25; Waterbirds 10 000 steps; lr 1e-3.", options: { breakLine: true } },
    { text: "Fishr-EI: ", options: { bold: true } }, { text: "no inference hyperparameters (alternating ascent, 20 restarts, converges in under 10 steps; n_steps = 100 is only a cap).", options: { breakLine: true } },
    { text: "Fishr: ", options: { bold: true } }, { text: "Colored MNIST: the paper's values on every split (λ ≈ 9×10⁴, warm-up 190 steps, 501 steps)." }], X0, 1.95, W, 3, { fontSize: 15, paraSpaceAfter: 10 });
  s.addNotes("Anexo A6 (Miguel). Atenção: o cmnist/README.md ainda descreve uma grelha de afinação do Fishr-EI que já não se aplica.");
}
{
  const s = annex("A7", "Code vs paper", "Paper versus code: what changes comparisons", "Checked in the official repositories.");
  const it = ["EIIL's IRM penalty is 191 257 in its script; the original IRM and the Fishr repository use 91 257.", "EIIL thresholds q at 0.5; the paper samples from a Bernoulli.",
    "Fishr's Colored MNIST script misses a comma in argparse: the off-diagonal and not-centred variants never run as written.", "Fishr's Colored MNIST penalty is not divided by the number of environments; the paper's v_e uses 1/(n − 1), the code 1/n.",
    "We reimplemented Fishr with closed-form per-example gradients, equal to BackPACK's to 3·10⁻⁸."];
  body(s, it.map((t, i) => ({ text: t, options: Object.assign({ bullet: true }, i < it.length - 1 ? { breakLine: true } : {}) })), X0, 1.95, W, 3.5, { fontSize: 15, paraSpaceAfter: 10 });
  s.addNotes("Anexo A7 (Afonso).");
}
{
  const s = annex("A8", "Failure diagnostic", "The diagnostic in numbers", "cmnist/diag_sweep.py, results/cmnist/diag_sweep.csv: each row stores seed, commit, reference hash, hyperparameters, GPU and command.");
  const t = [hdr(["Split", "test 0.05", "test 0.25", "shape gap (0.05 / 0.25)", "train < 0.6 (0.05 / 0.25)"]), row(["true", "90.6", "69.8", "0.00 / 0.00", "0 / 0"]), row(["ideal colour split", "89.2", "59.1", "0.00 / 0.00", "0 / 2"]),
    row(["EIIL", "41.2", "61.1", "0.64 / 0.09", "1 / 1"]), row(["Fishr-EI", "57.4", "57.4", "0.32 / 0.32", "10 / 10"], OURS)];
  s.addTable(t, { x: X0, y: 1.95, w: 9.5, colW: [2.3, 1.4, 1.4, 2.2, 2.2], rowH: 0.42, fontFace: "Arial" });
  body(s, "Second machine. Differences from the main grid: Fishr-EI at 0.25 gives 57.4 here against 52.0; EIIL at 0.25 used 10 000 inference steps here against 1 000, so it is a different split; Fishr-EI collapses in 10/10 seeds at 0.05 here against 9/10. Results slides always use the main grid; this sweep only explains the mechanism.", X0, 4.3, 9.5, 1.3, { fontSize: 13 });
  s.addNotes("Anexo A8 (Afonso).");
}

(async () => { const out = "/home/claude/deck/TAAC_final_FishrEI_v2.pptx"; await pres.writeFile({ fileName: out }); await applyTheme(out, THEME); console.log("written", out, pres.slides.length, "pages"); })();
