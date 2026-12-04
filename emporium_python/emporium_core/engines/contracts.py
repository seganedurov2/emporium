"""VIP client contracts — port of ``src/contractsEngine.ts``."""

from __future__ import annotations

import math
import random as _random
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal

from emporium_core._js import to_base36

RandomFn = Callable[[], float]
ContractStatus = Literal["active", "completed", "failed"]


@dataclass(slots=True)
class ClientContract:
    id: str
    client_name: str
    title: str
    description: str
    reward_funds: float
    reward_reputation: float
    required_attractiveness: float
    duration_weeks: int
    weeks_remaining: int
    status: ContractStatus
    assigned_operative_ids: list[str] = field(default_factory=list)
    failed_reason: str | None = None


SAMPLE_CONTRACTS: list[ClientContract] = [
    ClientContract(
        id="contract_vip_01",
        title="Прием элитного общества",
        client_name="Лорд Алистер Стерлинг",
        description="Предоставить элитную делегацию опрятных, высококвалифицированных оперативников для представления интересов синдиката на эксклюзивном европейском приеме.",
        reward_funds=45000,
        reward_reputation=12,
        required_attractiveness=70,
        duration_weeks=3,
        weeks_remaining=3,
        status="active",
        assigned_operative_ids=[],
    ),
    ClientContract(
        id="contract_vip_02",
        title="Организация дипломатического торгового саммита",
        client_name="Министр Кадзуя Танака",
        description="Принимать почетных гостей с безупречным ухоженным стилем и безупречным гостеприимством.",
        reward_funds=60000,
        reward_reputation=18,
        required_attractiveness=80,
        duration_weeks=4,
        weeks_remaining=4,
        status="active",
        assigned_operative_ids=[],
    ),
]


def generate_contract(_unused: object | None = None, random: RandomFn = _random.random) -> ClientContract:
    names = ["Герцогиня Вивьен", "Магнат Эрик Вэнс", "Консул Маркус Торн", "Посол Линь Чжао"]
    titles = ["Эксклюзивный частный банкет", "Морской круиз для VIP", "Грандиозное открытие курорта люкс", "Государственный прием"]
    name = names[math.floor(random() * len(names))]
    title = titles[math.floor(random() * len(titles))]
    reward = math.floor(random() * 30000) + 30000

    return ClientContract(
        id="contract_" + to_base36(math.floor(random() * 1e15)),
        client_name=name,
        title=title,
        description=f"Предоставить квалифицированных и ухоженных оперативников для {title.lower()} от имени {name}.",
        reward_funds=reward,
        reward_reputation=math.floor(reward / 5000),
        required_attractiveness=65 + math.floor(random() * 20),
        duration_weeks=3,
        weeks_remaining=3,
        status="active",
        assigned_operative_ids=[],
    )