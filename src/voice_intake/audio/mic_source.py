"""Fonte de audio que grava do microfone com corte automatico por silencio."""

from __future__ import annotations

import logging
import math
import tempfile
import wave
from collections import deque
from pathlib import Path

from .base import AudioSource, AudioSourceError

logger = logging.getLogger(__name__)

TAXA_AMOSTRAGEM: int = 16_000
CANAIS: int = 1
LARGURA_AMOSTRA_BYTES: int = 2
SEGUNDOS_POR_BLOCO: float = 0.1


class MicAudioSource(AudioSource):
    """Grava do microfone e encerra sozinha quando detecta silencio.

    A deteccao usa o RMS de cada bloco de audio dentro de uma janela movel.
    A gravacao so e cortada por silencio depois que houve fala, para nao
    encerrar antes da pessoa comecar a falar. Nao depende de webrtcvad.
    """

    def __init__(
        self,
        max_seconds: int = 120,
        silence_threshold: float = 0.015,
        silence_duration: float = 2.0,
        out_path: str | Path | None = None,
    ) -> None:
        """Configura limites de duracao e sensibilidade da deteccao de silencio."""
        if max_seconds <= 0:
            raise ValueError("max_seconds deve ser maior que zero.")
        if silence_duration <= 0:
            raise ValueError("silence_duration deve ser maior que zero.")
        self.max_seconds = max_seconds
        self.silence_threshold = silence_threshold
        self.silence_duration = silence_duration
        self.out_path = Path(out_path) if out_path is not None else None

    def capture(self) -> Path:
        """Grava o audio e devolve o caminho do wav gerado."""
        try:
            import numpy as np
            import sounddevice as sd
        except ImportError as exc:  # pragma: no cover - depende do extra [mic]
            raise AudioSourceError(
                "Captura por microfone exige as dependencias opcionais. "
                'Instale com: pip install -e ".[mic]"'
            ) from exc

        amostras_por_bloco = int(TAXA_AMOSTRAGEM * SEGUNDOS_POR_BLOCO)
        max_blocos = math.ceil(self.max_seconds / SEGUNDOS_POR_BLOCO)
        blocos_silencio = max(1, math.ceil(self.silence_duration / SEGUNDOS_POR_BLOCO))
        janela: deque[float] = deque(maxlen=blocos_silencio)

        blocos: list["np.ndarray"] = []
        houve_fala = False

        logger.info(
            "Gravando do microfone. Limite de %ss, corte apos %.1fs de silencio.",
            self.max_seconds,
            self.silence_duration,
        )

        try:
            with sd.InputStream(
                samplerate=TAXA_AMOSTRAGEM,
                channels=CANAIS,
                dtype="int16",
                blocksize=amostras_por_bloco,
            ) as stream:
                for _ in range(max_blocos):
                    dados, estourou = stream.read(amostras_por_bloco)
                    if estourou:
                        logger.debug("Estouro de buffer na captura, bloco descartado parcialmente.")
                    blocos.append(dados.copy())

                    normalizado = dados.astype(np.float32) / 32768.0
                    rms = float(np.sqrt(np.mean(np.square(normalizado)))) if normalizado.size else 0.0
                    janela.append(rms)

                    if rms >= self.silence_threshold:
                        houve_fala = True
                    elif (
                        houve_fala
                        and len(janela) == janela.maxlen
                        and max(janela) < self.silence_threshold
                    ):
                        logger.info("Silencio detectado, encerrando a gravacao.")
                        break
        except Exception as exc:  # pragma: no cover - depende de hardware
            raise AudioSourceError(f"Falha ao gravar do microfone: {exc}") from exc

        if not blocos or not houve_fala:
            raise AudioSourceError(
                "Nenhuma fala detectada na gravacao. "
                "Verifique o microfone ou reduza silence_threshold."
            )

        audio = np.concatenate(blocos, axis=0)
        destino = self._resolver_destino()
        self._gravar_wav(destino, audio.tobytes())

        duracao = len(audio) / TAXA_AMOSTRAGEM
        logger.info("Gravacao concluida: %.1fs em %s", duracao, destino)
        return destino

    def _resolver_destino(self) -> Path:
        """Define o caminho do wav, usando arquivo temporario se nao informado."""
        if self.out_path is not None:
            self.out_path.parent.mkdir(parents=True, exist_ok=True)
            return self.out_path
        descritor = tempfile.NamedTemporaryFile(
            prefix="voice_intake_", suffix=".wav", delete=False
        )
        descritor.close()
        return Path(descritor.name)

    @staticmethod
    def _gravar_wav(destino: Path, quadros: bytes) -> None:
        """Escreve os quadros PCM em um arquivo wav mono de 16 bits."""
        with wave.open(str(destino), "wb") as arquivo:
            arquivo.setnchannels(CANAIS)
            arquivo.setsampwidth(LARGURA_AMOSTRA_BYTES)
            arquivo.setframerate(TAXA_AMOSTRAGEM)
            arquivo.writeframes(quadros)
