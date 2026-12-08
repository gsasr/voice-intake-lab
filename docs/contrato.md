# Contratos de dados

A demo usa [registro_acao.json](../schemas/registro_acao.json), um JSON Schema draft-07 compilado com Ajv. O JSON baixado contém diretamente o objeto validado. Campos adicionais, JSON malformado e datas inexistentes interrompem a confirmação.

| Campo | Regra |
| --- | --- |
| `tipo` | Obrigatório. `reuniao_rh` ou `solicitacao_operacional`. |
| `acao` | Obrigatório. Texto com pelo menos um caractere diferente de espaço. Representa a decisão ou solicitação. |
| `responsavel` | Obrigatório. Texto com a equipe fictícia indicada ou resolvida na revisão. |
| `prazo` | Obrigatório. Data de calendário no formato AAAA-MM-DD. |
| `quantidade` | Opcional. Inteiro maior ou igual a 1. |

[cenarios.json](../demo/cenarios.json) associa cada WAV ao texto de referência, rascunho e motivos de incerteza. As marcações editoriais ficam ao lado do rascunho. O contrato final exige que os dados obrigatórios sejam preenchidos e revisados pela pessoa antes de confirmar.

O CLI aceita outros schemas, como [reuniao_equipe.json](../schemas/reuniao_equipe.json). Valida também os formatos reconhecidos. Use referências internas ao documento para manter o contrato autocontido. O CLI não resolve referências externas pela rede. Em caso de falha estrutural da saída, o extrator tenta corrigir dentro do limite configurado.

Para reproduzir o validador web depois de ajustar o contrato:

```bash
npm ci --ignore-scripts
npm run generate:validator
npm test
```
