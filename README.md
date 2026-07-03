# Consulta CRF Caixa

<p align="center">
  <img src="./docs/demo.gif" alt="Demonstração da automação" width="600">
</p>

<p align="center">
  Automação para consultar o Certificado de Regularidade do FGTS (CRF) no portal da Caixa Econômica Federal e gerar o comprovante em PDF utilizando <b>nodriver</b>.
</p>

---

## ✨ Funcionalidades

- Consulta automática de CNPJ/UF no portal de regularidade do FGTS
- Preenchimento automático do formulário (CNPJ e UF)
- Navegação até o certificado via navegador real (contorna a proteção ShieldSquare/hCaptcha sem burlar o mecanismo, apenas reproduzindo o comportamento de um navegador legítimo)
- Geração do comprovante oficial em PDF
- Impressão via Chrome DevTools Protocol (CDP)

---

## 📦 Estrutura

```
.
├── main.py
├── requirements.txt
├── docs/
│   └── demo.gif
└── README.md
```

---

## 🚀 Instalação

Recomenda-se utilizar um ambiente virtual.

```bash
python -m venv venv

# Git Bash
source venv/Scripts/activate

# CMD
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

---

## ▶️ Como usar

Edite o CNPJ e a UF desejados em `main()`:

```python
cnpj = "00000000000191"
uf = "RO"
```

Execute:

```bash
python main.py
```

Ao final da execução será gerado:

```
certificados/CRF_00000000000191.pdf
```

---

## 📷 Fluxo da automação

```
CNPJ + UF
   │
   ▼
Portal Caixa (consultaEmpregador.jsf)
   │
   ▼
Preenche formulário
   │
   ▼
Consulta regularidade
   │
   ▼
Abre certificado (Visualizar)
   │
   ▼
Gera PDF via CDP
```

---

## ⚠️ Bug conhecido (Windows)

Em algumas instalações do **Python 3.13/3.14**, o pacote `nodriver`
é instalado com um arquivo salvo em **CP1252**, ocasionando o erro:

```text
SyntaxError: Non-UTF-8 code starting with '\xb1'
```

Após instalar as dependências, execute:

```bash
python -c "
path = 'venv/Lib/site-packages/nodriver/cdp/network.py'
with open(path,'rb') as f:
    data=f.read()
data=data.decode('cp1252')
with open(path,'w',encoding='utf-8') as f:
    f.write(data)
print('Arquivo convertido para UTF-8.')
"
```

Esse procedimento precisa ser repetido sempre que o ambiente virtual for recriado ou o `nodriver` for reinstalado.

---

## 📋 Requisitos

- Python 3.13+
- Google Chrome
- nodriver
- requests (usado em versões anteriores do projeto, mantido para compatibilidade)

Instalação:

```bash
pip install -r requirements.txt
```

---

## ✅ Status

| Recurso | Status |
|---------|--------|
| Consulta de CNPJ/UF | ✅ |
| Preenchimento automático | ✅ |
| Navegação até o certificado (sem cair na proteção) | ✅ |
| Geração do PDF via CDP | ✅ |
| Reaproveitamento de sessão entre CNPJs | 🚧 |
| Execução em lote com tratamento de erro por CNPJ | 🚧 |

---

## 🙏 Créditos

Projeto derivado de uma versão anterior baseada em `requests` puro
(`crf_client.py`), migrada para navegador real após a introdução de
proteção ShieldSquare/hCaptcha no fluxo de impressão do certificado.
