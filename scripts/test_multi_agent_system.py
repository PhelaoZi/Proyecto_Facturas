"""
Script de testing para el sistema multi-agente.

Valida la inicialización y funcionamiento básico de:
- Agentes especializados
- Coordinador
- WorkflowEngine
- MemoryManager
- ResponseAggregator
- ReportGenerator

Uso:
    python test_multi_agent_system.py
"""

import os
import sys
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Set UTF-8 encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def test_imports():
    """Test 1: Verificar que todas las importaciones funcionan."""
    print("=== Test 1: Importaciones ===")

    try:
        from chat.agents.base_agent import BaseAgent
        print("[OK] BaseAgent imported")

        from chat.agents.sql_specialist import SQLSpecialistAgent
        print("[OK] SQLSpecialistAgent imported")

        from chat.agents.descriptive_analytics import DescriptiveAnalyticsAgent
        print("[OK] DescriptiveAnalyticsAgent imported")

        from chat.agents.eda_specialist import EDASpecialistAgent
        print("[OK] EDASpecialistAgent imported")

        from chat.agents.insights_generator import InsightsGeneratorAgent
        print("[OK] InsightsGeneratorAgent imported")

        from chat.agents.coordinator import AgentCoordinator
        print("[OK] AgentCoordinator imported")

        from chat.orchestration.memory_manager import MemoryManager
        print("[OK] MemoryManager imported")

        from chat.orchestration.workflow_engine import WorkflowEngine
        print("[OK] WorkflowEngine imported")

        from chat.orchestration.response_aggregator import ResponseAggregator
        print("[OK] ResponseAggregator imported")

        from chat.reports.report_generator import ReportGenerator
        print("[OK] ReportGenerator imported")

        from chat.reports.markdown_formatter import MarkdownFormatter
        print("[OK] MarkdownFormatter imported")

        print("\n[PASS] Todas las importaciones exitosas\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en importaciones: {e}\n")
        return False


def test_agent_initialization():
    """Test 2: Verificar inicialización de agentes."""
    print("=== Test 2: Inicialización de Agentes ===")

    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("[WARN] ANTHROPIC_API_KEY no encontrada en .env")
        print("   Saltando tests que requieren API key")
        return False

    try:
        from chat.agents.sql_specialist import SQLSpecialistAgent
        from chat.agents.descriptive_analytics import DescriptiveAnalyticsAgent
        from chat.agents.eda_specialist import EDASpecialistAgent
        from chat.agents.insights_generator import InsightsGeneratorAgent

        sql_agent = SQLSpecialistAgent(api_key)
        print(f"[OK] SQL Agent inicializado: {sql_agent}")

        descriptive_agent = DescriptiveAnalyticsAgent(api_key)
        print(f"[OK] Descriptive Agent inicializado: {descriptive_agent}")

        eda_agent = EDASpecialistAgent(api_key)
        print(f"[OK] EDA Agent inicializado: {eda_agent}")

        insights_agent = InsightsGeneratorAgent(api_key)
        print(f"[OK] Insights Agent inicializado: {insights_agent}")

        print("\n[PASS] Todos los agentes inicializados correctamente\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en inicialización de agentes: {e}\n")
        return False


