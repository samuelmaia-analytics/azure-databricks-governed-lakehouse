"""Estimativa do custo mensal de manter o pipeline agendado no Azure Databricks.

Preços públicos em dólar, sem impostos, consultados em 27/12/2026 na API de preços do Azure
(East US). Consumo e tempo são os do teste feito no mesmo dia, com dados sintéticos.
"""

HOURS_PER_MONTH = 30 * 24
RUNS_PER_MONTH = 30
RUN_HOURS = 13.2 / 60  # 13min12s, com a partida da máquina

VM_HOUR = 0.226  # Standard_D4ds_v4
DBU_HOUR = 0.30  # Jobs Compute, camada Premium
DBUS_PER_HOUR = 0.75  # mostrado pelo Databricks para um nó, sem Photon
NAT_GATEWAY_HOUR = 0.045
PUBLIC_IP_HOUR = 0.005


def compute_month() -> float:
    """Máquina e Databricks, cobrados só enquanto o Job roda."""
    return RUNS_PER_MONTH * RUN_HOURS * (VM_HOUR + DBUS_PER_HOUR * DBU_HOUR)


def network_month() -> float:
    """Saída de rede do workspace, cobrada por hora mesmo sem nenhuma execução."""
    return HOURS_PER_MONTH * (NAT_GATEWAY_HOUR + PUBLIC_IP_HOUR)


def total_month() -> float:
    return compute_month() + network_month()
