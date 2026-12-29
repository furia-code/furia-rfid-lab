"use strict";
const $ = id => document.getElementById(id);
let report = null;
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
  $("export").disabled = false;
}
const readErrors = {
  client_missing:"Cliente do Proxmark3 não encontrado. Veja a configuração no README.",
  port_missing:"Proxmark3 não encontrado. Confira o cabo USB.",
  no_response:"O Proxmark3 não respondeu. Feche outros programas que o usem e tente de novo.",
  timeout:"A leitura demorou demais. Reconecte o Proxmark3 e tente de novo.",
  no_card:"Nenhum cartão encontrado. Encoste o cartão na antena e tente de novo.",
  unsupported:"Este cartão não é um MIFARE Classic 1K compatível. Nenhuma chave foi tentada.",
  busy:"Já existe uma leitura em andamento."
};
function setReadMessage(text, error=false) {
  $("readmessage").textContent = text;
  $("readmessage").className = error ? "error" : "";
}
function selectSector(button, item) {
  document.querySelectorAll(".sector").forEach(b=>b.setAttribute("aria-pressed",String(b===button)));
  $("a").value = item.analysis.acl;
  $("b").value = "";
  run("Setor " + item.sector + " do cartão lido.");
}
function renderSectors(data) {
  const buttons = data.sectors.map(item=>{
    const valid = item.read && item.analysis.valid;
    const button = el("button","sector" + (valid ? "" : " bad"));
    button.type = "button";
    button.disabled = !item.read;
    button.setAttribute("aria-pressed","false");
    button.append(el("small","","Setor " + item.sector), el("b","",item.read ? item.analysis.acl : "não lido"));
    if (item.read) button.addEventListener("click",()=>selectSector(button,item));
    return button;
  });
  $("sectors").replaceChildren(...buttons);
  const read = data.sectors.filter(item=>item.read);
  const kinds = new Set(read.map(item=>item.analysis.acl)).size;
  setReadMessage("Compatível com MIFARE Classic 1K · " + read.length + " de 16 setores lidos" +
    (read.length ? " · " + (kinds===1 ? "mesma configuração em todos os lidos" : kinds + " configurações diferentes") + ". Clique em um setor para ver as permissões." : ". A chave padrão não foi aceita ou o cartão saiu da antena."));
  if (read.length) selectSector(buttons[read[0].sector],read[0]);
}
$("read").addEventListener("click",async()=>{
  $("read").disabled = true;
  $("sectors").replaceChildren();
  generation++;
  clear();
  setMessage("");
  setReadMessage("Lendo... mantenha o cartão parado.");
  try {
    const response = await fetch("/api/read",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
    const data = await response.json();
    if (!response.ok) throw new Error(readErrors[data.error] || "Não foi possível ler o cartão.");
    renderSectors(data);
  } catch (error) {
    setReadMessage(error instanceof TypeError ? "Servidor local indisponível. Abra novamente a ferramenta." : error.message,true);
  } finally {
    $("read").disabled = false;
  }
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
$("export").addEventListener("click",()=>{
  if (!report) return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)+"\n"],{type:"application/json"}));
  const link=el("a");
  link.href=url;
  link.download="furia-acl-report.json";
  document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
run();
