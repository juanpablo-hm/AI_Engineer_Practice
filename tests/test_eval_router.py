from scripts.eval_router import elegir_fuente


def test_the_rule_needs_a_ticket_and_its_provider_or_contract():
    assert (
        elegir_fuente("El certificado del T-1005 vence: ¿cuándo debía renovarlo el proveedor?")
        == "grafo"
    )
    assert elegir_fuente("¿Qué pasó con el T-1016?") == "busqueda"
    assert elegir_fuente("¿Qué dice el contrato de PagosRed?") == "busqueda"
