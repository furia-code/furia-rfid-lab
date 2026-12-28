# Tag inventory / Inventário

Use a local alias, never the actual UID, customer data or keys. Chip families are inferred from the protocol response, not from chip markings.

| Lab alias | Physical format | Frequency | Protocol/chip family | Evidence status |
|---|---|---|---|---|
| TAG-01 | White card | 13.56 MHz | ISO 14443-A, MIFARE Classic 1K compatible; probable Fudan fingerprint; Gen 1a "magic" capability in most reads | LAB-001: 7 of 7 reads consistent. LAB-002: 18 successful reads, 0 to 50 mm, with two isolated classification anomalies |
| TAG-02 | Blue key fob | 13.56 MHz | ISO 14443-A, MIFARE Classic 1K compatible; "magic" capability not detected | LAB-001: 11 of 11 reads consistent. LAB-002: functional up to 20 mm, unstable at 30 mm |

Both tags showed default keys in sectors 0 and 1 and a static nonce; values are not published. 50 mm is the largest distance tested, not a maximum range. See LAB-002 in [English](../05-lab-experiments/LAB-002.md) or [Portuguese](../05-lab-experiments/LAB-002.pt-BR.md).

As duas tags apresentaram chaves padrão nos setores 0 e 1 e nonce estático; os valores não são publicados. 50 mm é a maior distância testada, não o alcance máximo.

No 125 kHz tag has been identified. / Nenhuma tag de 125 kHz foi identificada.

Preencha apenas com resultados observados em etiquetas próprias. Mantenha capturas brutas e identificadores fora deste repositório.
