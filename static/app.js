// SeatSmart AI - logica do front-end
let alunos = [];
let editando = null;  // indice do aluno em edicao, ou null se for um novo

const $ = (id) => document.getElementById(id);

// Converte altura (1 a 10) para metros: 1 -> 1,45 m, 5 -> 1,75 m (passo 7,5 cm).
function alturaEmMetros(valor) {
  const mm = 1450 + (valor - 1) * 75;   // altura em milimetros
  const cm = Math.floor((mm + 5) / 10); // arredonda para cm (half-up)
  return (cm / 100).toFixed(2).replace(".", ",") + " m";
}

// Monta a legenda com TODOS os valores (1 a 10) -> altura em metros.
(function legendaAltura() {
  const itens = [];
  for (let v = 1; v <= 10; v++) itens.push(`${v} = ${alturaEmMetros(v)}`);
  $("legenda-altura").innerHTML =
    itens.join(" &nbsp;•&nbsp; ") + " &nbsp;(alto vai para o fundo)";
})();

// Sliders mostram o valor atual
$("altura").addEventListener("input", (e) => {
  $("val-altura").textContent = e.target.value;
  $("val-altura-m").textContent = alturaEmMetros(parseInt(e.target.value, 10));
});
$("visao").addEventListener("input", (e) => ($("val-visao").textContent = e.target.value));

// Adicionar OU salvar edicao de um aluno
$("form-aluno").addEventListener("submit", (e) => {
  e.preventDefault();
  const nome = $("nome").value.trim();
  if (!nome) return;
  const dados = {
    nome,
    altura: parseInt($("altura").value, 10),
    visao: parseInt($("visao").value, 10),
    cadeirante: $("cadeirante").checked,
    autista: $("autista").checked,
    preferencia: $("preferencia").value,
    amigos: selecionados("amigos"),
    conflitos: selecionados("conflitos"),
  };
  if (editando !== null) {
    alunos[editando] = dados;   // atualiza o aluno existente
  } else {
    alunos.push(dados);         // novo aluno
  }
  resetarFormulario();
  renderLista();
});

$("btn-cancelar").addEventListener("click", resetarFormulario);

// Coloca um aluno ja cadastrado no formulario para edicao.
function editarAluno(i) {
  const a = alunos[i];
  editando = i;
  $("nome").value = a.nome;
  $("altura").value = a.altura;
  $("val-altura").textContent = a.altura;
  $("val-altura-m").textContent = alturaEmMetros(a.altura);
  $("visao").value = a.visao;
  $("val-visao").textContent = a.visao;
  $("cadeirante").checked = !!a.cadeirante;
  $("autista").checked = !!a.autista;
  $("preferencia").value = a.preferencia || "indiferente";
  // Repopula os selects com TODOS os outros alunos e marca os ja escolhidos.
  atualizarSelectsRelacao(a.amigos || [], a.conflitos || [], a.nome);
  $("btn-submit").textContent = "Salvar alteracoes";
  $("btn-cancelar").hidden = false;
  $("nome").focus();
  $("nome").scrollIntoView({ behavior: "smooth", block: "center" });
}

// Limpa o formulario e sai do modo de edicao.
function resetarFormulario() {
  editando = null;
  $("form-aluno").reset();
  $("val-altura").textContent = "5";
  $("val-altura-m").textContent = alturaEmMetros(5);
  $("val-visao").textContent = "5";
  $("btn-submit").textContent = "+ Adicionar";
  $("btn-cancelar").hidden = true;
  atualizarSelectsRelacao();
}

$("btn-limpar").addEventListener("click", () => {
  alunos = [];
  resetarFormulario();
  renderLista();
  $("grade").innerHTML = "";
  $("explicacoes").innerHTML = "";
  $("log").innerHTML = "";
  $("status").textContent = 'Cadastre alunos e clique em "Organizar sala".';
});

$("btn-exemplo").addEventListener("click", async () => {
  const r = await fetch("/api/exemplo");
  const d = await r.json();
  alunos = d.alunos;
  resetarFormulario();
  renderLista();
});

