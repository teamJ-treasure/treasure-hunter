import * as THREE from "three";

const ROLES = [
  "勇敢的探險家",
  "聰明的考古學家",
  "靈巧的尋寶者",
  "幽默的冒險家",
];

const ROLE_COLORS = [0xd4a373, 0x52b788, 0x9b5de5, 0x4ea8de];

let currentState = null;
let pendingStealCard = null;

// Three.js V1.0 基礎舞台初始化
const host = document.getElementById("three-canvas-host");
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x284b63);

const camera = new THREE.PerspectiveCamera(
  50,
  Math.max(1, host.clientWidth) / Math.max(1, host.clientHeight),
  0.1,
  100
);
camera.position.set(0, 8, 10);
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(host.clientWidth, host.clientHeight);
host.appendChild(renderer.domElement);

const ambientLight = new THREE.AmbientLight(0xffffff, 0.85);
scene.add(ambientLight);
const dirLight = new THREE.DirectionalLight(0xfff3b0, 1.0);
dirLight.position.set(5, 10, 6);
scene.add(dirLight);

const islandMesh = new THREE.Mesh(
  new THREE.BoxGeometry(8, 0.6, 8),
  new THREE.MeshStandardMaterial({ color: 0x588157 })
);
islandMesh.position.y = -0.3;
scene.add(islandMesh);

const playerMeshes = [];

function syncThreePlayers(players, activePlayerId) {
  while (playerMeshes.length > 0) {
    const mesh = playerMeshes.pop();
    scene.remove(mesh);
  }

  const radius = 2.2;
  players.forEach((p, idx) => {
    const angle = (idx / Math.max(1, players.length)) * Math.PI * 2;
    const colorHex = ROLE_COLORS[idx % ROLE_COLORS.length];
    const mesh = new THREE.Mesh(
      new THREE.BoxGeometry(0.8, p.id === activePlayerId ? 1.3 : 1.0, 0.8),
      new THREE.MeshStandardMaterial({ color: colorHex })
    );
    mesh.position.set(Math.cos(angle) * radius, mesh.geometry.parameters.height / 2, Math.sin(angle) * radius);
    scene.add(mesh);
    playerMeshes.push(mesh);
  });
}

function animate() {
  requestAnimationFrame(animate);
  playerMeshes.forEach((m, i) => {
    m.rotation.y += 0.01 + i * 0.002;
  });
  renderer.render(scene, camera);
}
animate();

window.addEventListener("resize", () => {
  if (!host.clientWidth || !host.clientHeight) return;
  camera.aspect = host.clientWidth / host.clientHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(host.clientWidth, host.clientHeight);
});

