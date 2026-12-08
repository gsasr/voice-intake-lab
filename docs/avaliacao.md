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

O roteiro de replicação usa os cinco WAVs versionados. Ele mede a transcrição do Whisper tiny CPU/int8 e passa o texto produzido ao Ollama local. A extração usa um schema de rascunho com responsáveis e prazos opcionais ou nulos para permitir abstenção. A validação final da demo usa um contrato mais restrito. A inferência real é avaliada em separado.

```bash
ollama pull qwen2.5:0.5b
python tests/evaluate_local.py
```

O WER soma substituições, deleções e inserções e divide pelo total de palavras de referência. A normalização retira maiúsculas, acentos e pontuação. Números escritos em dígitos e por extenso ainda podem divergir. A precisão de extração usa campos com valores corretos sobre campos previstos. O recall usa campos corretos sobre campos esperados. A medida é conservadora para paráfrases e separa valores produzidos, campos desconhecidos deixados vazios e marcações de incerteza.
