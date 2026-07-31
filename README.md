# Exportador SEFAZ-MT

Automação em Python para consultar e exportar, em lote, notas fiscais eletrônicas (NF-e) **emitidas** e **recebidas** no portal da SEFAZ-MT. A autenticação é feita com certificado digital A1 (`.pfx` ou `.p12`) e os arquivos são salvos em Excel (`.xls`).

O projeto inclui uma interface gráfica para cadastrar as empresas e definir as opções da consulta.

## Requisitos

- Windows
- Python 3.10 ou superior
- Certificado digital A1 válido, com a respectiva senha
- Acesso autorizado ao portal da SEFAZ-MT como contabilista

## Instalação

No PowerShell, dentro da pasta do projeto, instale a dependência e o navegador usado pela automação:

```powershell
python -m pip install playwright
python -m playwright install chromium
```

## Como usar

1. Abra `Exportador_SEFAZ.bat` com dois cliques, ou execute:

   ```powershell
   python sefaz_gui.py
   ```

2. Na tela, informe o arquivo do certificado A1 e sua senha.
3. Defina o período:
   - marque **Usar mês anterior automaticamente** para consultar o mês completo anterior; ou
   - desmarque a opção e informe as datas inicial e final no formato `DD/MM/AAAA`.
4. Escolha se deseja consultar NF-e **Emitidas**, **Recebidas** ou ambas.
5. Cadastre cada empresa com Inscrição Estadual, nome que será usado no arquivo e pasta de destino. Se aplicável, informe o número da filial.
6. Clique em **Salvar configuração** e depois em **Rodar agora**.

Durante a execução, uma nova janela exibe o andamento e um resumo final. Se o modo *headless* estiver desmarcado, pressione `Enter` nessa janela ao final para fechar o navegador.

## Arquivos gerados

Para cada consulta com resultados, é criado um arquivo com o padrão:

```text
<pasta da empresa>\<MM.AAAA>\[<filial>\]<empresa>_<Emitidas|Recebidas>_<data inicial>_a_<data final>.xls
```

Exemplo:

```text
C:\Exportacoes\07.2026\001\Empresa ABC_Emitidas_01-07-2026_a_31-07-2026.xls
```

A subpasta mensal pode ser definida na interface. Se ficar em branco, ela é calculada a partir da data inicial (`MM.AAAA`).

## Configuração

As opções e a lista de empresas são armazenadas em `sefaz_config.json`, criado/atualizado pela interface. Esse arquivo contém o caminho e a senha do certificado; por isso ele está no `.gitignore` e não deve ser versionado ou compartilhado.

Também é possível iniciar a automação sem a interface, após salvar a configuração:

```powershell
python sefaz_lote.py
```

## Estrutura

- `sefaz_gui.py`: interface para configurar certificado, período e empresas.
- `sefaz_lote.py`: automação Playwright que acessa a SEFAZ-MT e baixa os relatórios.
- `Exportador_SEFAZ.bat`: atalho para abrir a interface sem exibir um terminal.

## Observações

- A automação depende da estrutura e disponibilidade do portal da SEFAZ-MT. Alterações no portal podem exigir ajustes nos seletores do script.
- A opção *headless* executa sem exibir o navegador. Para diagnosticar falhas, deixe-a desmarcada.
- Não há download quando a consulta não retorna notas; o resultado é informado no console.
