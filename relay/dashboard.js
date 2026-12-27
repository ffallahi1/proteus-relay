"use strict";
const byId = id => document.getElementById(id);
async function api(path, method = "GET", body) {
  const response = await fetch(path, {method, headers: {"X-Relay-Action": "1", "Content-Type":"application/json"}, body: body && JSON.stringify(body)});
  if (!response.ok) throw Error("Request failed (" + response.status + ")");
  return response.json();
}
function table(id, headings, rows) {
  const t = document.createElement("table"), head = t.createTHead().insertRow();
  headings.forEach(label => { const th = document.createElement("th"); th.textContent = label; head.append(th); });
  const body = t.createTBody();
  for (const values of rows) { const row = body.insertRow(); for (const value of values) {
    const cell = row.insertCell(); if (value instanceof Node) cell.append(value); else cell.textContent = value;
  }}
  byId(id).replaceChildren(t);
}
async function refresh() {
  const [s,i] = await Promise.all([api("/api/status"), api("/api/inventory")]);
  byId("status").textContent = s.name + " · " + (s.lab ? "Local test" : "Online") + " · " + s.sessions + " active sessions · v" + s.version;
  const select = byId("device").elements.user_id;
  select.replaceChildren(...i.users.map(u => new Option(u.name, u.id)));
  table("devices", ["User","Device","Expires","Access"], i.devices.map(d => {
    const b = document.createElement("button"); b.textContent = "Revoke"; b.type="button";
    b.onclick = () => run(async () => { if (confirm("Revoke access for " + d.label + "?")) { await api("/api/devices/"+d.id,"DELETE"); await refresh(); }});
    return [i.users.find(u=>u.id===d.user_id)?.name, d.label, new Date(d.expires*1000).toLocaleString(), d.revoked?"Revoked": d.expires<=Date.now()/1000?"Expired":b];
  }));
  table("specs",["SHA-256","Status"], i.specs.map(p=>[p.digest,p.digest===s.active?"Running":p.digest===s.selected?"Selected for restart":"Stored"]));
  table("audit",["Time","Actor","Action","Object"], i.audit.map(e=>[new Date(e.at*1000).toLocaleString(),e.actor,e.event,e.object_id]));
}
async function run(action){try {await action();}catch(e){byId("notice").textContent=e.message;}}
byId("user").onsubmit=e=>{e.preventDefault();run(async()=>{await api("/api/users","POST",{name:e.target.elements.name.value});e.target.reset();await refresh();});};
byId("device").onsubmit=e=>{e.preventDefault();run(async()=>{const f=e.target.elements;
  const d=await api("/api/devices","POST",{user_id:Number(f.user_id.value),label:f.label.value,days:Number(f.days.value)});
  const url=URL.createObjectURL(new Blob([Uint8Array.from(atob(d.profile),c=>c.charCodeAt(0))]));
  const a=document.createElement("a");a.href=url;a.download="device-"+d.id+".upclient";a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);
  byId("notice").textContent="Device "+d.id+" unlock code (shown once): "+d.unlock_code+"\nDeliver the file and code through separate authenticated channels.";
  await refresh();
});};
byId("refresh").onclick=()=>run(refresh);run(refresh);
