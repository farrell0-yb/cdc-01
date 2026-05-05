let gSlides = [];
let gSlideIdx = 0;

// -----------------------------------------------------------------
// -----------------------------------------------------------------

function f_setActiveTab(tabId) {
  document.querySelectorAll(".tab-button").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tabId);
  });

  document.querySelectorAll(".tab-content").forEach((div) => {
    div.classList.toggle("active", div.id === tabId);
  });
}

// -----------------------------------------------------------------

function f_updateSlide() {
  const img = document.getElementById("slideImage");
  const label = document.getElementById("slideLabel");

  if (!gSlides || gSlides.length === 0) {
    label.textContent = "Page 0 of 0";
    img.removeAttribute("src");
    img.alt = "No pages found";
    return;
  }

  if (gSlideIdx < 0) {
    gSlideIdx = gSlides.length - 1;
  }
  if (gSlideIdx >= gSlides.length) {
    gSlideIdx = 0;
  }

  const filename = gSlides[gSlideIdx];
  //
  img.src = "/slides/" + encodeURIComponent(filename);
  img.alt = filename;
  label.textContent = "Page " + (gSlideIdx + 1) + " of " + gSlides.length + ".";
}

async function f_loadSlides() {
  const resp = await fetch("/api/slides");
  const data = await resp.json();
  //
  gSlides = data.files || [];
  gSlideIdx = 0;
  f_updateSlide();
}

// -----------------------------------------------------------------
// -----------------------------------------------------------------

//  Tab 3 - Event Outbox
//

function f_outboxPrepend(outbox) {
  const l_lines = [
    "id:             " + outbox.id,
    "aggregate_type: " + outbox.aggregate_type,
    "aggregate_id:   " + outbox.aggregate_id,
    "event_type:     " + outbox.event_type,
    "payload:        " + JSON.stringify(outbox.payload),
    "created_at:     " + outbox.created_at,
  ];
  const l_entry = l_lines.join("\n");

  const l_ta = document.getElementById("outboxLog");
  if (l_ta.value) {
    l_ta.value = l_entry + "\n\n" + l_ta.value;
  } else {
    l_ta.value = l_entry;
  }
}

// -----------------------------------------------------------------
// -----------------------------------------------------------------

//  Tab 2 - Table T1
//

let gT1Rows = [];
let gT1Idx = 0;
let gT1Adding = false;
let gT1Adding2 = false;

function f_t1SetStatus(msg) {
  document.getElementById("t1Status").textContent = msg;
}

function f_t1ClearFields() {
  document.getElementById("t1Col1").value = "";
  document.getElementById("t1Col2").value = "";
  document.getElementById("t1Col3").value = "";
  document.getElementById("t1Col4").value = "";
}

function f_t1SetFieldsReadonly(readOnly) {
  document.getElementById("t1Col1").readOnly = readOnly;
  document.getElementById("t1Col2").readOnly = readOnly;
  document.getElementById("t1Col3").readOnly = readOnly;
  document.getElementById("t1Col4").readOnly = readOnly;
  document.getElementById("t1R2Col1").readOnly = readOnly;
  document.getElementById("t1R2Col2").readOnly = readOnly;
  document.getElementById("t1R2Col3").readOnly = readOnly;
  document.getElementById("t1R2Col4").readOnly = readOnly;
}

function f_t1ShowRow2(show) {
  var display = show ? "" : "none";
  document.getElementById("row2Label").style.display = display;
  document.querySelectorAll(".t1-row2").forEach(function (el) {
    el.style.display = display;
  });
}

function f_t1ClearRow2Fields() {
  document.getElementById("t1R2Col1").value = "";
  document.getElementById("t1R2Col2").value = "";
  document.getElementById("t1R2Col3").value = "";
  document.getElementById("t1R2Col4").value = "";
}

