const canvas = document.getElementById("gridCanvas");
const ctx = canvas.getContext("2d");
const timestepEl = document.getElementById("timestep");
const completedEl = document.getElementById("completedTasks");
const averageEl = document.getElementById("averageTime");
const dataSourceEl = document.getElementById("dataSource");
const agentListEl = document.getElementById("agentList");
const taskListEl = document.getElementById("taskList");

const playButton = document.getElementById("playButton");
const pauseButton = document.getElementById("pauseButton");
const backButton = document.getElementById("backButton");
const forwardButton = document.getElementById("forwardButton");
const resetButton = document.getElementById("resetButton");
const speedSlider = document.getElementById("speedSlider");

let simulation = null;
let frameIndex = 0;
let timer = null;

const embeddedSample = {
  grid: {
    width: 7,
    height: 5,
    obstacles: [[1, 2], [2, 2], [3, 2], [1, 4], [2, 4], [3, 4]]
  },
  obstacles: [[1, 2], [2, 2], [3, 2], [1, 4], [2, 4], [3, 4]],
  agents: [
    { agent_id: 1, start: [0, 0] },
    { agent_id: 2, start: [4, 6] }
  ],
  tasks: [
    {
      task_id: 1,
      pickup: [0, 3],
      delivery: [4, 3],
      created_time: 0,
      assigned_time: 0,
      completed_time: 8,
      status: "completed"
    }
  ],
  frames: [
    {
      timestep: 0,
      agent_positions: { "1": [0, 0], "2": [4, 6] },
      agent_statuses: { "1": "to_pickup", "2": "idle" },
      active_tasks: [{ task_id: 1, pickup: [0, 3], delivery: [4, 3], status: "assigned" }],
      completed_task_count: 0,
      planned_paths: { "1": [[0, 0], [0, 1], [0, 2], [0, 3], [1, 3], [2, 3], [3, 3], [4, 3]] }
    },
    {
      timestep: 1,
      agent_positions: { "1": [0, 1], "2": [4, 6] },
      agent_statuses: { "1": "to_pickup", "2": "idle" },
      active_tasks: [{ task_id: 1, pickup: [0, 3], delivery: [4, 3], status: "assigned" }],
      completed_task_count: 0,
      planned_paths: { "1": [[0, 1], [0, 2], [0, 3], [1, 3], [2, 3], [3, 3], [4, 3]] }
    },
    {
      timestep: 4,
      agent_positions: { "1": [0, 3], "2": [4, 6] },
      agent_statuses: { "1": "to_delivery", "2": "idle" },
      active_tasks: [{ task_id: 1, pickup: [0, 3], delivery: [4, 3], status: "assigned" }],
      completed_task_count: 0,
      planned_paths: { "1": [[0, 3], [1, 3], [2, 3], [3, 3], [4, 3]] }
    },
    {
      timestep: 8,
      agent_positions: { "1": [4, 3], "2": [4, 6] },
      agent_statuses: { "1": "idle", "2": "idle" },
      active_tasks: [],
      completed_task_count: 1,
      planned_paths: {}
    }
  ],
  metrics: {
    completed_tasks: 1,
    average_completion_time: 8,
    average_service_time: 8,
    throughput: 0.125,
    failed_plans: 0,
    replans: 0,
    current_timestep: 8,
    pending_tasks: 0
  }
};

async function loadSimulation() {
  const candidates = [
    { url: "../outputs/simulation.json", label: "outputs/simulation.json" },
    { url: "sample_simulation.json", label: "viewer/sample_simulation.json" }
  ];

  for (const candidate of candidates) {
    try {
      const response = await fetch(candidate.url, { cache: "no-store" });
      if (response.ok) {
        const data = await response.json();
        dataSourceEl.textContent = `Loaded ${candidate.label}`;
        return normalizeSimulation(data);
      }
    } catch (error) {
      // Opening index.html directly can block local fetches. The embedded
      // sample below keeps the viewer useful without a server.
    }
  }

  dataSourceEl.textContent = "Using embedded sample data";
  return normalizeSimulation(embeddedSample);
}

function normalizeSimulation(data) {
  const grid = data.grid || {};
  return {
    grid: {
      width: grid.width || data.width || 1,
      height: grid.height || data.height || 1,
      obstacles: grid.obstacles || data.obstacles || []
    },
    agents: data.agents || [],
    tasks: data.tasks || [],
    frames: data.frames || [],
    metrics: data.metrics || {}
  };
}

function drawFrame() {
  if (!simulation || simulation.frames.length === 0) {
    return;
  }

  const frame = simulation.frames[frameIndex];
  const grid = simulation.grid;
  const padding = 26;
  const cell = Math.floor(Math.min(
    (canvas.width - padding * 2) / grid.width,
    (canvas.height - padding * 2) / grid.height
  ));
  const originX = Math.floor((canvas.width - cell * grid.width) / 2);
  const originY = Math.floor((canvas.height - cell * grid.height) / 2);

  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  drawGrid(grid, cell, originX, originY);
  drawObstacles(grid.obstacles, cell, originX, originY);
  drawPaths(frame.planned_paths || {}, cell, originX, originY);
  drawTasks(frame.active_tasks || [], cell, originX, originY);
  drawAgents(frame, cell, originX, originY);

  timestepEl.textContent = frame.timestep;
  completedEl.textContent = frame.completed_task_count ?? simulation.metrics.completed_tasks ?? 0;
  const avg = simulation.metrics.average_service_time ?? simulation.metrics.average_completion_time;
  averageEl.textContent = avg === undefined ? "n/a" : Number(avg).toFixed(2);
  renderLists(frame);
}

