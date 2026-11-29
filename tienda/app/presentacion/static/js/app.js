// Evita doble envío de la confirmación (la referencia estable además lo hace idempotente en el servidor).
document.querySelectorAll("form").forEach(f => f.addEventListener("submit", () => {
  const b = f.querySelector("[data-una-vez]"); if (b) { b.disabled = true; b.textContent = "Confirmando…"; }
}));

// Simulador logístico: envía eventos al receptor CU11 como lo haría el sistema externo.
const sim = document.querySelector(".simulador");
if (sim) {
  sim.addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) return;
    const ev = { idEvento: "EV-" + Date.now(), idEnvio: sim.dataset.envio, fecha: new Date().toISOString() };
    if (b.dataset.incidencia !== undefined) { ev.tipo = "INCIDENCIA"; ev.descripcion = prompt("Descripción de la incidencia", "Domicilio cerrado, se reintenta mañana") || "Incidencia"; }
    else { ev.tipo = "CAMBIO_ESTADO"; ev.estado = b.dataset.estado; }
    const r = await fetch("/api/logistica/eventos", { method: "POST", headers: { "Content-Type": "application/json", "X-Logistica-Token": sim.dataset.token }, body: JSON.stringify(ev) });
    const j = await r.json(); alert("Respuesta del receptor: " + (j.resultado || j.error)); location.reload();
  });
}
