"use strict";
const byId = id => document.getElementById(id);
const expected = "f2288ebae07f7e567d5ea9fc1f08911ab01a047e1866791422201d61aec703a8";

function matrixView({truth, predictions, published}) {
  const cells = Array.from({length:100}, () => []);
  truth.forEach((value,i) => cells[value*10+predictions[i]].push(i+898));
  if (cells.some((cell,i) => cell.length !== published[Math.floor(i/10)][i%10])) {
    throw Error("Published matrix mismatch");
  }
  const hits = truth.filter((value,i) => predictions[i] === value).length;
  byId("accuracy").textContent = hits+" / "+truth.length+" correct · "+(100*hits/truth.length).toFixed(2)+"%";
  const grid = byId("matrix");
  for (let i=-1;i<10;i++) {
    grid.appendChild(document.createElement("b")).textContent = i<0 ? "" : i;
  }
  cells.forEach((rows,index) => {
    const actual = Math.floor(index/10), predicted = index%10;
    if (!predicted) grid.appendChild(document.createElement("b")).textContent = actual;
    const node = document.createElement(rows.length ? "button" : "span");
    node.textContent = rows.length;
    grid.append(node);
    if (!rows.length) return;
    if (actual===predicted) node.className = "hit";
    node.dataset.cell = index;
    node.setAttribute("aria-label", "Actual "+actual+", predicted "+predicted+", count "+rows.length);
    node.onclick = () => { location.hash = "digits-"+index; };
  });
  return index => {
    if (!cells[index]?.length) index = 38;
    for (const button of grid.querySelectorAll("button")) {
      button.setAttribute("aria-pressed", Number(button.dataset.cell)===index);
    }
    const rows = cells[index];
    const title = document.createElement("strong"), ids = document.createElement("p");
    title.textContent = "Actual "+Math.floor(index/10)+" → predicted "+index%10+" · "+rows.length+" samples";
    ids.textContent = "Dataset indices "+rows.join(", ");
    byId("cell").replaceChildren(title,ids);
    byId("share").href = "#digits-"+index;
  };
}

function campaignView(rows) {
  const scored = rows.filter(r => r.status==="graded");
  const mean = scored.reduce((sum,r) => sum+r.recorded,0)/scored.length;
  byId("coverage").textContent = mean+" recorded F1 · "+scored.length+" of "+rows.length+" graded";
  for (const row of rows) {
    const tr = byId("tasks").insertRow();
    tr.insertCell().textContent = row.id;
    const evidence = tr.insertCell();
    tr.insertCell().textContent = row.recorded ?? "—";
    const local = tr.insertCell();
    local.textContent = "—";
    if (!row.line) {
      tr.dataset.state = row.status==="graded" ? "withheld" : "blocked";
      evidence.textContent = tr.dataset.state;
      continue;
    }
    const nodes = new Set(row.line.match(/[0-9a-f]{10}/g) || []);
    const refs = new Set(row.reference);
    const total = nodes.size + refs.size;
    const hits = [...nodes].filter(n => refs.has(n)).length;
    const score = total ? 2*hits/total : 1;
    if (score !== row.recorded) throw Error("F1 mismatch");
    local.textContent = score;
    tr.dataset.state = "replayed";
    const details = document.createElement("details");
    details.appendChild(document.createElement("summary")).textContent = hits+" matched";
    details.appendChild(document.createElement("p")).textContent = row.line+" · Reference ["+row.reference.join(", ")+"]";
    evidence.append(details);
  }
  byId("filter").onchange = event => {
    for (const tr of byId("tasks").rows) {
      tr.hidden = event.target.value!=="all" && event.target.value!==tr.dataset.state;
    }
  };
}

async function start() {
  const response = await fetch("./replay.json");
  if (!response.ok) throw Error("Evidence unavailable");
  const bytes = await response.arrayBuffer();
  const hash = new Uint8Array(await crypto.subtle.digest("SHA-256",bytes));
  const digest = Array.from(hash,n => n.toString(16).padStart(2,"0")).join("");
  if (digest !== expected) throw Error("Unexpected evidence digest");
  const data = JSON.parse(new TextDecoder().decode(bytes));
  const select = matrixView(data.digits);
  campaignView(data.campaign);
  function route() {
    const graph = location.hash==="#graphwalks";
    byId("digits").hidden = graph;
    byId("graphwalks").hidden = !graph;
    for (const link of document.querySelectorAll("nav a")) {
      if (link.hash===(graph ? "#graphwalks" : "#digits")) link.setAttribute("aria-current","page");
      else link.removeAttribute("aria-current");
    }
    const match = /^#digits-(\d{1,2})$/.exec(location.hash);
    select(match ? Number(match[1]) : 38);
  }
  addEventListener("hashchange",route);
  route();
  byId("hash").textContent = "SHA-256 "+digest;
  byId("status").textContent = "File verified locally · 100 matrix cells matched · 7 disclosed answers rescored";
  byId("results").hidden = false;
}
start().catch(error => {
  byId("status").textContent = "Replay stopped. "+error.message+". Check the file with the offline verifier.";
});
