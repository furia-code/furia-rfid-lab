# FURIA RFID/NFC Lab

**FURIA Labs · New Tecnologix Cyber Security**

Laboratório prático de segurança de hardware, RFID/NFC, sistemas embarcados e auditorias autorizadas.

[English](README.md) · [Roadmap](ROADMAP.md) · [Limites da pesquisa](DISCLAIMER.md)

## Comece aqui

[Estudo de caso 001 — Recuperação de um Proxmark3 Easy](02-firmware-recovery/CASE-001.pt-BR.md)

Recuperação após incompatibilidade entre bootloader e firmware, com diagnóstico USB, backup validado e gravação verificada por CRC, sem usar JTAG.

| Resultado relatado | Situação |
|---|---|
| Microcontrolador | AT91SAM7S512 Rev B |
| Flash interna | 512 KiB confirmados |
| Iceman | v4.23346-2603 |
| Antena LF | 24,96 V, OK |
| Antena HF | 22,30 V, OK |
| Integridade | CRC verificado |
| Partida a frio | Observada |
| Leitura de tags, 13,56 MHz | Duas tags de laboratório identificadas; veja o [LAB-002](05-lab-experiments/LAB-002.pt-BR.md) |
| Leitura de tags, 125 kHz | Não testada |

Dados do diagnóstico local de 28/12/2026, exceto o LAB-002, cuja data não foi registrada; não reproduzidos independentemente neste repositório.

## Estrutura

- [Hardware](01-hardware/): inventário técnico.
- [Recuperação](02-firmware-recovery/): estudos de caso.
- [Fundamentos](03-rfid-fundamentals/): teoria.
- [Inventário](04-tag-inventory/): tags próprias, sem identificadores reais.
- [Experimentos](05-lab-experiments/): exercícios de laboratório.
- [Auditorias](06-security-audits/): escopo, autorização e relatórios.
- [Automação](07-automation/): utilitários originais.
- [ACL Analyzer](tools/acl-analyzer/README.pt-BR.md): decodificador das condições de acesso MIFARE Classic 1K, com CLI, interface gráfica local e identificação, leitura e comparação opcionais de cartões, sem gravação; veja o [LAB-003](05-lab-experiments/LAB-003.pt-BR.md).
- [Relatórios](08-technical-reports/): índice técnico.

## Requisitos e primeira sessão

Git e Python 3 para validação do projeto. Para exercícios físicos, use Proxmark3 próprio, cabo USB de dados, cliente Iceman compatível e tags de laboratório próprias. O código-fonte e firmware de terceiros ficam fora do repositório.

Leia o [fluxo de laboratório](05-lab-experiments/README.md). Nenhum script deste projeto atualiza o hardware.

```sh
python3 scripts/check_public.py
python3 -m unittest discover -s tests
```

Para publicar, consulte [PUBLISH.md](PUBLISH.md). Alterações devem passar por branch e revisão. Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

Código e documentação originais sob licença MIT. O nome e o logotipo FURIA Labs não estão incluídos; veja [nome e logotipo](TRADEMARKS.md). Ferramentas, firmware e marcas de terceiros mantêm suas próprias licenças e titularidade. Projeto educacional independente, sem vínculo oficial com Iceman ou Proxmark3.

Utilize exclusivamente equipamentos próprios ou sistemas com autorização explícita.