function drawGrid(grid, cell, originX, originY) {
  ctx.strokeStyle = "#d7dee8";
  ctx.lineWidth = 1;
  for (let row = 0; row <= grid.height; row += 1) {
    const y = originY + row * cell;
    ctx.beginPath();
    ctx.moveTo(originX, y);
    ctx.lineTo(originX + grid.width * cell, y);
    ctx.stroke();
  }
  for (let col = 0; col <= grid.width; col += 1) {
    const x = originX + col * cell;
    ctx.beginPath();
    ctx.moveTo(x, originY);
    ctx.lineTo(x, originY + grid.height * cell);
    ctx.stroke();
  }
}

function drawObstacles(obstacles, cell, originX, originY) {
  ctx.fillStyle = "#4b5563";
  for (const [row, col] of obstacles) {
    ctx.fillRect(originX + col * cell + 2, originY + row * cell + 2, cell - 4, cell - 4);
  }
}

function drawPaths(paths, cell, originX, originY) {
  ctx.strokeStyle = "rgba(76, 110, 245, 0.35)";
  ctx.lineWidth = 3;
  for (const path of Object.values(paths)) {
    if (!path || path.length < 2) {
      continue;
    }
    ctx.beginPath();
    path.forEach(([row, col], index) => {
      const x = originX + col * cell + cell / 2;
      const y = originY + row * cell + cell / 2;
      if (index === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    });
    ctx.stroke();
  }
}

function drawTasks(tasks, cell, originX, originY) {
  for (const task of tasks) {
    drawMarker(task.pickup, cell, originX, originY, "#2f9e44", "P");
    drawMarker(task.delivery, cell, originX, originY, "#d97706", "D");
  }
}

function drawMarker(cellPos, cell, originX, originY, color, label) {
  if (!cellPos) {
    return;
  }
  const [row, col] = cellPos;
  const x = originX + col * cell + cell / 2;
  const y = originY + row * cell + cell / 2;
  const radius = Math.max(9, cell * 0.24);
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "#ffffff";
  ctx.font = `bold ${Math.max(10, Math.floor(cell * 0.26))}px Arial`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, x, y + 1);
}

function drawAgents(frame, cell, originX, originY) {
  const positions = frame.agent_positions || {};
  const statuses = frame.agent_statuses || {};
  for (const [agentId, pos] of Object.entries(positions)) {
    const [row, col] = pos;
    const x = originX + col * cell + cell / 2;
    const y = originY + row * cell + cell / 2;
    const radius = Math.max(12, cell * 0.32);
    ctx.fillStyle = agentColor(agentId, statuses[agentId]);
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = "#ffffff";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.fillStyle = "#ffffff";
    ctx.font = `bold ${Math.max(11, Math.floor(cell * 0.3))}px Arial`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(agentId, x, y + 1);
  }
}

function agentColor(agentId, status) {
  if (status === "idle") {
    return "#697386";
  }
  const colors = ["#0f766e", "#b42318", "#6f42c1", "#0b7285", "#ad6800", "#2b8a3e"];
  const index = (Number(agentId) - 1) % colors.length;
  return colors[index];
}

function renderLists(frame) {
  const positions = frame.agent_positions || {};
  const statuses = frame.agent_statuses || {};
  agentListEl.innerHTML = Object.entries(positions)
    .map(([agentId, pos]) => (
      `<div class="row"><b>Agent ${agentId}</b>${cellText(pos)}<br>${statuses[agentId] || "unknown"}</div>`
    ))
    .join("");

  const tasks = frame.active_tasks || [];
  taskListEl.innerHTML = tasks.length
    ? tasks.map(task => (
      `<div class="row"><b>Task ${task.task_id}</b>` +
      `P ${cellText(task.pickup)} -> D ${cellText(task.delivery)}<br>${task.status || "active"}</div>`
    )).join("")
    : `<div class="empty">No active tasks</div>`;
}

function cellText(cellPos) {
  if (!cellPos) {
    return "(?, ?)";
  }
  return `(${cellPos[0]}, ${cellPos[1]})`;
}

function setFrame(index) {
  const maxIndex = simulation.frames.length - 1;
  frameIndex = Math.max(0, Math.min(maxIndex, index));
  drawFrame();
}

function play() {
  if (timer) {
    return;
  }
  const delay = 900 / Number(speedSlider.value);
  timer = window.setInterval(() => {
    if (frameIndex >= simulation.frames.length - 1) {
      pause();
      return;
    }
    setFrame(frameIndex + 1);
  }, delay);
}

function pause() {
  if (timer) {
    window.clearInterval(timer);
    timer = null;
  }
}

playButton.addEventListener("click", play);
pauseButton.addEventListener("click", pause);
forwardButton.addEventListener("click", () => {
  pause();
  setFrame(frameIndex + 1);
});
backButton.addEventListener("click", () => {
  pause();
  setFrame(frameIndex - 1);
});
resetButton.addEventListener("click", () => {
  pause();
  setFrame(0);
});
speedSlider.addEventListener("input", () => {
  if (timer) {
    pause();
    play();
  }
});
window.addEventListener("resize", drawFrame);

loadSimulation().then(data => {
  simulation = data;
  setFrame(0);
});