// UI 渲染與 API 互動
async function apiPost(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

async function fetchState() {
  const res = await fetch("/api/state");
  const data = await res.json();
  renderState(data);
}

function renderState(state) {
  currentState = state;
  pendingStealCard = null;
  document.getElementById("steal-target-group").classList.add("hidden");

  const summaryEl = document.getElementById("status-summary");
  const bannerEl = document.getElementById("banner-message");
  const playersEl = document.getElementById("players-list");
  const logsEl = document.getElementById("logs-list");
  const handEl = document.getElementById("hand-cards");
  const drawBtn = document.getElementById("btn-draw-card");
  const defenseBox = document.getElementById("defense-modal");

  if (state.status === "finished") {
    const names = (state.winners || []).map((w) => `${w.name}（${w.score} 分）`).join("、");
    summaryEl.textContent = `遊戲結束（共 ${state.max_rounds} 輪）｜牌堆剩餘：${state.deck_count} 張`;
    bannerEl.textContent = `最終獲勝者：${names}`;
  } else {
    summaryEl.textContent = `第 ${state.round} / ${state.max_rounds} 輪｜目前行動：${state.current_player_name}｜牌堆剩餘：${state.deck_count} 張`;
    bannerEl.textContent = state.logs[state.logs.length - 1] || "進行中";
  }

  playersEl.innerHTML = "";
  state.players.forEach((p) => {
    const isActive = state.status === "playing" && p.id === state.current_player_id;
    const div = document.createElement("div");
    div.className = `player-card ${isActive ? "active" : ""}`;
    div.innerHTML = `
      <div><strong>${p.name}</strong>（${p.role}）${isActive ? "◀ 行動中" : ""}</div>
      <div>分數：<strong>${p.score}</strong> 分｜手牌數：${p.hand.length} 張</div>
    `;
    playersEl.appendChild(div);
  });

  logsEl.innerHTML = "";
  [...state.logs].reverse().forEach((line) => {
    const item = document.createElement("div");
    item.className = "log-item";
    item.textContent = line;
    logsEl.appendChild(item);
  });

  // 防禦卡提示區塊
  if (state.pending_defense) {
    defenseBox.classList.remove("hidden");
    document.getElementById("defense-prompt").textContent =
      `${state.pending_defense.attacker_name} 對 ${state.pending_defense.defender_name} 使用了「偷竊卡」（${state.pending_defense.points} 分）。${state.pending_defense.defender_name} 是否使用「防禦卡」？`;
  } else {
    defenseBox.classList.add("hidden");
  }

  const canAct = state.status === "playing" && !state.pending_defense;
  drawBtn.disabled = !canAct;

  // 顯示目前行動玩家手牌
  handEl.innerHTML = "";
  const activePlayer = state.players.find((p) => p.id === state.current_player_id);
  if (!activePlayer || activePlayer.hand.length === 0) {
    handEl.textContent = "目前無手牌。";
  } else {
    activePlayer.hand.forEach((card) => {
      const btn = document.createElement("button");
      btn.className = "card-btn";
      const isPassiveDefense = card === "防禦卡";
      btn.textContent = isPassiveDefense ? `${card}（被動防禦）` : card;
      btn.disabled = !canAct || isPassiveDefense;
      btn.addEventListener("click", () => handleCardClick(card, activePlayer.id));
      handEl.appendChild(btn);
    });
  }

  syncThreePlayers(state.players, state.current_player_id);
}

function handleCardClick(card, actorId) {
  if (card === "偷竊卡") {
    pendingStealCard = card;
    const selectEl = document.getElementById("steal-target-select");
    selectEl.innerHTML = "";
    currentState.players
      .filter((p) => p.id !== actorId)
      .forEach((target) => {
        const opt = document.createElement("option");
        opt.value = target.id;
        opt.textContent = `${target.name}（${target.score} 分）`;
        selectEl.appendChild(opt);
      });
    document.getElementById("steal-target-group").classList.remove("hidden");
    return;
  }
  playSelectedCard(card, null);
}

async function playSelectedCard(card, targetId) {
  const data = await apiPost("/api/turn/play", { card, target_id: targetId });
  if (!data.ok) {
    alert(data.error || "出牌失敗");
    return;
  }
  renderState(data.state);
}

document.getElementById("btn-start-game").addEventListener("click", async () => {
  const count = Number(document.getElementById("player-count").value);
  const players = Array.from({ length: count }, (_, i) => ({
    name: `探險家 ${i + 1}`,
    role: ROLES[i % ROLES.length],
  }));
  const data = await apiPost("/api/game/start", { players });
  if (data.ok) {
    renderState(data.state);
  }
});

document.getElementById("btn-draw-card").addEventListener("click", async () => {
  const data = await apiPost("/api/turn/draw");
  if (data.ok) {
    renderState(data.state);
  }
});

document.getElementById("btn-confirm-steal").addEventListener("click", async () => {
  const targetId = document.getElementById("steal-target-select").value;
  await playSelectedCard(pendingStealCard || "偷竊卡", targetId);
});

document.getElementById("btn-cancel-steal").addEventListener("click", () => {
  pendingStealCard = null;
  document.getElementById("steal-target-group").classList.add("hidden");
});

document.getElementById("btn-use-defense").addEventListener("click", async () => {
  const data = await apiPost("/api/turn/defense", { use_defense: true });
  if (data.ok) {
    renderState(data.state);
  }
});

document.getElementById("btn-skip-defense").addEventListener("click", async () => {
  const data = await apiPost("/api/turn/defense", { use_defense: false });
  if (data.ok) {
    renderState(data.state);
  }
});

fetchState();