(() => {
  "use strict";

  const Scheduler = window.Scheduler;
  const PALETTE = ["#2563eb", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16"];
  const MAX_PROCESSES = 6;
  const MIN_PROCESSES = 3;

  const state = {
    cases: [],
    currentCase: null,
    lastInput: null,
    lastResult: null,
    compareRows: null,
  };

  const els = {};
  let toastTimer = null;

  const $ = (id) => document.getElementById(id);

  function cacheElements() {
    [
      "caseSelect",
      "caseCategory",
      "caseId",
      "caseName",
      "caseDesc",
      "caseFocus",
      "algorithmSelect",
      "quantumField",
      "quantumInput",
      "runBtn",
      "resetBtn",
      "processBody",
      "processCount",
      "addBtn",
      "saveInputBtn",
      "saveResultBtn",
      "resultEmpty",
      "resultContent",
      "resultHeading",
      "summaryGrid",
      "resultMeta",
      "resultAlgorithm",
      "legend",
      "gantt",
      "segmentList",
      "segmentTable",
      "metricsTable",
      "compareQ1",
      "compareQ2",
      "compareBtn",
      "compareEmpty",
      "compareContent",
      "avgWaitBars",
      "maxWaitBars",
      "compareSummaryTable",
      "comparePerProcessTable",
      "compareInsight",
      "toast",
    ].forEach((id) => {
      els[id] = $(id);
    });
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[char];
    });
  }

  function formatNumber(value, digits = 2) {
    if (!Number.isFinite(Number(value))) {
      return "—";
    }
    const factor = 10 ** digits;
    const rounded = Math.round((Number(value) + Number.EPSILON) * factor) / factor;
    return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(digits);
  }

  function formatPercent(value) {
    return formatNumber(Number(value) * 100, 1);
  }

  function parseNumberInput(value) {
    const text = String(value).trim();
    return text === "" ? NaN : Number(text);
  }

  function showToast(message, tone = "") {
    if (!els.toast) {
      return;
    }
    els.toast.textContent = message;
    els.toast.className = "toast show";
    if (tone) {
      els.toast.classList.add(tone);
    }
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => {
      els.toast.className = "toast";
    }, 3200);
  }

  function populateSelects() {
    els.caseSelect.innerHTML = state.cases
      .map(
        (item) =>
          `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name)} · ${escapeHtml(item.category)}</option>`
      )
      .join("");
    els.algorithmSelect.innerHTML = Scheduler.ALGORITHMS.map(
      (algorithm) =>
        `<option value="${algorithm}">${escapeHtml(Scheduler.ALGORITHM_LABELS[algorithm])}</option>`
    ).join("");
  }

  function updateQuantumState() {
    const isRR = els.algorithmSelect.value === "RR";
    els.quantumInput.disabled = !isRR;
    els.quantumField.classList.toggle("is-disabled", !isRR);
  }

  function buildProcessRow(process, index) {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td class="row-index">${index}</td>
      <td><input class="process-id" type="text" value="${escapeHtml(process.id)}" aria-label="进程名" /></td>
      <td><input class="arrival-input" type="number" min="0" step="1" value="${escapeHtml(process.arrival)}" aria-label="到达时间" /></td>
      <td><input class="burst-input" type="number" min="1" step="1" value="${escapeHtml(process.burst)}" aria-label="执行时间" /></td>
      <td><button class="remove-btn" type="button" title="删除该进程" aria-label="删除该进程">×</button></td>
    `;
    return row;
  }

  function renderProcessRows(processes) {
    els.processBody.replaceChildren();
    processes.forEach((process, index) => {
      els.processBody.appendChild(buildProcessRow(process, index + 1));
    });
    updateProcessMeta();
  }

  function updateProcessMeta() {
    const rows = Array.from(els.processBody.children);
    rows.forEach((row, index) => {
      const indexCell = row.querySelector(".row-index");
      if (indexCell) {
        indexCell.textContent = String(index + 1);
      }
      const removeButton = row.querySelector(".remove-btn");
      if (removeButton) {
        removeButton.disabled = rows.length <= MIN_PROCESSES;
      }
    });
    els.processCount.textContent = `${rows.length} / ${MAX_PROCESSES}`;
    els.addBtn.disabled = rows.length >= MAX_PROCESSES;
  }

  function readProcesses() {
    return Array.from(els.processBody.children).map((row) => ({
      id: row.querySelector(".process-id").value.trim(),
      arrival: parseNumberInput(row.querySelector(".arrival-input").value),
      burst: parseNumberInput(row.querySelector(".burst-input").value),
    }));
  }

  function nextProcessId() {
    const ids = new Set(
      Array.from(els.processBody.children).map((row) => row.querySelector(".process-id").value.trim())
    );
    let number = 1;
    while (ids.has(`P${number}`)) {
      number += 1;
    }
    return `P${number}`;
  }

  function clearResult(message) {
    state.lastResult = null;
    state.lastInput = null;
    els.resultContent.hidden = true;
    els.resultEmpty.hidden = false;
    if (message) {
      const strong = els.resultEmpty.querySelector("strong");
      const paragraph = els.resultEmpty.querySelector("p");
      if (strong) {
        strong.textContent = "等待运行";
      }
      if (paragraph) {
        paragraph.textContent = message;
      }
    }
  }

  function clearCompare(message) {
    state.compareRows = null;
    els.compareContent.hidden = true;
    els.compareEmpty.hidden = false;
    if (message) {
      const paragraph = els.compareEmpty.querySelector("p");
      if (paragraph) {
        paragraph.textContent = message;
      }
    }
  }

  function invalidateResults() {
    if (state.lastResult || els.resultContent.hidden === false) {
      clearResult("输入或参数已修改，点击“运行调度”重新计算结果。");
    }
    if (state.compareRows || els.compareContent.hidden === false) {
      clearCompare("进程表已修改，点击“生成对比”重新比较四种方案。");
    }
  }

  function loadCase(caseId, options = {}) {
    const { autorun = true, resetAlgorithm = false } = options;
    const item = state.cases.find((entry) => entry.id === caseId) || state.cases[0];
    if (!item) {
      return;
    }
    state.currentCase = item;
    els.caseSelect.value = item.id;
    els.caseCategory.textContent = item.category;
    els.caseId.textContent = item.id;
    els.caseName.textContent = item.name;
    els.caseDesc.textContent = item.description;
    els.caseFocus.textContent = `观察重点：${item.focus}`;

    renderProcessRows(item.processes);
    els.compareQ1.value = item.rrQuanta[0];
    els.compareQ2.value = item.rrQuanta[1];
    els.quantumInput.value = item.rrQuanta[0];
    if (resetAlgorithm) {
      els.algorithmSelect.value = "FCFS";
    }
    updateQuantumState();
    clearCompare();
    if (autorun) {
      runScheduling(true);
    } else {
      clearResult("案例已加载，点击“运行调度”查看结果。");
    }
  }

  function algorithmDisplay(result) {
    const label = Scheduler.ALGORITHM_LABELS[result.algorithm] || result.algorithm;
    return result.algorithm === "RR" ? `${label} · q=${result.quantum}` : label;
  }

  function processColor(result, pid) {
    const index = result.processes.findIndex((process) => process.id === pid);
    return index >= 0 ? PALETTE[index % PALETTE.length] : PALETTE[0];
  }

  function renderSummary(result) {
    const cards = [
      {
        label: "平均等待时间",
        value: formatNumber(result.summary.averageWaiting),
        unit: "时间单位",
        accent: true,
      },
      {
        label: "最大等待时间",
        value: formatNumber(result.summary.maxWaiting),
        unit: "时间单位",
      },
      {
        label: "平均响应时间",
        value: formatNumber(result.summary.averageResponse),
        unit: "时间单位",
      },
      {
        label: "平均周转时间",
        value: formatNumber(result.summary.averageTurnaround),
        unit: "时间单位",
      },
      {
        label: "CPU 利用率",
        value: formatPercent(result.summary.cpuUtilization),
        unit: "%",
      },
      {
        label: "时间轨迹片段",
        value: String(result.summary.dispatchCount),
        unit: "段",
      },
    ];

    els.summaryGrid.innerHTML = cards
      .map(
        (card) => `
          <article class="summary-card${card.accent ? " accent" : ""}">
            <span class="label">${escapeHtml(card.label)}</span>
            <span class="value">${escapeHtml(card.value)}<span class="unit">${escapeHtml(card.unit)}</span></span>
          </article>
        `
      )
      .join("");
  }

  function renderGantt(result) {
    const total = result.summary.totalTime || 1;
    const hasIdle = result.segments.some((segment) => segment.idle);
    const legendItems = result.processes
      .map(
        (process) => `
          <span class="legend-item">
            <span class="legend-swatch" style="background:${processColor(result, process.id)}"></span>
            ${escapeHtml(process.id)} · 执行 ${escapeHtml(process.burst)}
          </span>
        `
      )
      .join("");
    els.legend.innerHTML =
      legendItems +
      (hasIdle
        ? `<span class="legend-item"><span class="legend-swatch idle"></span>CPU 空闲</span>`
        : "");

    els.gantt.innerHTML = result.segments
      .map((segment) => {
        const width = ((segment.end - segment.start) / total) * 100;
        const left = (segment.start / total) * 100;
        const label = segment.idle ? "空闲" : segment.pid;
        const color = segment.idle ? "" : processColor(result, segment.pid);
        const compact = width < 5.3;
        return `
          <div
            class="gantt-segment${segment.idle ? " idle" : ""}${compact ? " compact-label" : ""}"
            style="left:${left}%;width:${width}%;${color ? `background:${color};` : ""}"
            title="${escapeHtml(label === "空闲" ? "CPU 空闲" : segment.pid)} ${segment.start}–${segment.end}"
          >${escapeHtml(label)}</div>
        `;
      })
      .join("");

    els.segmentList.innerHTML = result.segments
      .map((segment) => {
        const label = segment.idle ? "空闲" : segment.pid;
        const color = segment.idle ? "#cbd5e1" : processColor(result, segment.pid);
        return `
          <span class="segment-chip${segment.idle ? " idle" : ""}">
            <span class="chip-dot" style="background:${color}"></span>
            ${escapeHtml(label)} ${segment.start}–${segment.end}
          </span>
        `;
      })
      .join("");

    const rows = result.segments
      .map(
        (segment, index) => `
          <tr>
            <td>${index + 1}</td>
            <td>${escapeHtml(segment.idle ? "CPU 空闲" : segment.pid)}</td>
            <td>${segment.start}</td>
            <td>${segment.end}</td>
            <td>${segment.end - segment.start}</td>
          </tr>
        `
      )
      .join("");
    els.segmentTable.innerHTML = `
      <thead><tr><th>#</th><th>进程</th><th>开始</th><th>结束</th><th>时长</th></tr></thead>
      <tbody>${rows}</tbody>
    `;
  }

  function renderMetrics(result) {
    const rows = result.processes
      .map(
        (process) => `
          <tr>
            <td>${escapeHtml(process.id)}</td>
            <td>${process.arrival}</td>
            <td>${process.burst}</td>
            <td>${process.firstStart}</td>
            <td>${process.completion}</td>
            <td>${process.response}</td>
            <td>${process.turnaround}</td>
            <td class="waiting-cell">${process.waiting}</td>
          </tr>
        `
      )
      .join("");
    els.metricsTable.innerHTML = `
      <thead>
        <tr>
          <th>进程</th><th>到达</th><th>执行</th><th>首次运行</th>
          <th>完成</th><th>响应</th><th>周转</th><th>等待</th>
        </tr>
      </thead>
      <tbody>${rows}</tbody>
    `;
  }

  function renderResult(result) {
    els.resultContent.hidden = false;
    els.resultEmpty.hidden = true;
    els.resultHeading.textContent = `当前案例：${state.currentCase.name} · ${result.processes.length} 个进程`;
    els.resultMeta.textContent = `${state.currentCase.name} · ${result.processes.length} 个进程 · 总时长 ${result.summary.totalTime}`;
    els.resultAlgorithm.textContent = algorithmDisplay(result);
    renderSummary(result);
    renderGantt(result);
    renderMetrics(result);
  }

  function runScheduling(silent = false) {
    try {
      const input = readProcesses();
      const algorithm = els.algorithmSelect.value;
      const quantum = algorithm === "RR" ? parseNumberInput(els.quantumInput.value) : undefined;
      const result = Scheduler.simulate(input, algorithm, quantum, {
        min: MIN_PROCESSES,
        max: MAX_PROCESSES,
      });
      state.lastInput = input;
      state.lastResult = result;
      renderResult(result);
      if (!silent) {
        showToast(`已计算 ${algorithmDisplay(result)}`, "success");
      }
    } catch (error) {
      clearResult(`无法运行：${error.message}`);
      showToast(error.message || "运行失败", "error");
    }
  }

  function bestRowBy(rows, summaryKey) {
    return rows.reduce((best, row) => {
      return row.result.summary[summaryKey] < best.result.summary[summaryKey] ? row : best;
    }, rows[0]);
  }

  function renderBars(container, rows, summaryKey, bestRow) {
    const values = rows.map((row) => row.result.summary[summaryKey]);
    const maxValue = Math.max(...values, 0) || 1;
    container.innerHTML = rows
      .map((row) => {
        const value = row.result.summary[summaryKey];
        return `
          <div class="bar-row${row.label === bestRow.label ? " is-best" : ""}">
            <span class="bar-label" title="${escapeHtml(row.label)}">${escapeHtml(row.label)}</span>
            <div class="bar-track"><div class="bar-fill" style="width:${(value / maxValue) * 100}%"></div></div>
            <span class="bar-value">${formatNumber(value)}</span>
          </div>
        `;
      })
      .join("");
  }

  function renderCompare(rows) {
    els.compareContent.hidden = false;
    els.compareEmpty.hidden = true;
    const bestAvg = bestRowBy(rows, "averageWaiting");
    const bestMax = bestRowBy(rows, "maxWaiting");

    renderBars(els.avgWaitBars, rows, "averageWaiting", bestAvg);
    renderBars(els.maxWaitBars, rows, "maxWaiting", bestMax);

    els.compareSummaryTable.innerHTML = `
      <thead>
        <tr>
          <th>方案</th><th>时间片</th><th>平均等待</th><th>最大等待</th>
          <th>平均响应</th><th>平均周转</th><th>CPU 利用率</th>
        </tr>
      </thead>
      <tbody>
        ${rows
          .map(
            (row) => `
              <tr class="${row.label === bestAvg.label ? "best-row" : ""}">
                <td>${escapeHtml(row.label)}</td>
                <td>${row.quantum === null ? "—" : row.quantum}</td>
                <td>${formatNumber(row.result.summary.averageWaiting)}</td>
                <td>${formatNumber(row.result.summary.maxWaiting)}</td>
                <td>${formatNumber(row.result.summary.averageResponse)}</td>
                <td>${formatNumber(row.result.summary.averageTurnaround)}</td>
                <td>${formatPercent(row.result.summary.cpuUtilization)}%</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    `;

    const processIds = rows[0].result.processes.map((process) => process.id);
    const perProcessRows = processIds
      .map((pid) => {
        const waits = rows.map((row) => {
          const process = row.result.processes.find((item) => item.id === pid);
          return process ? process.waiting : null;
        });
        const minimum = Math.min(...waits.filter((value) => value !== null));
        return `
          <tr>
            <td>${escapeHtml(pid)}</td>
            ${waits
              .map(
                (value) =>
                  `<td class="${value === minimum ? "best-cell" : ""}">${value === null ? "—" : value}</td>`
              )
              .join("")}
          </tr>
        `;
      })
      .join("");
    els.comparePerProcessTable.innerHTML = `
      <thead>
        <tr><th>进程</th>${rows.map((row) => `<th>${escapeHtml(row.label)}</th>`).join("")}</tr>
      </thead>
      <tbody>${perProcessRows}</tbody>
    `;

    const worse = [];
    for (const process of rows[0].result.processes) {
      const bestValue = bestAvg.result.processes.find((item) => item.id === process.id).waiting;
      const otherValues = rows
        .filter((row) => row.label !== bestAvg.label)
        .map((row) => row.result.processes.find((item) => item.id === process.id).waiting);
      const otherMinimum = Math.min(...otherValues);
      if (bestValue > otherMinimum) {
        worse.push({ id: process.id, bestValue, otherMinimum });
      }
    }

    if (worse.length > 0) {
      const details = worse
        .slice(0, 4)
        .map(
          (item) =>
            `<strong>${escapeHtml(item.id)}</strong> 在平均等待最优方案中的等待时间为 ${item.bestValue}，高于其他方案中的最小值 ${item.otherMinimum}`
        )
        .join("；");
      els.compareInsight.innerHTML = `
        平均等待时间最低的是 <strong>${escapeHtml(bestAvg.label)}</strong>（${formatNumber(
          bestAvg.result.summary.averageWaiting
        )}）。但 ${details}。因此，<strong>平均等待更短并不等于每个进程都更好</strong>；判断服务好坏还需要看最大等待和逐进程等待。该结论只对当前输入成立，有限案例不能证明某算法普遍最优。
      `;
    } else {
      els.compareInsight.innerHTML = `
        在当前离线输入下，<strong>${escapeHtml(
          bestAvg.label
        )}</strong> 的平均等待最低，并且每个进程的等待时间都不高于其他方案。但这只是这一个案例的证据：<strong>平均值与逐进程指标仍需同时观察，有限案例不能证明普遍最优</strong>。
      `;
    }
  }

  function parseQuantum(value, label) {
    const quantum = parseNumberInput(value);
    if (!Number.isInteger(quantum) || quantum <= 0) {
      throw new Error(`${label}必须是正整数`);
    }
    return quantum;
  }

  function runCompare() {
    try {
      const input = readProcesses();
      Scheduler.validateProcesses(input, { min: MIN_PROCESSES, max: MAX_PROCESSES });
      const q1 = parseQuantum(els.compareQ1.value, "RR 时间片 1");
      const q2 = parseQuantum(els.compareQ2.value, "RR 时间片 2");
      if (q1 === q2) {
        throw new Error("两个 RR 时间片请取不同值，才能形成有效对照");
      }
      const rows = [
        {
          label: "FCFS",
          quantum: null,
          result: Scheduler.simulate(input, "FCFS", undefined, {
            min: MIN_PROCESSES,
            max: MAX_PROCESSES,
          }),
        },
        {
          label: "SJF",
          quantum: null,
          result: Scheduler.simulate(input, "SJF", undefined, {
            min: MIN_PROCESSES,
            max: MAX_PROCESSES,
          }),
        },
        {
          label: `RR(q=${q1})`,
          quantum: q1,
          result: Scheduler.simulate(input, "RR", q1, {
            min: MIN_PROCESSES,
            max: MAX_PROCESSES,
          }),
        },
        {
          label: `RR(q=${q2})`,
          quantum: q2,
          result: Scheduler.simulate(input, "RR", q2, {
            min: MIN_PROCESSES,
            max: MAX_PROCESSES,
          }),
        },
      ];
      state.compareRows = rows;
      renderCompare(rows);
      showToast("已生成四种方案的同输入对比", "success");
    } catch (error) {
      clearCompare("生成对比失败，请检查进程表与时间片。");
      showToast(error.message || "生成对比失败", "error");
    }
  }

  function timestampForFile() {
    const now = new Date();
    const pad = (value) => String(value).padStart(2, "0");
    return `${now.getFullYear()}${pad(now.getMonth() + 1)}${pad(now.getDate())}-${pad(
      now.getHours()
    )}${pad(now.getMinutes())}${pad(now.getSeconds())}`;
  }

  function downloadJson(filename, data) {
    const blob = new Blob([JSON.stringify(data, null, 2) + "\n"], {
      type: "application/json;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function saveInput() {
    const processes = readProcesses();
    const data = {
      exportedAt: new Date().toISOString(),
      caseId: state.currentCase ? state.currentCase.id : null,
      caseName: state.currentCase ? state.currentCase.name : null,
      algorithm: els.algorithmSelect.value,
      quantum:
        els.algorithmSelect.value === "RR" ? parseNumberInput(els.quantumInput.value) : null,
      processes,
    };
    downloadJson(`scheduling-input-${timestampForFile()}.json`, data);
    showToast("输入已保存为 JSON 文件", "success");
  }

  function saveResult() {
    if (!state.lastResult) {
      showToast("请先运行一次调度，再保存结果", "error");
      return;
    }
    const data = {
      exportedAt: new Date().toISOString(),
      caseId: state.currentCase ? state.currentCase.id : null,
      caseName: state.currentCase ? state.currentCase.name : null,
      input: state.lastInput,
      result: state.lastResult,
    };
    downloadJson(`scheduling-result-${timestampForFile()}.json`, data);
    showToast("结果已保存为 JSON 文件", "success");
  }

  function addProcess() {
    if (els.processBody.children.length >= MAX_PROCESSES) {
      showToast(`每例最多 ${MAX_PROCESSES} 个进程`, "error");
      return;
    }
    const row = buildProcessRow(
      { id: nextProcessId(), arrival: 0, burst: 1 },
      els.processBody.children.length + 1
    );
    els.processBody.appendChild(row);
    updateProcessMeta();
    invalidateResults();
    const idInput = row.querySelector(".process-id");
    idInput.focus();
    idInput.select();
  }

  function removeProcess(button) {
    if (els.processBody.children.length <= MIN_PROCESSES) {
      showToast(`每例至少 ${MIN_PROCESSES} 个进程`, "error");
      return;
    }
    const row = button.closest("tr");
    if (row) {
      row.remove();
    }
    updateProcessMeta();
    invalidateResults();
  }

  function bindEvents() {
    els.caseSelect.addEventListener("change", () => {
      loadCase(els.caseSelect.value, { autorun: true });
    });

    els.algorithmSelect.addEventListener("change", () => {
      updateQuantumState();
      invalidateResults();
      runScheduling(true);
    });

    els.quantumInput.addEventListener("change", () => {
      invalidateResults();
      runScheduling(true);
    });

    els.runBtn.addEventListener("click", () => runScheduling(false));

    els.resetBtn.addEventListener("click", () => {
      if (!state.currentCase) {
        return;
      }
      loadCase(state.currentCase.id, { autorun: true, resetAlgorithm: true });
      showToast("已恢复当前案例默认设置", "success");
    });

    els.processBody.addEventListener("input", invalidateResults);
    els.processBody.addEventListener("click", (event) => {
      const button = event.target.closest(".remove-btn");
      if (button) {
        removeProcess(button);
      }
    });

    els.addBtn.addEventListener("click", addProcess);
    els.saveInputBtn.addEventListener("click", saveInput);
    els.saveResultBtn.addEventListener("click", saveResult);

    els.compareQ1.addEventListener("change", () => {
      if (state.compareRows) {
        clearCompare("时间片已修改，点击“生成对比”重新比较。");
      }
    });
    els.compareQ2.addEventListener("change", () => {
      if (state.compareRows) {
        clearCompare("时间片已修改，点击“生成对比”重新比较。");
      }
    });
    els.compareBtn.addEventListener("click", runCompare);
  }

  function showLoadFailure(error) {
    const detail = error && error.message ? error.message : "未知错误";
    if (els.caseName) {
      els.caseName.textContent = "案例数据加载失败";
      els.caseDesc.textContent =
        "请通过本地 HTTP 服务打开本页面（例如在项目目录运行 python -m http.server 8000），而不是直接双击 index.html。";
      els.caseFocus.textContent = `错误信息：${detail}`;
    }
    ["runBtn", "resetBtn", "addBtn", "saveInputBtn", "saveResultBtn", "compareBtn"].forEach((id) => {
      if (els[id]) {
        els[id].disabled = true;
      }
    });
    showToast("无法加载 data/cases.json，请通过本地服务器访问", "error");
  }

  async function init() {
    cacheElements();
    if (!Scheduler) {
      showToast("调度内核 scheduler.js 加载失败", "error");
      return;
    }
    bindEvents();
    try {
      const response = await fetch("data/cases.json", { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      state.cases = Array.isArray(data.cases) ? data.cases : [];
      if (state.cases.length === 0) {
        throw new Error("cases.json 中没有案例");
      }
      populateSelects();
      loadCase(state.cases[0].id, { autorun: true, resetAlgorithm: true });
    } catch (error) {
      showLoadFailure(error);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
