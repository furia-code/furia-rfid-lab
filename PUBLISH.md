# Publicação no GitHub / GitHub publication

Destino proposto: `furia-code/furia-rfid-lab`, público. Este pacote não publica nada sozinho.

## Windows (PowerShell)

1. Instale Git, Python 3 e [GitHub CLI](https://cli.github.com/) se necessário.
2. Extraia o ZIP e abra o terminal **dentro da pasta furia-rfid-lab**.
3. Revise os arquivos, principalmente os estudos de caso e a licença.
4. Confirme que está autenticado na conta correta:

```powershell
gh auth login
gh auth status
python scripts/check_public.py
python -m unittest discover -s tests
python scripts/publish.py
```

Se o Windows usar o launcher `py`, substitua `python` por `py -3`.

O script exige digitar PUBLISH antes de criar o repositório público. Cria um README inicial, uma branch de fundação e um PR. Não faz merge automático nem altera repositórios existentes. Revise o PR e faça merge no GitHub para exibir o conteúdo na branch padrão.

Se o repositório já existir, o script interrompe. Inspecione o repositório e use uma branch e PR manuais em vez de sobrescrever conteúdo. Se houver interrupção de rede após criação, verifique o estado remoto antes de continuar. Nunca apague ou recrie o repositório para corrigir uma publicação parcial.

## English

Install Git, Python 3 and GitHub CLI, authenticate as the target owner, extract this package and run the same commands from its root. The helper creates a public repository only after explicit confirmation and opens a foundation PR. Review and merge manually. It does not touch hardware or upload backups.

The checks are safeguards, not a substitute for manual privacy review.
