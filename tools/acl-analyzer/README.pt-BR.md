# FURIA ACL Analyzer v0.1.0

CLI Python offline para analisar os três bytes de controle de acesso MIFARE Classic 1K, sem dependências de terceiros. Código original FURIA Labs, licença MIT. [English](README.md).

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

## Interpretação

Exibe os 24 bits, valida a redundância, decodifica C1/C2/C3 dos quatro blocos relativos ao setor e apresenta as permissões nominais e ajustadas ao uso das chaves como papéis de autenticação. AB significa A ou B; hífen significa não permitido. Se a chave B for legível no sector trailer, não é utilizável como papel de autenticação nesse setor, conforme a especificação. O bloco de fabricante absoluto 0 tem restrições adicionais; a ferramenta não recebe endereço de setor. Operações de valor dependem do formato do bloco.

| Entrada sintética | Resultado observado no PM3 | Analisador |
|---|---|---|
| FF0780 | Configuração de transporte | Válida |
| FE0780 | Aviso de condições inválidas | Inválida; não infere permissões |
| 0F078F | Blocos de dados somente leitura por A ou B | Válida |

O caso inválido gera um aviso no PM3, que ainda mostra direitos nominais. O analisador omite essas permissões. A avaliação foi exclusivamente offline; nenhum cartão foi modificado ou testado fisicamente neste experimento. Consulte [validação](docs/VALIDATION.md) e o [LAB-003](../../05-lab-experiments/LAB-003.pt-BR.md).

## Escopo e ética

Somente pesquisa autorizada, educação e auditoria defensiva. Não acessa USB, serial ou rede, nem realiza escrita, clonagem, autenticação, recuperação de chaves ou leitura de credenciais. Use exemplos sintéticos. Não publique dados privados. Não certifica a segurança de cartões nem o comportamento de clones.

Referência: NXP, [MIFARE Classic EV1 1K](https://www.nxp.com/docs/en/data-sheet/MF1S50YYX_V1.pdf), seção 8.7 e tabelas 7–8.

Licença [MIT](LICENSE) para o código original. Sem afiliação à NXP ou ao Proxmark3.
