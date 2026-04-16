// --- NAVEGAÇÃO ENTRE VIEWS ---
const viewTitles = {
    'dashboard': 'Dashboard',
    'notas': 'Arquivo de Notas Fiscais',
    'config': 'Configurações do Sistema'
};

function switchView(viewName) {
    // Esconde todas as sections
    document.querySelectorAll('.view-section').forEach(el => {
        el.classList.remove('active');
    });
    
    // Mostra a section solicitada
    const viewEl = document.getElementById(`view-${viewName}`);
    if(viewEl) viewEl.classList.add('active');
    
    // Atualiza menu lateral
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('active');
    });
    const navEl = document.querySelector(`.nav-item[onclick="switchView('${viewName}')"]`);
    if(navEl) navEl.classList.add('active');
    
    // Atualiza Header
    document.getElementById('page-title').innerText = viewTitles[viewName];
}

// --- TABS (Segmented Control) nas Notas ---
function filterNotes(status, btnElement) {
    // Remove active de todos os botões de tab
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        btn.classList.replace('text-[#c9d1d9]', 'text-[#8b949e]'); // volta cor normal
    });
    
    // Adiciona active no clicado
    btnElement.classList.add('active');
    btnElement.classList.replace('text-[#8b949e]', 'text-[#c9d1d9]'); // cor destacada

    // Aqui no futuro entrará a lógica real de filtro na array de notas.
    // Por enquanto simula tabela vazia ao trocar.
    const tbody = document.getElementById('notas-table-body');
    tbody.innerHTML = `
        <tr>
            <td colspan="4" class="py-16 text-center text-[#8b949e]">
                <i class="fas fa-inbox text-3xl mb-3 opacity-50 block"></i>
                <p class="text-xs">Nenhum registro encontrado nesta categoria.</p>
            </td>
        </tr>
    `;
}

// --- CONSOLE DO TERMINAL INTEGRADO ---
function addLog(message, type = 'info') {
    const consoleOut = document.getElementById('console-output');
    if (!consoleOut) return;
    
    const div = document.createElement('div');
    const now = new Date().toLocaleTimeString('pt-BR', { hour12: false });
    
    let colorClass = 'text-[#c9d1d9]'; // default
    if (type === 'success') colorClass = 'log-success';
    if (type === 'error') colorClass = 'log-error';
    if (type === 'info') colorClass = 'log-info';
    if (type === 'warning') colorClass = 'log-warning';
    
    div.className = `pb-1.5`;
    div.innerHTML = `<span class="log-time mr-2">[${now}]</span><span class="${colorClass}">${message}</span>`;
    
    consoleOut.appendChild(div);
    // Rolagem automática suave
    consoleOut.scrollTo({ top: consoleOut.scrollHeight, behavior: 'smooth' });
}

function clearConsole() {
    const consoleOut = document.getElementById('console-output');
    consoleOut.innerHTML = '<div class="text-[#8b949e] italic pb-1">~ Terminal limpo.</div>';
}

function updateProgress(percent) {
    const bar = document.getElementById('progress-bar');
    if (bar) {
        bar.style.width = `${percent}%`;
        // Muda cor se 100%
        if (percent === 100) {
            setTimeout(() => { bar.style.width = '0%'; }, 2000); // reseta após 2s
        }
    }
}

// --- COMANDOS PARA PYTHON ---
function startAutoDownload() {
    switchView('dashboard'); // Volta pro dashboard para ver o terminal
    addLog('Iniciando sequência de sincronização...', 'info');
    updateProgress(10);
    
    const isHeadless = document.getElementById('config-headless')?.checked ?? true;
    
    if (window.electronAPI) {
        window.electronAPI.sendToPython({ 
            command: 'baixar_notas',
            params: { headless: isHeadless }
        });
    } else {
        addLog('Erro: API do Electron não detectada.', 'error');
    }
}

function saveConfig() {
    const user = document.getElementById('config-user').value;
    const pass = document.getElementById('config-pass').value;
    
    if (!user || !pass) {
        alert('Preencha CPF e Senha.');
        return;
    }
    
    if (window.electronAPI) {
        window.electronAPI.sendToPython({
            command: 'salvar_config',
            params: { user, pass }
        });
    }
}

// --- RECEBIMENTO DO PYTHON ---
if (window.electronAPI) {
    window.electronAPI.onPythonReply((data) => {
        if (data.type === 'log') {
            addLog(data.message, data.level);
            
            // Lógica rudimentar de progresso baseada no texto do log
            const msg = data.message.toLowerCase();
            if (msg.includes('login realizado')) updateProgress(30);
            if (msg.includes('página de documentos carregada')) updateProgress(50);
            if (msg.includes('varrendo tabela')) updateProgress(60);
            
            if (msg.includes('baixada com sucesso')) {
                updateProgress(80);
                // Incrementa contador visual
                const dashBaixadas = document.getElementById('dash-baixadas');
                if (dashBaixadas) dashBaixadas.innerText = parseInt(dashBaixadas.innerText) + 1;
                
                // Adiciona na tabela (simulação visual)
                adicionarNotaTabela(data.message.split('Nota ')[1].split(' ')[0], 'Fornecedor Extraído');
            }
            
            if (msg.includes('concluído') || msg.includes('encerrado')) updateProgress(100);
        }
    });
}

function adicionarNotaTabela(numero, fornecedor) {
    const tbody = document.getElementById('notas-table-body');
    // Remove empty state se existir
    if (tbody.querySelector('.fa-inbox')) tbody.innerHTML = '';

    const tr = document.createElement('tr');
    tr.className = 'table-row-hover transition-colors border-b border-[#30363d]';
    
    const dataAtual = new Date().toLocaleDateString('pt-BR');
    
    tr.innerHTML = `
        <td class="py-3 px-6 text-sm font-medium text-white">${numero}</td>
        <td class="py-3 px-6 text-sm text-[#8b949e]">${fornecedor}</td>
        <td class="py-3 px-6 text-sm text-[#8b949e]">${dataAtual}</td>
        <td class="py-3 px-6 text-right">
            <button class="text-[#8b949e] hover:text-white transition-colors p-1.5 bg-[#21262d] hover:bg-[#30363d] rounded border border-[rgba(240,246,252,0.1)]" title="Abrir Pasta">
                <i class="fas fa-folder-open text-xs"></i>
            </button>
        </td>
    `;
    
    tbody.prepend(tr);
}

// Inicialização
window.addEventListener('DOMContentLoaded', () => {
    addLog('Interface inicializada com sucesso.', 'success');
});