$("btn-organizar").addEventListener("click", organizar);

// Mostra/esconde os campos de tamanho manual da sala.
$("usar-manual").addEventListener("change", (e) => {
  $("campos-sala").hidden = !e.target.checked;
});

function selecionados(id) {
  return Array.from($(id).selectedOptions).map((o) => o.value);
}

// Mantem os selects de amigos/conflitos com os alunos cadastrados.
// Pode pre-selecionar valores e excluir um aluno da lista (ele mesmo, na edicao).
function atualizarSelectsRelacao(amigosSel = [], conflitosSel = [], excluirNome = null) {
  const selecionadosPor = { amigos: amigosSel, conflitos: conflitosSel };
  ["amigos", "conflitos"].forEach((id) => {
    const sel = $(id);
    sel.innerHTML = "";
    alunos.forEach((a) => {
      if (a.nome === excluirNome) return;  // nao pode ser amigo/conflito de si mesmo
      const o = document.createElement("option");
      o.value = a.nome;
      o.textContent = a.nome;
      o.selected = selecionadosPor[id].includes(a.nome);
      sel.appendChild(o);
    });
  });
}

function renderLista() {
  $("contador").textContent = alunos.length;
  $("btn-organizar").disabled = alunos.length === 0;
  atualizarSelectsRelacao();
  const ul = $("lista-alunos");
  ul.innerHTML = "";
  alunos.forEach((a, i) => {
    const tags = [`altura ${a.altura} (${alturaEmMetros(a.altura)})`, `visao ${a.visao}`];
    if (a.cadeirante) tags.push("cadeirante");
    if (a.autista) tags.push("autista");
    if (a.preferencia && a.preferencia !== "indiferente") tags.push("pref: " + a.preferencia);
    if (a.amigos && a.amigos.length) tags.push("♥ " + a.amigos.join(", "));
    if (a.conflitos && a.conflitos.length) tags.push("✗ " + a.conflitos.join(", "));
    const li = document.createElement("li");
    if (editando === i) li.classList.add("editando");
    li.innerHTML = `<span><strong>${a.nome}</strong><br><span class="tags">${tags.join(" • ")}</span></span>`;

    const acoes = document.createElement("span");
    acoes.className = "acoes";

    const btnEditar = document.createElement("button");
    btnEditar.textContent = "✎";
    btnEditar.title = "Editar";
    btnEditar.onclick = () => editarAluno(i);

    const btnRemover = document.createElement("button");
    btnRemover.textContent = "×";
    btnRemover.title = "Remover";
    btnRemover.onclick = () => {
      alunos.splice(i, 1);
      resetarFormulario();  // evita indice de edicao desatualizado
      renderLista();
    };

    acoes.appendChild(btnEditar);
    acoes.appendChild(btnRemover);
    li.appendChild(acoes);
    ul.appendChild(li);
  });
}

async function organizar() {
  $("status").textContent = "Organizando (Hill Climbing)...";
  const corpo = { alunos };
  if ($("usar-manual").checked) {
    corpo.linhas = parseInt($("in-linhas").value, 10);
    corpo.colunas = parseInt($("in-colunas").value, 10);
  }
  const r = await fetch("/api/organizar", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(corpo),
  });
  const d = await r.json();
  if (d.erro) {
    $("status").textContent = "Erro: " + d.erro;
    return;
  }
  renderGrade(d);
  renderExplicacoes(d);
  renderLog(d.log);
  $("status").innerHTML =
    `Sala ${d.linhas}x${d.colunas} • Pontuacao da configuracao: <span class="pontuacao">${d.pontuacao}</span>`;
}

