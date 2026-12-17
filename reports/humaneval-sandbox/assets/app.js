/* Renders the data-driven parts of the report from window.RESULTS
   (data/results.js, loaded with a <script> tag so file:// works). */
(function () {
  "use strict";

  var LABELS = {
    SCAN: "b-scan",
    READ: "b-read",
    MEASURED: "b-measured",
    "NOT VERIFIED": "b-nv"
  };

  function esc(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function badges(label, refs) {
    var cls = LABELS[label] || "b-read";
    var list = (refs || []).length ? refs : [null];
    return list
      .map(function (ref) {
        var text = ref ? label + " \u00b7 " + ref : label;
        var href = ref ? "appendix-code-map.html#" + ref : "index.html#legend";
        return (
          '<a class="badge ' + cls + '" href="' + href + '" title="Evidence: ' +
          esc(label) + (ref ? " " + esc(ref) : "") + '">' + esc(text) + "</a>"
        );
      })
      .join("");
  }

  function pill(kind, text) {
    return '<span class="pill ' + esc(kind) + '">' + esc(text) + "</span>";
  }

  function renderEvidence(view, el) {
    var html = view.evidence
      .map(function (e) {
        return (
          '<section class="group"><h3>' + esc(e.title) + "</h3>" +
          '<dl class="facts"><dt>What we ran</dt><dd>' + esc(e.ran) + "</dd>" +
          "<dt>What happened</dt><dd>" + esc(e.result) + badges(e.label, e.refs) + "</dd>" +
          "<dt>What it shows</dt><dd>" + esc(e.meaning) + "</dd></dl></section>"
        );
      })
      .join("");
    el.innerHTML = html;
  }

  function renderVerification(view, el) {
    var rows = view.verification
      .map(function (r) {
        return (
          "<tr><th scope=\"row\">" + esc(r.control) + "</th>" +
          "<td>" + esc(r.input) + "</td>" +
          "<td>" + esc(r.old) + badges(r.old_label, r.old_refs) + "</td>" +
          "<td>" + esc(r.new) + badges(r.new_label, r.new_refs) + "</td>" +
          "<td>" + esc(r.target) + "</td>" +
          "<td>" + pill(r.met, r.met_text) + "</td></tr>"
        );
      })
      .join("");
    el.innerHTML =
      '<div class="table-wrap"><table><caption class="section-no">' +
      "Old harness versus new harness, measured on the same inputs</caption>" +
      "<thead><tr><th scope=\"col\">Control</th><th scope=\"col\">Input</th>" +
      "<th scope=\"col\">Old harness</th><th scope=\"col\">New harness</th>" +
      "<th scope=\"col\">Target</th><th scope=\"col\">Result</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>";
  }

  /* Horizontal bar chart as inline SVG. bars: [{label, value, colour, text}] */
  function barChart(title, bars, max, unit) {
    var rowH = 34, left = 210, width = 640, top = 30;
    var h = top + bars.length * rowH + 10;
    var inner = width - left - 70;
    var parts = [
      '<svg viewBox="0 0 ' + width + " " + h + '" role="img" aria-label="' + esc(title) + '">',
      "<title>" + esc(title) + "</title>",
      '<text x="0" y="18" font-size="14" font-weight="700" fill="#1b1f24">' + esc(title) + "</text>"
    ];
    bars.forEach(function (b, i) {
      var y = top + i * rowH;
      var w = max > 0 ? Math.max(2, (b.value / max) * inner) : 2;
      parts.push(
        '<text x="0" y="' + (y + 20) + '" font-size="13" fill="#1b1f24">' + esc(b.label) + "</text>",
        '<rect x="' + left + '" y="' + (y + 6) + '" width="' + w.toFixed(1) +
          '" height="20" rx="3" fill="' + b.colour + '"></rect>',
        '<text x="' + (left + w + 6).toFixed(1) + '" y="' + (y + 21) +
          '" font-size="13" fill="#1b1f24">' + esc(b.text || b.value + (unit || "")) + "</text>"
      );
    });
    parts.push("</svg>");
    return parts.join("");
  }

  function renderCharts(view, el) {
    var c = view.charts;
    var old = "#8a4b00", neu = "#1d6b3a";
    var html = "";
    html += '<div class="chart">' + barChart(
      "Positive control: correct reference solutions scored (higher is right)",
      [
        { label: "Old harness", value: c.positive.old, colour: old, text: c.positive.old.toFixed(1) + "%" },
        { label: "New harness", value: c.positive.new, colour: neu, text: c.positive.new.toFixed(1) + "%" }
      ], 100) + "</div>";
    html += '<div class="chart">' + barChart(
      "Negative control: answers that do nothing scored (lower is right)",
      [
        { label: "Old harness", value: c.negative.old, colour: old, text: c.negative.old.toFixed(1) + "%" },
        { label: "New harness", value: c.negative.new, colour: neu, text: c.negative.new.toFixed(1) + "%" }
      ], 100) + "</div>";
    var maxCost = Math.max.apply(null, c.cost.map(function (b) { return b.value; }));
    html += '<div class="chart">' + barChart(
      "Cost: seconds per task at " + c.cost_n + " attempts (lower is faster)",
      c.cost.map(function (b, i) {
        return { label: b.label, value: b.value, colour: i === 0 ? old : neu, text: b.value.toFixed(3) + " s" };
      }), maxCost) + "</div>";
    el.innerHTML = html;
  }

  function run() {
    var R = window.RESULTS;
    var targets = {
      evidence: document.getElementById("evidence-cards"),
      verification: document.getElementById("verification-table"),
      charts: document.getElementById("charts")
    };
    if (!R || !R.view) {
      Object.keys(targets).forEach(function (k) {
        if (targets[k]) {
          targets[k].textContent =
            "The measured data did not load. See the appendix for how to regenerate it.";
        }
      });
      return;
    }
    if (targets.evidence) renderEvidence(R.view, targets.evidence);
    if (targets.verification) renderVerification(R.view, targets.verification);
    if (targets.charts) renderCharts(R.view, targets.charts);
    var stamp = document.getElementById("data-stamp");
    if (stamp) {
      stamp.textContent =
        "Data generated " + R.meta.generated_at + " on " + R.meta.platform +
        ", Python " + R.meta.python + ".";
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