function f_t1DisplayRow() {
  if (gT1Rows.length === 0) {
    f_t1ClearFields();
    f_t1SetStatus("");
    return;
  }

  const row = gT1Rows[gT1Idx];
  document.getElementById("t1Col1").value = row.col1 || "";
  document.getElementById("t1Col2").value = row.col2 || "";
  document.getElementById("t1Col3").value = row.col3 || "";
  document.getElementById("t1Col4").value = row.col4 || "";

  f_t1SetStatus("Row " + (gT1Idx + 1) + " of " + gT1Rows.length + ".");
}

function f_t1UpdateButtons() {
  const btnPrev = document.getElementById("btnT1Prev");
  const btnNext = document.getElementById("btnT1Next");
  const btnAdd = document.getElementById("btnT1Add");
  const btnAdd2 = document.getElementById("btnT1Add2");
  const btnCommit = document.getElementById("btnT1Commit");
  const btnCancel = document.getElementById("btnT1Cancel");
  const btnDeleteAll = document.getElementById("btnT1DeleteAll");

  if (gT1Adding || gT1Adding2) {
    btnPrev.disabled = true;
    btnNext.disabled = true;
    btnAdd.disabled = true;
    btnAdd2.disabled = true;
    btnCommit.disabled = false;
    btnCancel.disabled = false;
    btnDeleteAll.disabled = true;
    return;
  }

  btnCommit.disabled = true;
  btnCancel.disabled = true;
  btnAdd.disabled = false;
  btnAdd2.disabled = false;

  if (gT1Rows.length === 0) {
    btnPrev.disabled = true;
    btnNext.disabled = true;
    btnDeleteAll.disabled = true;
  } else {
    btnPrev.disabled = gT1Idx <= 0;
    btnNext.disabled = gT1Idx >= gT1Rows.length - 1;
    btnDeleteAll.disabled = false;
  }
}

async function f_t1LoadRows() {
  const resp = await fetch("/api/t1/rows");
  const data = await resp.json();
  gT1Rows = data.rows || [];

  if (gT1Idx >= gT1Rows.length) {
    gT1Idx = Math.max(0, gT1Rows.length - 1);
  }

  f_t1SetFieldsReadonly(true);
  f_t1DisplayRow();
  f_t1UpdateButtons();
}

function f_t1Prev() {
  if (gT1Idx > 0) {
    gT1Idx -= 1;
    f_t1DisplayRow();
    f_t1UpdateButtons();
  }
}

function f_t1Next() {
  if (gT1Idx < gT1Rows.length - 1) {
    gT1Idx += 1;
    f_t1DisplayRow();
    f_t1UpdateButtons();
  }
}

function f_t1Add() {
  gT1Adding = true;
  gT1Adding2 = false;
  f_t1ClearFields();
  f_t1ShowRow2(false);
  f_t1SetFieldsReadonly(false);
  f_t1UpdateButtons();
  f_t1SetStatus("");
  document.getElementById("t1Col1").focus();
}

function f_t1Add2() {
  gT1Adding = false;
  gT1Adding2 = true;
  f_t1ClearFields();
  f_t1ClearRow2Fields();
  f_t1ShowRow2(true);
  f_t1SetFieldsReadonly(false);
  f_t1UpdateButtons();
  f_t1SetStatus("");
  document.getElementById("t1Col1").focus();
}