function renderGrade(d) {
  const grade = $("grade");
  grade.style.gridTemplateColumns = `repeat(${d.colunas}, 1fr)`;
  grade.innerHTML = "";
  for (let l = 0; l < d.linhas; l++) {
    for (let c = 0; c < d.colunas; c++) {
      const aluno = d.grade[l][c];
      const div = document.createElement("div");
      if (!aluno) {
        div.className = "assento vazio";
        div.textContent = "vazio";
      } else {
        div.className = "assento";
        const badges = [];
        if (aluno.visao >= 6) badges.push('<span class="badge b-visao">visao</span>');
        if (aluno.altura >= 7) badges.push('<span class="badge b-altura">alto</span>');
        if (aluno.cadeirante) badges.push('<span class="badge b-cad">cadeirante</span>');
        if (aluno.autista) badges.push('<span class="badge b-aut">autista</span>');
        if (aluno.preferencia && aluno.preferencia !== "indiferente")
          badges.push(`<span class="badge b-pref">${aluno.preferencia}</span>`);
        div.innerHTML = `<span class="nome">${aluno.nome}</span>${badges.join("")}`;
      }
      grade.appendChild(div);
    }
  }
}

function renderExplicacoes(d) {
  const cont = $("explicacoes");
  cont.innerHTML = "";
  d.explicacoes.forEach((e) => {
    const div = document.createElement("div");
    div.className = "exp";
    const itens = e.motivos.map((m) => {
      const alerta = m.startsWith("ATENCAO") ? ' class="alerta"' : "";
      return `<li${alerta}>${m}</li>`;
    }).join("");
    div.innerHTML = `<b>${e.nome}</b> — fileira ${e.linha}, coluna ${e.coluna}<ul>${itens}</ul>`;
    cont.appendChild(div);
  });
}

function renderLog(log) {
  const cont = $("log");
  if (!log) { cont.innerHTML = ""; return; }
  const o = log.otimizador;

  // 1) Resumo dos reinicios do Hill Climbing.
  let html = `<details open><summary>Agente Otimizador — Hill Climbing `
    + `(${o.reinicios_total} reinicios, melhor = ${o.melhor_pontuacao})</summary>`;
  html += `<table><tr><th>Reinicio</th><th>Inicial</th><th>Final</th><th>Trocas</th></tr>`;
  o.resumo_reinicios.forEach((r) => {
    html += `<tr><td>${r.reinicio}</td><td>${r.inicial}</td><td>${r.final}</td><td>${r.trocas}</td></tr>`;
  });
  html += `</table>`;

  // 2) Trajetoria do melhor reinicio (cada troca aceita e o ganho).
  html += `<p class="sub">Trajetoria do melhor reinicio (cada passo melhora a pontuacao):</p><ol class="traj">`;
  o.trajetoria.forEach((t) => {
    html += `<li>${t.troca} → ganho <b>+${t.ganho}</b> (pontuacao ${t.pontuacao})</li>`;
  });
  if (o.trajetoria.length === 0) html += "<li>estado inicial ja era otimo local</li>";
  html += `</ol></details>`;

  // 3) Detalhe do Agente Avaliador (pontos por criterio de cada aluno).
  html += `<details><summary>Agente Avaliador — pontuacao por criterio de cada aluno</summary>`;
  html += `<table><tr><th>Aluno</th><th>Visao</th><th>Altura</th><th>Cad.</th><th>Aut.</th>`
    + `<th>Pref.</th><th>Relac.</th><th>Penal.</th><th>Total</th></tr>`;
  log.avaliador.forEach((a) => {
    const c = a.componentes;
    html += `<tr><td title="${a.posicao}">${a.nome}</td><td>${c.visao}</td><td>${c.altura}</td>`
      + `<td>${c.cadeirante}</td><td>${c.autista}</td><td>${c.preferencia}</td>`
      + `<td>${c.relacionamento}</td><td>${c.penalidade}</td><td><b>${a.total}</b></td></tr>`;
  });
  html += `</table></details>`;

  // 4) Agente de Restricoes.
  html += `<details><summary>Agente de Restricoes — regras obrigatorias</summary>`;
  if (log.restricoes.length === 0) {
    html += `<p class="ok">Nenhuma violacao: todas as regras obrigatorias foram atendidas.</p>`;
  } else {
    html += `<ul>`;
    log.restricoes.forEach((r) => {
      html += `<li class="alerta">${r.nome}: ${r.violacoes.join("; ")}</li>`;
    });
    html += `</ul>`;
  }
  html += `</details>`;

  cont.innerHTML = html;
}
