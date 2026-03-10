const endpoints = {
  agents: "https://valorant-api.com/v1/agents?isPlayableCharacter=true",
  weapons: "https://valorant-api.com/v1/weapons",
  maps: "https://valorant-api.com/v1/maps",
};

const $ = (id) => document.getElementById(id);

async function getJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`Erreur API (${res.status})`);
  const payload = await res.json();
  return payload.data ?? [];
}

function renderAgents(agents) {
  $("agentsCount").textContent = agents.length;

  const perRole = new Map();
  for (const agent of agents) {
    const role = agent.role?.displayName ?? "Sans rôle";
    perRole.set(role, (perRole.get(role) ?? 0) + 1);
  }

  const list = $("agentList");
  list.innerHTML = "";
  [...perRole.entries()]
    .sort((a, b) => b[1] - a[1])
    .forEach(([role, count]) => {
      const li = document.createElement("li");
      li.textContent = `${role} : ${count}`;
      list.appendChild(li);
    });
}

function renderWeapons(weapons) {
  $("weaponsCount").textContent = weapons.length;

  const top = [...weapons]
    .filter((w) => typeof w.shopData?.cost === "number")
    .sort((a, b) => b.shopData.cost - a.shopData.cost)
    .slice(0, 5);

  const list = $("weaponList");
  list.innerHTML = "";
  for (const weapon of top) {
    const li = document.createElement("li");
    li.textContent = `${weapon.displayName} — ${weapon.shopData.cost} crédits`;
    list.appendChild(li);
  }
}

function renderMaps(maps) {
  $("mapsCount").textContent = maps.length;

  const container = $("mapTags");
  container.innerHTML = "";
  maps.forEach((map) => {
    const span = document.createElement("span");
    span.className = "tag";
    span.textContent = map.displayName;
    container.appendChild(span);
  });
}

async function loadData() {
  const status = $("status");
  status.textContent = "Chargement des données...";

  try {
    const [agents, weapons, maps] = await Promise.all([
      getJson(endpoints.agents),
      getJson(endpoints.weapons),
      getJson(endpoints.maps),
    ]);

    renderAgents(agents);
    renderWeapons(weapons);
    renderMaps(maps);
    status.textContent = "Données mises à jour.";
  } catch (error) {
    status.textContent = `Impossible de charger les données : ${error.message}`;
  }
}

$("refreshBtn").addEventListener("click", loadData);
loadData();
