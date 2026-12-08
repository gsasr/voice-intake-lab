# Avaliação técnica da Fase 3

## Linha de base

No commit `1149212`, os 13 testes Python passaram no Windows, com temporários no workspace. O motor aceitava arquivo e microfone, transcrevia com Whisper local ou remoto e usava OpenAI para extrair JSON, com tentativas de correção. O fluxo de confirmação falada usava gTTS. Os testes faziam substituição dos backends, sem chamadas pagas. A auditoria identificou descarte também de arquivos fornecidos, ausência de extração totalmente local no CLI e validação de formatos sem verificador.

## Demonstração e validação determinística

Os cinco casos têm áudio sintético e texto de referência. Os rascunhos são montados para demonstrar sucesso, ambiguidade, ausência e erro de tipo. Contagens da suíte Node medem as regras, e não a qualidade de transcrição ou extração de um modelo.

- Dois rascunhos válidos podem ser confirmados após revisão. Três rascunhos ficam bloqueados antes das correções.
- Um caso com informação incompleta e outro com informação ambígua expõem as marcações editoriais. A marcação inicial é parte do cenário.
- Os cinco casos confirmados exportam o JSON corrigido no teste real de navegador. O arquivo baixado é analisado e comparado integralmente com o objeto esperado.
- A suíte também verifica revogação após edição, campo extra, JSON malformado, datas inválidas e ausência de dados em cookie ou armazenamento do navegador durante o teste.

```bash
pytest -q
npm ci --ignore-scripts
npm run generate:validator -- --check
npm test
```

## Transcrição no navegador

O Whisper tiny multilíngue pode ser executado por Transformers.js com ONNX Runtime Web. O par de pesos quantizados ocupa cerca de 40 MB, além do runtime WASM, configurações, buffers e espaço para decodificar áudio. WebGPU depende de hardware e navegador e o fallback WASM transfere o custo de processamento para a CPU. A versão pública usa WAVs e transcrições de referência. Com isso, preserva a inicialização leve, a compatibilidade móvel verificada, a política de conexões apenas na origem e um percurso sem instalação. O modo de inferência validado nesta fase é o Python local. Compatibilidade e memória de transcrição em navegadores móveis físicos não foram medidas. [Pesos ONNX do Whisper tiny](https://huggingface.co/onnx-community/whisper-tiny/tree/main/onnx) · [WebGPU no Transformers.js](https://huggingface.co/docs/transformers.js/guides/webgpu)

## Inferência real

O roteiro de replicação usa os cinco WAVs versionados, com 39,36 s de áudio sintético. Ele mede a transcrição do Whisper em CPU/int8 e passa o texto produzido ao Ollama local. O schema de rascunho admite responsáveis e prazos opcionais ou nulos para permitir abstenção. O contrato final da demonstração exige dados completos e revisão humana.

```bash
ollama pull qwen2.5:0.5b
python tests/evaluate_local.py --whisper base
```

O WER soma substituições, deleções e inserções e divide pelo total de palavras de referência. A normalização retira maiúsculas, acentos e pontuação. Números escritos em dígitos e por extenso ainda podem divergir. A precisão de extração usa campos com valores corretos sobre campos previstos. O recall usa campos corretos sobre campos esperados. A medida é conservadora para paráfrases e separa valores produzidos, campos desconhecidos deixados vazios e marcações de incerteza.

### Resultados medidos em 8 de dezembro de 2026

Execução em Windows, Intel Core Ultra 9 185H, 33,69 GB de RAM, faster-whisper 1.2.1, CTranslate2 4.9.2 e PyAV 18.1.1. O Ollama 0.30.11 serviu Qwen2.5:0.5b localmente (digest `a8b0c5157701`, temperatura 0, janela de 4.096 tokens e até 256 tokens gerados). Os pesos já estavam em cache, com `HF_HUB_OFFLINE=1` na execução final. A gramática local usa comprimento mínimo em lugar do padrão de caracteres não brancos que o Ollama 0.30.11 rejeitou. O extrator valida cada resultado com o padrão original.

| Métrica | Resultado |
| --- | --- |
| WER exploratório, Whisper tiny | 44/136 palavras (32,4%) |
| WER final, Whisper base | 28/136 palavras (20,6%) |
| Rascunhos aceitos pelo JSON Schema de extração | 5/5, todos na primeira tentativa |
| Precisão de campos por correspondência exata | 2/10 campos previstos (20,0%) |
| Recall de campos por correspondência exata | 2/19 campos esperados (10,5%) |
| Detecção de incerteza | Recall 3/3; precisão 3/7; 3/3 valores desconhecidos deixados em branco |
| Tempo de transcrição por caso | 2,168–4,319 s, com 1,567 s adicionais para carregar o modelo em cache |
| Tempo de extração por caso | 3,417–17,521 s, incluindo a primeira chamada ao modelo |
| Parse e validação determinística | p95 de 0,0037 ms, 5.000 inspeções no Node.js 24.12.0 após 500 de aquecimento |

No caso ambíguo, o modelo deixou em branco o responsável e o prazo, marcando ambos para revisão. No caso incompleto, fez o mesmo com o prazo ausente. Também sinalizou quatro campos que tinham valor de referência. Embora os cinco rascunhos tivessem estrutura válida, apenas 2 dos 19 valores esperados coincidiram. A amostra não sustenta uso autônomo nem generalização para voz humana, ruído ou sotaques.

[Resultados brutos por cenário](avaliacao-local-base.jsonl) · [Roteiro da avaliação](../tests/evaluate_local.py) · [Evidências e integridade dos arquivos](../demo/evidence/README.md)
