# Caso 001 — Recuperação de um Proxmark3 Easy após incompatibilidade de bootloader e firmware

**Data:** 28/12/2026
**Escopo:** equipamento próprio de laboratório; diagnóstico no Windows
**Status:** recuperação relatada com sucesso; partida a frio e leitura de tags de 13,56 MHz observadas depois; leitura de 125 kHz não testada.

## Contexto

O equipamento foi vendido como modelo de 512 KiB. O cliente Iceman compilado no MSYS2 UCRT64 não se comunicava corretamente com o firmware de fábrica. O alvo foi configurado como PM3GENERIC, 512 KiB, LEDs PM3EASY e sem flash externa opcional.

## Falha e investigação

1. O backup inicial falhou porque os comandos solicitados não eram suportados pelo firmware/bootloader antigo.
2. A primeira tentativa de gravação do firmware principal foi rejeitada antes da escrita: o bootloader antigo não informava a capacidade física e limitava a faixa permitida.
3. O bootloader foi atualizado; o gravador antigo informou conclusão, mas não verificou a escrita. Depois, o dispositivo deixou de aparecer na porta serial esperada.
4. O assistente local investigou histórico USB do Windows e registros USB Host do Android. Ambos registraram a nova identidade USB após a atualização. Havia também um erro preexistente e separado no hub.
5. O acesso ao modo bootloader retornou em outra porta serial. Leituras identificaram o microcontrolador e obtiveram backup dos 512 KiB de flash. O CRC do backup coincidiu com o CRC do dispositivo; os bytes do bootloader novo coincidiram com a imagem compilada.
6. A inspeção do firmware antigo apontou dados, em vez de código adequado, no endereço de entrada usado pelo bootloader novo. Isso explicou a falha de partida normal.
7. Com autorização explícita do proprietário, apenas o firmware principal foi gravado. O CRC foi verificado e o equipamento reiniciou e respondeu ao cliente Iceman correspondente.

Não foi necessário JTAG nem desmontagem.

## Evidências resumidas (relatadas)

| Verificação | Observação |
|---|---|
| Chip | AT91SAM7S512 Rev B |
| Flash interna | 512 KiB; metade superior sem espelhamento; nova imagem verificada |
| Leitura do bootloader | 6.068 bytes comparados, sem diferenças |
| Backup local | 512 KiB; CRC coincidente |
| Versões | Iceman v4.23346-2603 (cliente, bootloader e firmware) |
| Ocupação | 83% relatados |
| Ping | OK; 742 KB/s relatados |
| Antena LF | 24,96 V, OK |
| Antena HF | 22,30 V, OK |

## Lições aprendidas

- O desaparecimento de uma porta serial não comprova perda definitiva do equipamento.
- Separe falhas de enumeração USB, incompatibilidade de aplicação e corrupção de bootloader.
- Confirme a memória física e a plataforma antes de atualizar; configuração de compilação e etiqueta não bastam.
- Priorize diagnóstico sem escrita, backup verificado, conexão USB estável e proteção do bootloader.
- O backup foi obtido **depois** da troca do bootloader: contém o firmware principal anterior e o bootloader novo, não uma imagem completa de fábrica.
- Não force gravações após falha de validação nem presuma compatibilidade com revisões diferentes.

## Verificações pendentes

A partida a frio física e a leitura de tags de 13,56 MHz foram observadas após a recuperação; veja o [LAB-001](../05-lab-experiments/README.md). A leitura de tags de 125 kHz não foi testada, e os timeouts intermitentes no primeiro comando de cada sessão continuam sem explicação. Este estudo não constitui reprodução independente.

## Origem

Resumo anonimizado do histórico de instalação do proprietário e do relatório de diagnóstico local do Claude Code. Logs brutos, portas seriais, caminhos locais, números de série USB, arquivos de backup e identificadores privados foram omitidos. Referência upstream: [RfidResearchGroup/proxmark3](https://github.com/RfidResearchGroup/proxmark3).