async function f_t1Commit() {
  const l_col1 = document.getElementById("t1Col1").value;
  const l_col2 = document.getElementById("t1Col2").value;
  const l_col3 = document.getElementById("t1Col3").value;
  const l_col4 = document.getElementById("t1Col4").value;

  if (!l_col1.trim()) {
    f_t1SetStatus("ERROR: Row 1 Col1 is required.");
    document.getElementById("t1Col1").focus();
    return;
  }

  if (gT1Adding2) {
    // -- Add 2 rows in one transaction
    const l_r2col1 = document.getElementById("t1R2Col1").value;
    const l_r2col2 = document.getElementById("t1R2Col2").value;
    const l_r2col3 = document.getElementById("t1R2Col3").value;
    const l_r2col4 = document.getElementById("t1R2Col4").value;

    if (!l_r2col1.trim()) {
      f_t1SetStatus("ERROR: Row 2 Col1 is required.");
      document.getElementById("t1R2Col1").focus();
      return;
    }

    const resp = await fetch("/api/t1/add2", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        row1: { col1: l_col1, col2: l_col2, col3: l_col3, col4: l_col4 },
        row2: {
          col1: l_r2col1,
          col2: l_r2col2,
          col3: l_r2col3,
          col4: l_r2col4,
        },
      }),
    });
    const data = await resp.json();

    if (!resp.ok) {
      f_t1SetStatus(data.error || "ERROR: Add failed.");
      return;
    }

    gT1Adding2 = false;
    f_t1ShowRow2(false);
    f_t1SetFieldsReadonly(true);
    await f_t1LoadRows();
    gT1Idx = gT1Rows.length - 1;
    f_t1DisplayRow();
    f_t1UpdateButtons();
    f_t1SetStatus(data.message);

    if (data.outbox) {
      data.outbox.forEach(function (ob) {
        f_outboxPrepend(ob);
      });
    }
  } else {
    // -- Add 1 row
    const resp = await fetch("/api/t1/add", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        col1: l_col1,
        col2: l_col2,
        col3: l_col3,
        col4: l_col4,
      }),
    });
    const data = await resp.json();

    if (!resp.ok) {
      f_t1SetStatus(data.error || "ERROR: Add failed.");
      return;
    }

    gT1Adding = false;
    f_t1SetFieldsReadonly(true);
    await f_t1LoadRows();
    gT1Idx = gT1Rows.length - 1;
    f_t1DisplayRow();
    f_t1UpdateButtons();
    f_t1SetStatus(data.message);

    if (data.outbox) {
      f_outboxPrepend(data.outbox);
    }
  }
}

function f_t1Cancel() {
  gT1Adding = false;
  gT1Adding2 = false;
  f_t1ShowRow2(false);
  f_t1SetFieldsReadonly(true);
  f_t1DisplayRow();
  f_t1UpdateButtons();
  f_t1SetStatus("Add cancelled.");
}

async function f_t1DeleteAll() {
  const resp = await fetch("/api/t1/deleteall", { method: "DELETE" });
  const data = await resp.json();

  if (!resp.ok) {
    f_t1SetStatus(data.error || "ERROR: Delete failed.");
    return;
  }

  gT1Rows = [];
  gT1Idx = 0;
  f_t1ClearFields();
  f_t1SetFieldsReadonly(true);
  f_t1UpdateButtons();
  f_t1SetStatus(data.message);

  if (data.outbox) {
    f_outboxPrepend(data.outbox);
  }
}

// -----------------------------------------------------------------
// -----------------------------------------------------------------

function f_init() {
  document.querySelectorAll(".tab-button").forEach((btn) => {
    btn.addEventListener("click", () => f_setActiveTab(btn.dataset.tab));
  });

  //  Tab 1 - Slides
  //
  document.getElementById("btnSlideUp").addEventListener("click", () => {
    gSlideIdx -= 1;
    f_updateSlide();
  });

  document.getElementById("btnSlideDown").addEventListener("click", () => {
    gSlideIdx += 1;
    f_updateSlide();
  });

  f_loadSlides();

  //  Tab 2 - Table T1
  //
  document.getElementById("btnT1Prev").addEventListener("click", f_t1Prev);
  document.getElementById("btnT1Next").addEventListener("click", f_t1Next);
  document.getElementById("btnT1Add").addEventListener("click", f_t1Add);
  document.getElementById("btnT1Add2").addEventListener("click", f_t1Add2);
  document.getElementById("btnT1Commit").addEventListener("click", f_t1Commit);
  document.getElementById("btnT1Cancel").addEventListener("click", f_t1Cancel);
  document
    .getElementById("btnT1DeleteAll")
    .addEventListener("click", f_t1DeleteAll);

  f_t1LoadRows();
}

// -----------------------------------------------------------------
// -----------------------------------------------------------------

document.addEventListener("DOMContentLoaded", f_init);