def test_memory_manager():
    """Test 3: Verificar MemoryManager."""
    print("=== Test 3: MemoryManager ===")

    try:
        from chat.orchestration.memory_manager import MemoryManager
        import pandas as pd

        memory = MemoryManager()
        print(f"[OK] MemoryManager inicializado: {memory}")

        # Test conversación
        memory.add_conversation_turn("user", "Hola")
        memory.add_conversation_turn("assistant", "Hola, ¿en qué puedo ayudarte?")
        history = memory.get_conversation_history()
        assert len(history) == 2, "Historial debe tener 2 turnos"
        print(f"[OK] Historial conversacional: {len(history)} turnos")

        # Test SQL cache
        test_sql = "SELECT * FROM ventas LIMIT 10;"
        test_df = pd.DataFrame({"col1": [1, 2, 3], "col2": ["a", "b", "c"]})
        memory.cache_sql_result(test_sql, test_df)
        cached_df = memory.get_cached_sql_result(test_sql)
        assert cached_df is not None, "SQL debe estar en cache"
        assert len(cached_df) == 3, "DataFrame cacheado debe tener 3 filas"
        print("[OK] Cache SQL funcional")

        # Test análisis storage
        memory.store_analysis("test_analysis", "test_agent", {"result": "test"})
        analysis = memory.get_analysis("test_analysis")
        assert analysis is not None, "Análisis debe estar almacenado"
        print("[OK] Almacenamiento de análisis funcional")

        # Test contexto compartido
        memory.set_shared_context("test_key", "test_value")
        value = memory.get_shared_context("test_key")
        assert value == "test_value", "Contexto compartido debe funcionar"
        print("[OK] Contexto compartido funcional")

        # Test estadísticas
        stats = memory.get_memory_stats()
        print(f"[OK] Estadísticas de memoria: {stats}")

        print("\n[PASS] MemoryManager funciona correctamente\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en MemoryManager: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_workflow_engine():
    """Test 4: Verificar WorkflowEngine (sin ejecutar workflows reales)."""
    print("=== Test 4: WorkflowEngine ===")

    try:
        from chat.orchestration.workflow_engine import WorkflowEngine

        # Crear workflow engine sin coordinador (solo test de estructura)
        workflows = WorkflowEngine.WORKFLOWS
        print(f"[OK] Workflows disponibles: {len(workflows)}")

        for name, info in workflows.items():
            print(f"  - {name}: {info['name']}")
            assert "description" in info, f"Workflow {name} debe tener descripción"
            assert "estimated_time" in info, f"Workflow {name} debe tener tiempo estimado"

        print("\n[PASS] WorkflowEngine estructura validada\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en WorkflowEngine: {e}\n")
        return False


def test_report_generator():
    """Test 5: Verificar ReportGenerator."""
    print("=== Test 5: ReportGenerator ===")

    try:
        from chat.reports.report_generator import ReportGenerator
        from chat.reports.markdown_formatter import MarkdownFormatter

        formatter = MarkdownFormatter()
        print("[OK] MarkdownFormatter inicializado")

        # Test formateo básico
        header = formatter.format_header("Test Report", "Subtitle", "2025-01-18")
        assert "Test Report" in header, "Header debe contener título"
        print("[OK] Formateo de header funcional")

        metrics = {"facturacion_total": 1000000, "ticket_promedio": 50000}
        table = formatter.format_metrics_table(metrics)
        assert "Facturacion Total" in table, "Tabla debe contener métricas"
        print("[OK] Formateo de tablas funcional")

        # Test ReportGenerator
        generator = ReportGenerator()
        print("[OK] ReportGenerator inicializado")

        # Test con estructura vacía
        aggregated_test = {
            "type": "exploratory_analysis",
            "question": "Test question",
            "timestamp": "2025-01-18T10:00:00",
            "sections": {},
            "metadata": {"total_cost_usd": 0.05, "total_tokens": 1500}
        }

        report = generator.generate_executive_report(aggregated_test)
        assert len(report) > 0, "Reporte debe generar contenido"
        print("[OK] Generación de informes funcional")

        print("\n[PASS] ReportGenerator funciona correctamente\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en ReportGenerator: {e}\n")
        import traceback
        traceback.print_exc()
        return False


def test_response_aggregator():
    """Test 6: Verificar ResponseAggregator."""
    print("=== Test 6: ResponseAggregator ===")

    try:
        from chat.orchestration.response_aggregator import ResponseAggregator

        aggregator = ResponseAggregator()
        print("[OK] ResponseAggregator inicializado")

        # Test con resultado de error
        error_result = {
            "status": "error",
            "error": "Test error",
            "question": "Test question"
        }

        aggregated = aggregator.aggregate_exploratory_analysis(error_result)
        assert aggregated["type"] == "error", "Debe detectar errores"
        print("[OK] Manejo de errores funcional")

        # Test formateo para Streamlit
        formatted = aggregator.format_for_streamlit(aggregated)
        assert formatted["status"] == "error", "Formateo debe preservar status"
        print("[OK] Formateo para Streamlit funcional")

        print("\n[PASS] ResponseAggregator funciona correctamente\n")
        return True
    except Exception as e:
        print(f"\n[FAIL] Error en ResponseAggregator: {e}\n")
        return False


def main():
    """Ejecutar todos los tests."""
    print("\n" + "=" * 60)
    print("TESTING SISTEMA MULTI-AGENTE")
    print("=" * 60 + "\n")

    tests = [
        ("Importaciones", test_imports),
        ("Inicialización de Agentes", test_agent_initialization),
        ("MemoryManager", test_memory_manager),
        ("WorkflowEngine", test_workflow_engine),
        ("ReportGenerator", test_report_generator),
        ("ResponseAggregator", test_response_aggregator),
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"[FAIL] Test '{test_name}' falló con excepción: {e}")
            results.append((test_name, False))

    # Resumen final
    print("=" * 60)
    print("RESUMEN DE TESTS")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "[PASS] PASS" if result else "[FAIL] FAIL"
        print(f"{status:10} | {test_name}")

    print("-" * 60)
    print(f"Total: {passed}/{total} tests pasados ({passed/total*100:.1f}%)")
    print("=" * 60 + "\n")

    if passed == total:
        print(" ¡Todos los tests pasaron exitosamente!")
        return 0
    else:
        print("[WARN] Algunos tests fallaron. Revisa los detalles arriba.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
