# FURIA ACL Analyzer v0.4.0

CLI Python e interface gráfica local para analisar as condições de acesso MIFARE Classic 1K, digitadas ou lidas de uma tag própria, sem dependências de terceiros. Código original FURIA Labs, licença MIT. [English](README.md).

## Uso

Requer Python 3.9 ou superior. Na pasta da ferramenta:

```sh
python -m furia_acl FF0780
python -m furia_acl FF0780 0F078F
python -m furia_acl FE0780
python -m furia_acl 0F078F --format json --output report.json
python -m unittest discover -s tests -v
```

No Windows, se necessário, substitua `python` por `py -3`. Os três bytes também podem ser informados entre aspas, como `"FF 07 80"`. A ferramenta não sobrescreve relatórios. Código de saída 0: redundância válida; 2: entrada/ACL inválida ou erro de CLI.

## Interface gráfica

```sh
python -m furia_acl.gui
```

No Windows, você também pode dar dois cliques em `start-gui.cmd`. O navegador abre em `127.0.0.1` com uma comparação sintética carregada; se não abrir, copie o endereço mostrado no terminal, ou use `--no-browser` para não abri-lo. Para encerrar, pressione Ctrl+C no terminal.

- Analise um ou dois valores, ou carregue um dos exemplos sintéticos.
- Selecione um bit para destacar seu complemento.
- Alterne entre permissões nominais e ajustadas à autenticação.
- Exporte o resultado atual em JSON; ele é salvo apenas pelo seu navegador.

A interface está em português. Usa HTTP somente neste computador e não faz requisições externas; o link do GitHub só abre se for clicado. Consulte o [plano](docs/GUI-PLAN.md) e a [validação da interface](docs/GUI-VALIDATION.md), em inglês.

### Ler um cartão

Com um Proxmark3 conectado e o cliente instalado, clique em **Ler cartão**. A ferramenta mostra UID (mascarado), ATQA, SAK, tecnologia detectada, horário e identificador da leitura. Em MIFARE Classic 1K, também lê as condições de acesso dos 16 setores; selecione um para analisá-lo.

```sh
python -m furia_acl.gui --client /caminho/para/proxmark3
```

- **Histórico:** até 20 leituras, só na memória. Marque duas para comparar os setores.
- **Mudanças de UID** são indicadas, mas um UID pode ser copiado: UIDs iguais não provam que o cartão é o mesmo nem que é autêntico.
- **Dados físicos e sintéticos** são identificados e ficam separados.
- **Relatórios de cartão exportados são anônimos:** sem UID, identificador da leitura, data ou horário.
- **Uma leitura com falha** remove o resultado anterior da tela.

Somente leitura: tenta apenas a chave padrão de fábrica, nunca grava e nunca mostra nem salva chaves ou dados dos blocos. Veja a configuração e os limites em [leitura de cartão](docs/CARD-READING.md), em inglês.

## Interpretação

Exibe os 24 bits, valida a redundância, decodifica C1/C2/C3 dos quatro blocos relativos ao setor e apresenta as permissões nominais e ajustadas ao uso das chaves como papéis de autenticação. AB significa A ou B; hífen significa não permitido. Se a chave B for legível no sector trailer, não é utilizável como papel de autenticação nesse setor, conforme a especificação. O bloco de fabricante absoluto 0 tem restrições adicionais; a ferramenta não recebe endereço de setor. Operações de valor dependem do formato do bloco.

| Entrada sintética | Resultado observado no PM3 | Analisador |
|---|---|---|
| FF0780 | Configuração de transporte | Válida |
| FE0780 | Aviso de condições inválidas | Inválida; não infere permissões |
| 0F078F | Blocos de dados somente leitura por A ou B | Válida |

O caso inválido gera um aviso no PM3, que ainda mostra direitos nominais. O analisador omite essas permissões. A avaliação foi exclusivamente offline; nenhum cartão foi modificado ou testado fisicamente neste experimento. Consulte [validação](docs/VALIDATION.md) e o [LAB-003](../../05-lab-experiments/LAB-003.pt-BR.md).

## Escopo e ética

Somente pesquisa autorizada, educação e auditoria defensiva. O acesso ao cartão é opcional, somente leitura e limitado à chave padrão de fábrica. Não acessa a rede externa nem realiza escrita, clonagem ou recuperação de chaves. Use exemplos sintéticos. Não publique dados privados. Não certifica a segurança de cartões nem o comportamento de clones.

Referência: NXP, [MIFARE Classic EV1 1K](https://www.nxp.com/docs/en/data-sheet/MF1S50YYX_V1.pdf), seção 8.7 e tabelas 7–8.

Licença [MIT](LICENSE) para o código original. O nome e o logotipo FURIA Labs [não estão incluídos](../../TRADEMARKS.md). Sem afiliação à NXP ou ao Proxmark3.
