"use strict";
const $ = id => document.getElementById(id);
let report = null;
let exportBody = null; // Physical results are exported, anonymized, by the local server.
let current = null;
let selected = [];
let mode = "nominal";
let generation = 0;
const labels = {read:"Leitura",write:"Escrita",increment:"Incremento",decrement_transfer_restore:"Dec./transf./rest.",
  read_a:"Ler A",write_a:"Alterar A",read_access:"Ler ACL",write_access:"Alterar ACL",read_b:"Ler B",write_b:"Alterar B"};
const warnings = {
  "Invalid complementary bits. No permissions inferred.":"Redundância inválida. Nenhuma permissão inferida.",
  "Readable Key B is not an authentication role in this sector.":"A chave B legível não pode ser usada como papel de autenticação neste setor.",
  "Manufacturer block (absolute block 0) has additional read-only restrictions.":"O bloco absoluto 0 (fabricante) tem restrições adicionais de somente leitura.",
  "Value operations also require appropriate block format. No physical tag verified.":"Operações de valor requerem formato de bloco apropriado. O comportamento real da tag não foi testado."
};
function el(tag, cls, value) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (value !== undefined) node.textContent = value;
  return node;
}
function setMessage(text, error=false) {
  $("message").textContent = text;
  $("message").className = error ? "error" : "";
}
function clear() {
  report = null;
  exportBody = null;
  $("origin").hidden = true;
  $("results").replaceChildren();
  $("table").replaceChildren();
  $("warnings").replaceChildren();
  $("permissions").hidden = true;
  $("notes").hidden = true;
  $("export").disabled = true;
}
function renderCard(result, index) {
  const card = el("article", "panel result");
  const heading = el("div", "cardtop");
  const info = el("div");
  info.append(el("small", "", "ACL " + (index ? "B" : "A")), el("div","hex",result.acl.match(/../g).join(" ")));
  heading.append(info, el("span", "status" + (result.valid ? "" : " bad"), result.valid ? "VÁLIDA" : "INVÁLIDA"));
  const groups = el("div", "bitgroups");
  const detail = el("div", "bitdetail", "Selecione um bit para conferir seu par complementar.");
  const bitButtons = [];
  const pairIndex = [20,21,22,23,8,9,10,11,4,5,6,7,16,17,18,19,12,13,14,15,0,1,2,3];
  const bitRole = ["C2 inverso","C1 inverso","C1","C3 inverso","C3","C2"];
  result.bits.forEach((byte, i) => {
    const group = el("div", "byte");
    group.append(el("label", "", "BYTE " + (6+i) + " · " + result.acl.slice(i*2,i*2+2)));
    const bits = el("div", "bits");
    Array.from(byte).forEach((bit, j) => {
      const k=i*8+j;
      const button=el("button","bit" + (bit==="1" ? " one" : ""),bit);
      button.type="button";
      button.title=bitRole[Math.floor(k/4)] + " · bloco " + (3-k%4);
      button.setAttribute("aria-label",button.title + ": " + bit);
      button.setAttribute("aria-pressed","false");
      button.addEventListener("click",()=>{
        bitButtons.forEach((b,index)=>{
          const selected=index===k || index===pairIndex[k];
          b.classList.toggle("selected",selected);
          b.setAttribute("aria-pressed",String(selected));
        });
        const other=bitButtons[pairIndex[k]].textContent;
        detail.textContent=button.title + " · par " + bit + "/" + other + (bit!==other ? " · complementar" : " · incompatível");
      });
      bitButtons.push(button);
      bits.append(button);
    });
    group.append(bits);
    groups.append(group);
  });
  const checks = el("div","checks");
  for (const [key, valid] of Object.entries(result.redundancy))
    checks.append(el("span","check" + (valid?"":" bad"), key + (valid ? " · OK":" · FALHA")));
  card.append(heading, groups, detail, checks);
  return card;
}
function badge(value) {
  const cls = {"AB":"ab","A":"a","B":"b","-":"denied"}[value] || "na";
  return el("span","tag "+cls, value === "-" ? "—" : value || "N/D");
}
function cellPair(a,b, paired, isCondition=false) {
  const td = el("td", isCondition ? "code" : "");
  const present = v => isCondition ? el("span","",v || "N/D") : badge(v);
  td.append(present(a));
  if (paired) {
    td.append(el("span", "", " → "), present(b));
    if (a !== b && a !== undefined && b !== undefined) td.classList.add("changed");
  }
  return td;
}
function makeTable(first,last,fields) {
  const table = el("table");
  const head = el("thead");
  const header = el("tr");
  ["Bloco","C1C2C3",...fields.map(f=>labels[f])].forEach(t=>header.append(el("th","",t)));
  head.append(header);
  const body = el("tbody");
  const paired = report.analyses.length===2;
  for (let i=first;i<=last;i++) {
    const left = report.analyses[0].conditions[i];
    const right = report.analyses[1]?.conditions[i];
    const row = el("tr");
    row.append(el("td","",i===3 ? "3 · Trailer" : String(i)),cellPair(left?.condition,right?.condition,paired,true));
    for (const field of fields)
      row.append(cellPair(left?.[mode]?.[field],right?.[mode]?.[field],paired));
    body.append(row);
  }
  table.append(head,body);
  const wrap = el("div","tablewrap");
  wrap.append(table);
  return wrap;
}
function renderTables() {
  $("table").replaceChildren();
  if (!report) return;
  const valid = report.analyses.some(a=>a.valid);
  $("permissions").hidden = !valid;
  if (!valid) return;
  if (report.comparison && !report.comparison.comparable)
    $("table").append(el("p","","Comparação indisponível: uma entrada é inválida. N/D = sem inferência."));
  else if (report.comparison)
    $("table").append(el("p","","A → B · " + report.comparison.changes.length + " bloco(s) com diferenças na análise."));
  $("table").append(makeTable(0,2,["read","write","increment","decrement_transfer_restore"]),
    makeTable(3,3,["read_a","write_a","read_access","write_access","read_b","write_b"]));
}
function render() {
  $("results").replaceChildren(...report.analyses.map(renderCard));
  renderTables();
  const seen = new Set(report.analyses.flatMap(a=>a.warnings));
  $("warnings").replaceChildren(...Array.from(seen,w=>el("li","",warnings[w] || w)));
  $("notes").hidden = !seen.size;
  const physical = Boolean(exportBody);
  $("origin").replaceChildren(el("span","source " + (physical ? "physical" : "synthetic"),physical ? "FÍSICO" : "SINTÉTICO"),
    " " + (physical ? "Dados lidos de um cartão." : "Valores digitados ou de exemplo, não lidos de um cartão."));
  $("origin").hidden = false;
  $("export").disabled = false;
}
const readErrors = {
  client_missing:"Cliente do Proxmark3 não encontrado. Veja a configuração no README.",
  port_missing:"Proxmark3 não encontrado. Confira o cabo USB.",
  no_response:"O Proxmark3 não respondeu. Feche outros programas que o usem e tente de novo.",
  timeout:"A leitura demorou demais. Reconecte o Proxmark3 e tente de novo.",
  no_card:"Nenhum cartão encontrado. Encoste o cartão na antena e tente de novo.",
  card_removed:"O cartão saiu da antena durante a leitura. O resultado foi descartado.",
  card_changed:"O cartão mudou durante a leitura. O resultado foi descartado.",
  internal:"Falha inesperada na leitura. O resultado foi descartado.",
  busy:"Já existe uma leitura em andamento."
};
const families = {
  classic_1k:"Compatível com MIFARE Classic 1K",classic_4k:"Compatível com MIFARE Classic 4K",mini:"Compatível com MIFARE Mini",
  ultralight_ntag:"Possível MIFARE Ultralight ou NTAG",iso14443_4:"Cartão ISO 14443-4, tipo não determinado",unknown:"Não determinada"
};
const offline = "Servidor local indisponível. Abra novamente a ferramenta.";
async function post(path, body) {
  let response;
  let data;
  try {
    response = await fetch("/api/" + path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    data = await response.json();
  } catch {
    throw new Error(offline);
  }
  if (response.ok) return data;
  throw new Error(response.status===404 ? "Esta leitura não está mais disponível. Leia o cartão novamente." :
    readErrors[data.error] || "Não foi possível concluir a operação.");
}
function setStatus(id, text, error=false) {
  $(id).textContent = text;
  $(id).className = error ? "error" : "";
}
function setReadMessage(text, error=false) { setStatus("readmessage",text,error); }
function clearComparison() {
  $("comparison").replaceChildren();
  setStatus("comparemessage","");
}
function clearPhysical() {
  current = null;
  $("identity").hidden = true;
  for (const id of ["technology","uid","atqa","sak","readingid","readingtime","uidchange"]) $(id).textContent = "";
  $("sectors").replaceChildren();
  clearComparison();
}
const clock = time => new Date(time).toLocaleString("pt-BR");
function hideUid() {
  $("uid").textContent = current ? current.uid.masked : "";
  $("reveal").textContent = "Mostrar";
}
function describeUid(data) {
  if (data.uid.possibly_random) return "UID possivelmente aleatório: pode mudar a cada leitura, então a comparação é inconclusiva.";
  const change = data.uid_change;
  if (change.status==="first") return "Primeira leitura identificada desta sessão.";
  if (change.status==="same") return "Mesmo UID da leitura " + change.previous + ". Isso não prova que seja o mesmo cartão.";
  if (change.status==="different") return "UID diferente do da leitura " + change.previous + ".";
  return "Comparação de UID com a leitura " + change.previous + " inconclusiva.";
}
function showPhysical(button, analyses, comparison, body, message) {
  generation++;
  deselectSectors();
  button.setAttribute("aria-pressed","true");
  clear();
  report = {source:"physical",analyses};
  if (comparison) report.comparison = comparison;
  exportBody = body;
  setMessage(message);
  render();
}
function sectorButton(sector, text, bad, disabled, action) {
  const button = el("button","sector" + (bad ? " bad" : ""));
  button.type = "button";
  button.disabled = disabled;
  button.setAttribute("aria-pressed","false");
  button.append(el("small","","Setor " + sector),el("b","",text));
  button.addEventListener("click",()=>{action(button);$("origin").scrollIntoView({block:"start"});});
  return button;
}
function renderReading(data) {
  current = data;
  $("technology").textContent = (families[data.technology.code] || families.unknown) + " · " + data.technology.protocol;
  $("atqa").textContent = data.atqa;
  $("sak").textContent = data.sak;
  $("readingid").textContent = data.id;
  $("readingtime").textContent = clock(data.time);
  $("uidchange").textContent = describeUid(data);
  hideUid();
  $("identity").hidden = false;
  if (!data.sectors.length) {
    setReadMessage("Cartão identificado. A leitura de setores só existe para MIFARE Classic 1K; nenhuma chave foi tentada.");
    return;
  }
  const show = (button,item) => showPhysical(button,[item.analysis],null,{reading:data.id},"Setor " + item.sector + " do cartão lido.");
  const buttons = data.sectors.map(item=>sectorButton(item.sector,item.read ? item.analysis.acl : "não lido",
    !item.read || !item.analysis.valid,!item.read,button=>show(button,item)));
  $("sectors").replaceChildren(...buttons);
  const read = data.sectors.filter(item=>item.read);
  const kinds = new Set(read.map(item=>item.analysis.acl)).size;
  setReadMessage(read.length + " de 16 setores lidos" +
    (read.length ? " · " + (kinds===1 ? "mesma configuração em todos os lidos" : kinds + " configurações diferentes") + ". Clique em um setor para ver as permissões." : ". A chave padrão não foi aceita ou houve falha de comunicação."));
  if (read.length) show(buttons[read[0].sector],read[0]);
}
function renderHistory(entries) {
  selected = selected.filter(id=>entries.some(e=>e.ok && e.id===id));
  $("entries").replaceChildren(...entries.map(entry=>{
    const row = el("tr",entry.ok ? "" : "failed");
    const pick = el("td");
    if (entry.ok) {
      const box = el("input");
      box.type = "checkbox";
      box.checked = selected.includes(entry.id);
      box.setAttribute("aria-label","Selecionar leitura " + entry.id);
      box.addEventListener("change",()=>{
        selected = selected.filter(id=>id!==entry.id);
        if (box.checked) selected.push(entry.id);
        if (selected.length>2) selected.shift();
        document.querySelectorAll("#entries input").forEach(b=>{b.checked=selected.includes(b.dataset.id);});
        $("compare").disabled = selected.length!==2;
      });
      box.dataset.id = entry.id;
      pick.append(box);
    }
    row.append(pick,el("td","",clock(entry.time)),el("td","code",entry.id));
    if (entry.ok)
      row.append(el("td","",families[entry.technology.code] || families.unknown),
        el("td","",entry.uid.possibly_random ? "possivelmente aleatório" : "UID nº " + entry.uid_group),
        el("td","",entry.technology.code==="classic_1k" ? entry.sectors_read + " de 16" : "—"));
    else {
      const cell = el("td","",readErrors[entry.error] || readErrors.internal);
      cell.colSpan = 3;
      row.append(cell);
    }
    return row;
  }));
  $("history").hidden = !entries.length;
  $("compare").disabled = selected.length!==2;
}
async function refreshHistory() {
  try { renderHistory((await post("history",{})).entries); }
  catch (error) { setStatus("comparemessage",error.message,true); }
}
$("read").addEventListener("click",async()=>{
  $("read").disabled = $("compare").disabled = $("clearhistory").disabled = true;
  generation++;
  clear();
  clearPhysical();
  setMessage("");
  setReadMessage("Lendo... mantenha o cartão parado.");
  try {
    renderReading(await post("read",{}));
  } catch (error) {
    clear();
    clearPhysical();
    setReadMessage(error.message,true);
  }
  await refreshHistory();
  $("read").disabled = $("clearhistory").disabled = false;
});
$("reveal").addEventListener("click",async()=>{
  if (!current) return;
  if ($("reveal").textContent==="Ocultar") return hideUid();
  const own = current;
  try {
    const {uid} = await post("reveal",{reading:own.id});
    if (current!==own) return;
    $("uid").textContent = uid;
    $("reveal").textContent = "Ocultar";
  } catch (error) {
    if (current===own) setReadMessage(error.message,true);
  }
});
$("compare").addEventListener("click",async()=>{
  const [a,b] = selected;
  const own = ++generation;
  clear();
  setMessage("");
  deselectSectors();
  clearComparison();
  try {
    const data = await post("compare",{a,b});
    if (own!==generation) return;
    const relation = {same:"Mesmo UID, o que não prova que seja o mesmo cartão",different:"UIDs diferentes",inconclusive:"Comparação de UID inconclusiva"}[data.uid_relation];
    const count = status => data.sectors.filter(s=>s.status===status).length;
    setStatus("comparemessage","A = " + a + " · B = " + b + " · " + relation + ". " + (data.sectors.length ?
      count("same") + " setores iguais, " + count("different") + " diferentes, " + count("not_comparable") + " não comparáveis. Clique em um setor para ver A e B." :
      "Pelo menos uma das leituras não tem setores para comparar."));
    const names = {same:"igual",different:"diferente",not_comparable:"N/D"};
    $("comparison").replaceChildren(...data.sectors.map(s=>sectorButton(s.sector,names[s.status],s.status==="different",
      s.analyses.some(x=>!x),button=>showPhysical(button,s.analyses,s.comparison,{a,b},"Setor " + s.sector + " · A = " + a + " · B = " + b))));
  } catch (error) {
    if (own===generation) setStatus("comparemessage",error.message,true);
  }
});
$("clearhistory").addEventListener("click",async()=>{
  try {
    renderHistory((await post("clear",{})).entries);
    generation++;
    clear();
    clearPhysical();
    setMessage("");
    setReadMessage("Histórico apagado da memória.");
  } catch (error) { setStatus("comparemessage",error.message,true); }
});
function deselectSectors() {
  document.querySelectorAll(".sector").forEach(b=>b.setAttribute("aria-pressed","false"));
}
async function run(doneMessage="") {
  const own = ++generation;
  clear();
  setMessage("Analisando...");
  const values = [$("a").value.trim()];
  if ($("b").value.trim()) values.push($("b").value.trim());
  try {
    const response = await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({values})});
    const data = await response.json();
    if (own !== generation) return;
    if (!response.ok) throw new Error("Formato inválido. Informe exatamente três bytes hexadecimais, por exemplo FF0780.");
    report = data;
    setMessage(doneMessage);
    render();
  } catch (error) {
    if (own !== generation) return;
    clear();
    setMessage(error instanceof TypeError ? "Servidor local indisponível. Abra novamente a ferramenta." : error.message,true);
  }
}
$("form").addEventListener("submit", e=>{e.preventDefault();deselectSectors();run();});
for (const id of ["a","b"]) $(id).addEventListener("input",()=>{generation++;clear();deselectSectors();setMessage("Entradas alteradas. Clique em Analisar.");});
document.querySelectorAll("[data-a]").forEach(button=>button.addEventListener("click",()=>{
  $("a").value=button.dataset.a;
  $("b").value=button.dataset.b;
  deselectSectors();
  run();
}));
for (const [id,value] of [["nominal","nominal"],["adjusted","authentication_adjusted"]]) {
  $(id).addEventListener("click",()=>{
    mode=value;
    $("nominal").setAttribute("aria-pressed",String(id==="nominal"));
    $("adjusted").setAttribute("aria-pressed",String(id==="adjusted"));
    renderTables();
  });
}
$("export").addEventListener("click",async()=>{
  if (!report) return;
  const body = exportBody;
  let data = report;
  if (body) {
    try { data = await post("export",body); }
    catch (error) { return setMessage(error.message,true); }
  }
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+"\n"],{type:"application/json"}));
  const link=el("a");
  link.href=url;
  link.download=body ? "furia-acl-physical-anonymized.json" : "furia-acl-synthetic.json";
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
refreshHistory();
run();
