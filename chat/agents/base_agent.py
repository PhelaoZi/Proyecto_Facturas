"""
Clase base abstracta para todos los agentes especializados del sistema multi-agente.

Esta clase proporciona la interfaz común y funcionalidades compartidas
para todos los agentes que interactúan con Claude API.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import anthropic
import logging

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Clase base abstracta para agentes especializados.

    Cada agente especializado debe:
    1. Implementar _build_system_prompt() con su prompt especializado
    2. Implementar process() con su lógica de procesamiento específica

    Atributos:
        client: Cliente de Anthropic API
        model: Modelo de Claude a usar (default: claude-sonnet-4-5-20250929)
        system_prompt: Prompt del sistema especializado para este agente
        agent_name: Nombre identificador del agente
    """

    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-5-20250929",
        agent_name: str = "base_agent"
    ):
        """
        Inicializa el agente base.

        Args:
            api_key: API key de Anthropic
            model: Modelo de Claude a usar
            agent_name: Nombre identificador del agente
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.agent_name = agent_name
        self.system_prompt = self._build_system_prompt()

        logger.info(f"Agente '{agent_name}' inicializado con modelo {model}")

    @abstractmethod
    def _build_system_prompt(self) -> str:
        """
        Construye el system prompt especializado para este agente.

        Cada agente debe definir su propio prompt que especifica:
        - Su rol y especialización
        - Capacidades y limitaciones
        - Formato de output esperado
        - Restricciones específicas

        Returns:
            str: System prompt completo para este agente
        """
        pass

    @abstractmethod
    def process(self, data: Any, context: Optional[Dict] = None) -> Dict:
        """
        Procesa datos de entrada y retorna resultados estructurados.

        Args:
            data: Datos a procesar (puede ser DataFrame, dict, str, etc.)
            context: Contexto adicional de otros agentes o memoria compartida

        Returns:
            Dict con estructura:
            {
                "agent": str,           # Nombre del agente
                "status": str,          # "success" o "error"
                "result": Any,          # Resultado principal
                "metadata": Dict,       # Metadatos (tokens, tiempo, etc.)
                "error": str (opcional) # Mensaje de error si status="error"
            }
        """
        pass

    def _call_claude(
        self,
        user_message: str,
        max_tokens: int = 4096,
        temperature: float = 0.7
    ) -> Dict[str, Any]:
        """
        Wrapper para llamadas a Claude API con manejo de errores.

        Args:
            user_message: Mensaje del usuario para Claude
            max_tokens: Máximo de tokens en la respuesta
            temperature: Temperatura para la generación (0-1)

        Returns:
            Dict con:
            {
                "content": str,          # Texto de respuesta
                "tokens_input": int,     # Tokens usados en input
                "tokens_output": int,    # Tokens usados en output
                "cost_usd": float,       # Costo estimado en USD
                "model": str             # Modelo usado
            }
        """
        try:
            logger.debug(f"Llamando a Claude API ({self.agent_name})")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=self.system_prompt,
                messages=[{"role": "user", "content": user_message}]
            )

            # Extraer métricas de uso
            tokens_input = response.usage.input_tokens
            tokens_output = response.usage.output_tokens

            # Calcular costo estimado
            # Sonnet 4.5: $3/M input, $15/M output
            cost_usd = (tokens_input / 1_000_000 * 3) + (tokens_output / 1_000_000 * 15)

            result = {
                "content": response.content[0].text,
                "tokens_input": tokens_input,
                "tokens_output": tokens_output,
                "cost_usd": cost_usd,
                "model": self.model
            }

            logger.info(
                f"Agente '{self.agent_name}' completado: "
                f"{tokens_input + tokens_output} tokens, ${cost_usd:.4f} USD"
            )

            return result

        except anthropic.APIError as e:
            logger.error(f"Error en API de Anthropic ({self.agent_name}): {e}")
            raise
        except Exception as e:
            logger.error(f"Error inesperado en agente '{self.agent_name}': {e}")
            raise

    def _validate_output(self, output: Dict) -> bool:
        """
        Valida que el output del agente tenga la estructura esperada.

        Args:
            output: Dict de salida del agente

        Returns:
            bool: True si válido, False si inválido
        """
        required_keys = ["agent", "status", "result", "metadata"]

        if not all(key in output for key in required_keys):
            logger.warning(
                f"Output del agente '{self.agent_name}' no tiene todas las claves requeridas"
            )
            return False

        if output["status"] not in ["success", "error"]:
            logger.warning(
                f"Status '{output['status']}' no válido en agente '{self.agent_name}'"
            )
            return False

        return True

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name='{self.agent_name}' model='{self.model}'>"
